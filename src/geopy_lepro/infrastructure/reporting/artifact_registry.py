"""Staged report registration and checksum-verified atomic export copies.

The bootstrap register is separate from future project persistence. Each UUID
directory is published by a same-filesystem rename after both PDF and manifest
are complete. Interrupted hidden staging directories are never listed as reports.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import tempfile
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID, uuid4

from geopy_lepro.application.reports.contracts import (
    ActivityReportRequest,
    RegisteredReport,
    ReportCancelled,
    ReportManifest,
    ReportRenderer,
    manifest_from_dict,
    manifest_to_dict,
)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _filename(request: ActivityReportRequest, generated_at: datetime) -> str:
    activity = request.activity
    parts = (
        activity.project_code,
        activity.module,
        "-".join(activity.entity_ids) or "activity",
        activity.activity_type,
        request.report_revision,
        generated_at.strftime("%Y%m%d"),
    )
    # Bound each component so revision and date survive even very long labels.
    safe_parts = [
        re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", part)[:limit].rstrip(" .") or "unspecified"
        for part, limit in zip(parts, (16, 16, 12, 20, 8, 8), strict=True)
    ]
    return "_".join(safe_parts) + "." + request.format


class FileReportRegistry:
    def generate(
        self,
        root: Path,
        request: ActivityReportRequest,
        renderer: ReportRenderer,
        cancelled: Callable[[], bool],
    ) -> RegisteredReport:
        def check_cancelled() -> None:
            if cancelled():
                raise ReportCancelled("Report generation cancelled; previous artifacts preserved")

        check_cancelled()
        root = Path(root).resolve()
        root.mkdir(parents=True, exist_ok=True)
        report_id = uuid4()
        generated_at = datetime.now(UTC)
        stage = Path(tempfile.mkdtemp(prefix=".pending-", dir=root))
        try:
            artifact_name = _filename(request, generated_at)
            artifact = stage / artifact_name
            renderer.render(request, report_id, generated_at, artifact, cancelled)
            check_cancelled()
            with artifact.open("r+b") as stream:
                if request.format == "pdf" and not stream.read(8).startswith(b"%PDF-"):
                    raise ValueError("The renderer did not produce a PDF")
                stream.seek(max(0, artifact.stat().st_size - 1024))
                if request.format == "pdf" and not stream.read().rstrip().endswith(b"%%EOF"):
                    raise ValueError("The renderer produced an incomplete PDF")
                os.fsync(stream.fileno())
            manifest = ReportManifest(
                report_id=report_id,
                generated_at=generated_at,
                report_revision=request.report_revision,
                activity=request.activity,
                renderer_id=renderer.renderer_id,
                renderer_version=renderer.renderer_version,
                artifact_name=artifact_name,
                artifact_sha256=_sha256(artifact),
                artifact_size=artifact.stat().st_size,
                format=request.format,
            )
            with (stage / "manifest.json").open("x", encoding="utf-8") as stream:
                json.dump(manifest_to_dict(manifest), stream, indent=2, ensure_ascii=False)
                stream.flush()
                os.fsync(stream.fileno())
            check_cancelled()
            final = root / str(report_id)
            stage.rename(final)
            return RegisteredReport(manifest, final / artifact_name)
        finally:
            if stage.exists():
                shutil.rmtree(stage)

    def _load(self, folder: Path) -> RegisteredReport:
        with (folder / "manifest.json").open(encoding="utf-8") as stream:
            manifest = manifest_from_dict(json.load(stream))
        if folder.name != str(manifest.report_id):
            raise ValueError("Report directory ID differs from its manifest")
        artifact = folder / manifest.artifact_name
        if (
            artifact.stat().st_size != manifest.artifact_size
            or _sha256(artifact) != manifest.artifact_sha256
        ):
            raise ValueError("Report artifact checksum mismatch; export refused")
        return RegisteredReport(manifest, artifact)

    def list_reports(self, root: Path) -> tuple[RegisteredReport, ...]:
        root = Path(root).resolve()
        if not root.exists():
            return ()
        reports = []
        for folder in root.iterdir():
            if not folder.is_dir() or folder.name.startswith("."):
                continue
            try:
                UUID(folder.name)
            except ValueError:
                continue
            reports.append(self._load(folder))
        return tuple(sorted(reports, key=lambda item: item.manifest.generated_at, reverse=True))

    def export_report(self, report: RegisteredReport, destination: Path | None) -> Path | None:
        if destination is None:
            return None  # Native destination-dialog cancellation has no external side effects.
        verified = self._load(report.artifact_path.parent)
        if verified != report:
            raise ValueError("The registered report differs from its captured descriptor")
        destination = Path(destination).resolve()
        register_root = report.artifact_path.parent.parent.resolve()
        if destination.is_relative_to(register_root):
            raise ValueError("Choose an export location outside the immutable report register")
        staged_copy: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="wb",
                prefix=".geopy-export-",
                suffix=".tmp",
                dir=destination.parent,
                delete=False,
            ) as stream:
                staged_copy = Path(stream.name)
                with report.artifact_path.open("rb") as source:
                    shutil.copyfileobj(source, stream, length=1024 * 1024)
                stream.flush()
                os.fsync(stream.fileno())
            if _sha256(staged_copy) != report.manifest.artifact_sha256:
                raise ValueError("Export checksum mismatch; previous destination preserved")
            os.replace(staged_copy, destination)
            return destination
        finally:
            if staged_copy is not None:
                staged_copy.unlink(missing_ok=True)
