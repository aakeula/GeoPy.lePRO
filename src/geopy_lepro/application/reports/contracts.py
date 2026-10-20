"""Reporting ports and contracts, independent of renderer adapters and Qt."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Protocol
from uuid import UUID

from geopy_lepro.domain.activities import (
    ActivityRecord,
    ActivitySnapshot,
    EvidenceReference,
    ExecutionStatus,
    FreshnessStatus,
    ReviewStatus,
)


class ReportCancelled(Exception):
    """Generation was cancelled before an artifact was registered."""


def available_formats(activity):
    formats = ["pdf", "csv", "xlsx"] if activity.module != "bootstrap" else ["pdf"]
    if activity.module != "bootstrap":
        formats.append("zip")
    details = activity.snapshot.payload.get("details", {})
    result = details.get("result", {})
    record = details.get("record", {})
    meaningful = False
    if activity.module == "monitoring":
        meaningful = any(
            r.get("value") is not None for r in record.get("result", {}).get("rows", [])
        )
    elif activity.module == "quality":
        plans = (
            [result["plan"]]
            if result.get("plan")
            else [
                r["payload"]["result"]["plan"]
                for r in result.get("deviations", [])
                if r["payload"].get("result", {}).get("plan")
            ]
        )
        meaningful = bool(plans) and all(p["references"] == plans[0]["references"] for p in plans)
    elif activity.module == "static_test":
        meaningful = any(
            s.get("points") for p in result.get("plots", []) for s in p.get("series", [])
        )
    elif activity.module == "construction":
        meaningful = bool(result.get("comparison"))
    elif activity.module == "pit":
        from geopy_lepro.application.reports.pit_content import pit_result
        meaningful=bool(pit_result(details).get("impacts"))
    elif activity.module == "structural":
        model = details.get("input", details.get("record", {}))
        meaningful = bool(model.get("bars"))
    elif activity.module == "group":
        model = details.get("input", details.get("record", {}))
        meaningful = bool(model.get("piles"))
    elif activity.module == "settlement":
        meaningful = any(c["result"].get("steps") for c in result.get("cases", []))
    elif activity.module == "design":
        meaningful = bool(result.get("cases"))
    elif activity.module in {"investigation", "ground_model"}:
        model = details.get("model_snapshot", record)
        meaningful = (
            bool(result.get("rows"))
            or details.get("operation") == "borehole_log"
            or bool(model.get("layers") and model.get("length_unit") == "m")
        )
    if meaningful:
        formats.extend(["png", "svg"])
    return tuple(formats)


@dataclass(frozen=True, slots=True)
class EvidenceMember:
    evidence_id: str
    name: str
    sha256: str
    path: Path


@dataclass(frozen=True, slots=True)
class ActivityReportRequest:
    activity: ActivityRecord
    title: str
    report_revision: str = "1"
    format: str = "pdf"

    evidence_members: tuple[EvidenceMember, ...] = ()

    def __post_init__(self) -> None:
        if self.format not in available_formats(self.activity):
            raise ValueError(
                "Unsupported report format for this stored activity; available: "
                + ", ".join(available_formats(self.activity))
            )
        if not self.title.strip() or not self.report_revision.strip():
            raise ValueError("Title and report revision are required")


@dataclass(frozen=True, slots=True)
class ReportManifest:
    report_id: UUID
    generated_at: datetime
    report_revision: str
    activity: ActivityRecord
    renderer_id: str
    renderer_version: str
    artifact_name: str
    artifact_sha256: str
    artifact_size: int
    format: str = "pdf"
    schema_version: int = 1

    def __post_init__(self) -> None:
        if self.generated_at.utcoffset() is None:
            raise ValueError("Generation time requires a timezone")
        if len(self.artifact_sha256) != 64 or any(
            char not in "0123456789abcdef" for char in self.artifact_sha256
        ):
            raise ValueError("Artifact SHA-256 must be a lowercase hexadecimal digest")
        if self.artifact_size <= 0:
            raise ValueError("An artifact must not be empty")
        if (
            self.format not in {"pdf", "csv", "xlsx", "png", "svg", "zip"}
            or not self.artifact_name.lower().endswith("." + self.format)
            or Path(self.artifact_name).name != self.artifact_name
        ):
            raise ValueError("Artifact name must be a filename")


@dataclass(frozen=True, slots=True)
class RegisteredReport:
    manifest: ReportManifest
    artifact_path: Path

    @property
    def preview_path(self) -> Path:
        return self.artifact_path


class ReportRenderer(Protocol):
    renderer_id: str
    renderer_version: str

    def render(
        self,
        request: ActivityReportRequest,
        report_id: UUID,
        generated_at: datetime,
        output: Path,
        cancelled: Callable[[], bool],
    ) -> None: ...


class ReportRegistry(Protocol):
    def generate(
        self,
        root: Path,
        request: ActivityReportRequest,
        renderer: ReportRenderer,
        cancelled: Callable[[], bool],
    ) -> RegisteredReport: ...

    def list_reports(self, root: Path) -> tuple[RegisteredReport, ...]: ...

    def export_report(self, report: RegisteredReport, destination: Path | None) -> Path | None: ...


def manifest_to_dict(manifest: ReportManifest) -> dict:
    activity = manifest.activity
    return {
        "schema_version": manifest.schema_version,
        "report_id": str(manifest.report_id),
        "generated_at": manifest.generated_at.isoformat(),
        "report_revision": manifest.report_revision,
        "renderer_id": manifest.renderer_id,
        "renderer_version": manifest.renderer_version,
        "artifact_name": manifest.artifact_name,
        "artifact_sha256": manifest.artifact_sha256,
        "artifact_size": manifest.artifact_size,
        "format": manifest.format,
        "activity": {
            "activity_id": str(activity.activity_id),
            "project_id": str(activity.project_id),
            **{
                key: getattr(activity, key)
                for key in (
                    "project_code",
                    "project_name",
                    "module",
                    "activity_type",
                    "entity_ids",
                    "input_revision",
                    "result_revision",
                    "basis_revision",
                    "method_versions",
                    "configuration_versions",
                    "software_versions",
                    "units",
                    "author",
                    "assumptions",
                    "warnings",
                    "unsupported_capabilities",
                    "standard_editions",
                )
            },
            "completed_at": activity.completed_at.isoformat(),
            "execution_status": activity.execution_status.value,
            "review_status": activity.review_status.value,
            "freshness_status": activity.freshness_status.value,
            "evidence": [
                {
                    "reference_id": item.reference_id,
                    "description": item.description,
                    "content_sha256": item.content_sha256,
                }
                for item in activity.evidence
            ],
            "snapshot": activity.snapshot.payload,
            "snapshot_sha256": activity.snapshot.sha256,
        },
    }


def manifest_from_dict(data: dict) -> ReportManifest:
    if data["schema_version"] != 1:
        raise ValueError("Unsupported report manifest schema")
    activity_data = dict(data["activity"])
    snapshot = ActivitySnapshot.capture(activity_data.pop("snapshot"))
    if snapshot.sha256 != activity_data.pop("snapshot_sha256"):
        raise ValueError("Activity snapshot checksum mismatch")
    activity_data["activity_id"] = UUID(activity_data["activity_id"])
    activity_data["project_id"] = UUID(activity_data["project_id"])
    activity_data["completed_at"] = datetime.fromisoformat(activity_data["completed_at"])
    activity_data["execution_status"] = ExecutionStatus(activity_data["execution_status"])
    activity_data["review_status"] = ReviewStatus(activity_data["review_status"])
    activity_data["freshness_status"] = FreshnessStatus(activity_data["freshness_status"])
    activity_data["evidence"] = tuple(EvidenceReference(**row) for row in activity_data["evidence"])
    activity_data["snapshot"] = snapshot
    return ReportManifest(
        **{
            key: value
            for key, value in data.items()
            if key
            not in (
                "activity",
                "report_id",
                "generated_at",
            )
        },
        report_id=UUID(data["report_id"]),
        generated_at=datetime.fromisoformat(data["generated_at"]),
        activity=ActivityRecord(**activity_data),
    )
