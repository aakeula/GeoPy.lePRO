"Shared report use cases for immutable activity snapshots and bootstrap diagnostics."

from __future__ import annotations

from collections.abc import Callable, Mapping
from datetime import UTC, datetime
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from uuid import NAMESPACE_URL, uuid4, uuid5

from geopy_lepro.application.reports.contracts import (
    ActivityReportRequest,
    RegisteredReport,
    ReportRegistry,
    ReportRenderer,
)
from geopy_lepro.domain.activities import (
    ActivityRecord,
    ActivitySnapshot,
    EvidenceReference,
    ExecutionStatus,
    FreshnessStatus,
    ReviewStatus,
)


class BootstrapReportService:
    def __init__(self, renderer: ReportRenderer, registry: ReportRegistry) -> None:
        self._renderer = renderer
        self._registry = registry

    def generate_activity_report(
        self,
        root: Path,
        request: ActivityReportRequest,
        cancelled: Callable[[], bool] | None = None,
    ) -> RegisteredReport:
        return self._registry.generate(
            Path(root), request, self._renderer, cancelled or (lambda: False)
        )

    def generate_bootstrap_report(
        self,
        root: Path,
        diagnostics: Mapping[str, str],
        cancelled: Callable[[], bool] | None = None,
    ) -> RegisteredReport:
        """Capture diagnostic text once; rendering and export never run a solver."""
        diagnostic_values = {str(key): str(value) for key, value in diagnostics.items()}
        dependencies = []
        for name in ("geopy-lepro", "PySide6", "numpy", "scipy", "reportlab"):
            try:
                dependencies.append((name, version(name)))
            except PackageNotFoundError:
                dependencies.append((name, "version metadata unavailable"))
        snapshot = ActivitySnapshot.capture(
            {
                "synthetic": True,
                "diagnostics": diagnostic_values,
                "scope": "Repository bootstrap and deployment diagnostic only",
            }
        )
        activity = ActivityRecord(
            activity_id=uuid4(),
            project_id=uuid5(NAMESPACE_URL, "geopy_lepro:synthetic-bootstrap"),
            project_code="SYNTHETIC",
            project_name="Synthetic bootstrap demonstration",
            module="bootstrap",
            activity_type="deployment_diagnostic",
            entity_ids=("bootstrap-environment",),
            input_revision="bootstrap-input-1",
            result_revision="bootstrap-diagnostic-1",
            basis_revision="not-applicable-bootstrap",
            method_versions=(("bootstrap-diagnostics", "1"),),
            configuration_versions=(("bootstrap-report", "1"),),
            software_versions=tuple(dependencies),
            units=(("Diagnostic values", "Text only; no engineering quantities"),),
            author="Local operator (unverified attribution)",
            completed_at=datetime.now(UTC),
            execution_status=ExecutionStatus.SUCCEEDED,
            review_status=ReviewStatus.DRAFT,
            freshness_status=FreshnessStatus.CURRENT,
            evidence=(
                EvidenceReference(
                    "bootstrap-input-snapshot",
                    "Captured synthetic diagnostic values",
                    snapshot.sha256,
                ),
            ),
            assumptions=("This report describes the development environment at capture time.",),
            warnings=(
                "SYNTHETIC BOOTSTRAP DIAGNOSTIC - not an engineering result.",
                "Clean Windows machine qualification has not been established by this report.",
                "Draft output with unverified local author attribution.",
            ),
            unsupported_capabilities=(
                "Production geotechnical calculations are not implemented.",
                "This diagnostic does not evaluate project storage or engineering approval.",
            ),
            snapshot=snapshot,
            standard_editions=("Not applicable: bootstrap diagnostic only",),
        )
        return self.generate_activity_report(
            root,
            ActivityReportRequest(activity, "Bootstrap deployment diagnostic"),
            cancelled,
        )

    def list_reports(self, root: Path) -> tuple[RegisteredReport, ...]:
        return self._registry.list_reports(Path(root))

    def export_report(
        self,
        report: RegisteredReport,
        destination: Path | None,
    ) -> Path | None:
        return self._registry.export_report(report, destination)
