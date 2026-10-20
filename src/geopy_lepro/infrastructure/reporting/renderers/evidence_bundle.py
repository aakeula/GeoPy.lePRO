"""Bounded, checksum-verified evidence bundle from explicit stored references."""

import hashlib
import json
import re
import tempfile
import zipfile
from dataclasses import replace
from pathlib import Path

from geopy_lepro.application.projects.contracts import encode_activity
from geopy_lepro.application.reports.contracts import ReportCancelled


def render_bundle(renderer, request, report_id, generated_at, output, cancelled):
    def check():
        if cancelled():
            raise ReportCancelled("Evidence bundle cancelled; previous artifacts preserved")

    check()
    members = []
    total = 0
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        with tempfile.TemporaryDirectory(prefix=".bundle-summary-", dir=output.parent) as folder:
            summary = Path(folder) / "summary.pdf"
            renderer.pdf.render(
                replace(request, format="pdf", evidence_members=()),
                report_id,
                generated_at,
                summary,
                cancelled,
            )
            check()
            archive.write(summary, "summary.pdf")
            summary_hash = hashlib.sha256(summary.read_bytes()).hexdigest()
        for item in request.evidence_members:
            check()
            size = item.path.stat().st_size
            total += size
            if size > 512 * 1024**2 or total > 2 * 1024**3 or len(members) >= 10000:
                raise ValueError("Evidence bundle size/count limit exceeded")
            safe = re.sub(r"[^a-zA-Z0-9._ -]", "_", item.name).strip(" .")[:120] or "original"
            member = "evidence/" + item.evidence_id + "/" + safe
            if not re.fullmatch(r"[a-zA-Z0-9_-]+", item.evidence_id):
                raise ValueError("Invalid evidence identifier")
            digest = hashlib.sha256()
            with item.path.open("rb") as source, archive.open(member, "w") as target:
                for chunk in iter(lambda: source.read(1024 * 1024), b""):
                    check()
                    digest.update(chunk)
                    target.write(chunk)
            if digest.hexdigest() != item.sha256:
                raise ValueError("Original evidence checksum changed: " + item.evidence_id)
            members.append(
                dict(
                    id=item.evidence_id,
                    original_name=item.name,
                    member=member,
                    sha256=item.sha256,
                    bytes=size,
                )
            )
        expected = {e.reference_id: e for e in request.activity.evidence}
        included = {m["id"] for m in members}
        missing = [
            dict(
                id=k,
                name=e.description,
                sha256=e.content_sha256,
                reason="No resolvable project original; reference retained",
            )
            for k, e in expected.items()
            if k not in included
        ]
        manifest = dict(
            format="geopy-lepro-evidence-bundle",
            version=1,
            report_id=str(report_id),
            generated_at=generated_at.isoformat(),
            activity=json.loads(encode_activity(request.activity)),
            report_revision=request.report_revision,
            summary=dict(member="summary.pdf", sha256=summary_hash),
            evidence=members,
            unresolved_references=missing,
            warning=(
                "DRAFT evidence export, not a project backup, certificate "
                "or authenticated signature"
            ),
        )
        archive.writestr("manifest.json", json.dumps(manifest, indent=2, ensure_ascii=False))
        check()
