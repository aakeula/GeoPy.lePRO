"""Reporting composition; adapters are injected into application use cases."""

from geopy_lepro.application.reports.activity_reports import BootstrapReportService
from geopy_lepro.infrastructure.reporting.artifact_registry import FileReportRegistry
from geopy_lepro.infrastructure.reporting.renderers.import_tables import ActivityRenderer


def create_report_service() -> BootstrapReportService:
    return BootstrapReportService(ActivityRenderer(), FileReportRegistry())


__all__ = ["create_report_service"]
