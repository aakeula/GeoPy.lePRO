from __future__ import annotations

import hashlib
import json
from dataclasses import FrozenInstanceError, replace
from pathlib import Path

import pytest
from pypdf import PdfReader

from geopy_lepro.application.reports.activity_reports import BootstrapReportService
from geopy_lepro.application.reports.contracts import (
    ActivityReportRequest,
    ReportCancelled,
    manifest_from_dict,
    manifest_to_dict,
)
from geopy_lepro.domain.activities import ActivitySnapshot, FreshnessStatus
from geopy_lepro.infrastructure.reporting import create_report_service
from geopy_lepro.infrastructure.reporting.artifact_registry import FileReportRegistry


def test_snapshot_copies_nested_inputs_and_has_canonical_hash():
    original = {"z": [1, {"reading": "observed"}], "a": "units"}
    snapshot = ActivitySnapshot.capture(original)
    original["z"][1]["reading"] = "changed"
    snapshot.payload["z"][1]["reading"] = "also changed"
    assert snapshot.payload["z"][1]["reading"] == "observed"
    equivalent = ActivitySnapshot.capture({"a": "units", "z": [1, {"reading": "observed"}]})
    assert snapshot.sha256 == equivalent.sha256
    with pytest.raises(FrozenInstanceError):
        snapshot.canonical_json = "{}"


@pytest.mark.parametrize("payload", [{"value": float("nan")}, {"value": float("inf")}])
def test_snapshot_rejects_nonfinite_json(payload):
    with pytest.raises(ValueError):
        ActivitySnapshot.capture(payload)


def test_real_diagnostic_activity_generates_pdf_and_registered_provenance(tmp_path):
    service = create_report_service()
    diagnostics = {"Array diagnostic": "Synthetic array check completed", "Renderer": "ReportLab"}
    report = service.generate_bootstrap_report(tmp_path / "register", diagnostics)
    artifact = report.artifact_path.read_bytes()
    assert artifact.startswith(b"%PDF-")
    assert artifact.rstrip().endswith(b"%%EOF")
    assert report.manifest.artifact_sha256 == hashlib.sha256(artifact).hexdigest()
    assert report.manifest.artifact_size == len(artifact)
    assert report.preview_path == report.artifact_path
    rendered_text = "\n".join(page.extract_text() for page in PdfReader(report.artifact_path).pages)
    for expected in (
        "GeoPy.lePRO",
        "Synthetic array check completed",
        "Array diagnostic",
        "not an engineering result",
        "DRAFT",
        "CURRENT",
        "SUCCEEDED",
        report.manifest.activity.input_revision,
        report.manifest.activity.snapshot.sha256,
        str(report.manifest.report_id),
        "Text only; no engineering quantities",
    ):
        assert expected in rendered_text
    assert service.list_reports(tmp_path / "register") == (report,)
    manifest_path = report.artifact_path.parent / "manifest.json"
    manifest_data = json.loads(manifest_path.read_text(encoding="utf-8"))
    activity = manifest_data["activity"]
    assert activity["snapshot"]["diagnostics"] == diagnostics
    assert activity["snapshot"]["synthetic"] is True
    for field in (
        "activity_id",
        "project_id",
        "entity_ids",
        "input_revision",
        "result_revision",
        "basis_revision",
        "method_versions",
        "configuration_versions",
        "units",
        "author",
        "execution_status",
        "review_status",
        "freshness_status",
        "evidence",
        "warnings",
    ):
        assert activity[field], field
    assert activity["review_status"] == "draft"
    assert "not an engineering result" in " ".join(activity["warnings"])
    assert manifest_from_dict(manifest_to_dict(report.manifest)) == report.manifest


def test_manifest_rejects_modified_snapshot(tmp_path):
    report = create_report_service().generate_bootstrap_report(
        tmp_path / "register",
        {"value": "captured"},
    )
    data = manifest_to_dict(report.manifest)
    data["activity"]["snapshot"]["diagnostics"]["value"] = "edited"
    with pytest.raises(ValueError, match="snapshot checksum"):
        manifest_from_dict(data)


def test_export_is_a_copy_of_snapshot_without_rerunning_renderer(tmp_path, monkeypatch):
    service = create_report_service()
    report = service.generate_bootstrap_report(tmp_path / "register", {"value": "captured"})
    old_bytes = report.artifact_path.read_bytes()

    def must_not_render(*args, **kwargs):
        raise AssertionError("Export must not render again")

    monkeypatch.setattr(service._renderer, "render", must_not_render)
    destination = tmp_path / "Export é and spaces.pdf"
    destination.write_bytes(b"previous export to replace after successful staging")
    assert service.export_report(report, destination) == destination.resolve()
    assert destination.read_bytes() == old_bytes
    assert report.artifact_path.read_bytes() == old_bytes


def test_cancelled_save_as_creates_nothing(tmp_path):
    service = create_report_service()
    report = service.generate_bootstrap_report(tmp_path / "register", {})
    before = set(tmp_path.rglob("*"))
    assert service.export_report(report, None) is None
    assert set(tmp_path.rglob("*")) == before


def test_failed_atomic_replace_preserves_destination_and_source(tmp_path, monkeypatch):
    service = create_report_service()
    report = service.generate_bootstrap_report(tmp_path / "register", {"value": "captured"})
    original = report.artifact_path.read_bytes()
    destination = tmp_path / "already-issued.pdf"
    destination.write_bytes(b"previous valid deliverable")

    def denied(source, target):
        raise PermissionError("Synthetic denied access")

    monkeypatch.setattr("geopy_lepro.infrastructure.reporting.artifact_registry.os.replace", denied)
    with pytest.raises(PermissionError, match="denied access"):
        service.export_report(report, destination)
    assert destination.read_bytes() == b"previous valid deliverable"
    assert report.artifact_path.read_bytes() == original
    assert list(tmp_path.glob(".geopy-export-*.tmp")) == []


def test_unavailable_destination_preserves_registered_report(tmp_path):
    service = create_report_service()
    report = service.generate_bootstrap_report(tmp_path / "register", {})
    original = report.artifact_path.read_bytes()
    with pytest.raises(FileNotFoundError):
        service.export_report(report, tmp_path / "missing-directory" / "out.pdf")
    assert report.artifact_path.read_bytes() == original


def test_export_cannot_overwrite_registered_manifest_or_other_report(tmp_path):
    service = create_report_service()
    first = service.generate_bootstrap_report(tmp_path / "register", {"value": "first"})
    second = service.generate_bootstrap_report(tmp_path / "register", {"value": "second"})
    original = second.artifact_path.read_bytes()
    with pytest.raises(ValueError, match="outside the immutable"):
        service.export_report(first, second.artifact_path)
    assert second.artifact_path.read_bytes() == original


def test_corrupted_artifact_refuses_export_and_preserves_destination(tmp_path):
    service = create_report_service()
    report = service.generate_bootstrap_report(tmp_path / "register", {})
    report.artifact_path.write_bytes(b"corrupt")
    destination = tmp_path / "prior.pdf"
    destination.write_bytes(b"prior")
    with pytest.raises(ValueError, match="checksum mismatch"):
        service.export_report(report, destination)
    assert destination.read_bytes() == b"prior"


def test_regeneration_and_stale_source_preserve_old_issued_artifact(tmp_path):
    service = create_report_service()
    first = service.generate_bootstrap_report(tmp_path / "register", {"value": "original"})
    original = first.artifact_path.read_bytes()
    stale_activity = replace(first.manifest.activity, freshness_status=FreshnessStatus.STALE)
    request = ActivityReportRequest(
        stale_activity,
        "Historical bootstrap diagnostic",
        report_revision="2",
    )
    second = service.generate_activity_report(tmp_path / "register", request)
    assert first.manifest.report_id != second.manifest.report_id
    assert first.artifact_path.read_bytes() == original
    assert second.manifest.activity.freshness_status is FreshnessStatus.STALE
    assert second.manifest.activity.snapshot.sha256 == first.manifest.activity.snapshot.sha256
    assert len(service.list_reports(tmp_path / "register")) == 2
    rendered_text = "\n".join(page.extract_text() for page in PdfReader(second.artifact_path).pages)
    assert "STALE" in rendered_text


def test_cancelled_generation_registers_no_artifact(tmp_path):
    service = create_report_service()
    with pytest.raises(ReportCancelled):
        service.generate_bootstrap_report(tmp_path / "register", {}, cancelled=lambda: True)
    assert service.list_reports(tmp_path / "register") == ()
    assert not (tmp_path / "register").exists()


def test_partial_renderer_failure_leaves_no_registration(tmp_path):
    class BrokenRenderer:
        renderer_id = "broken-test-renderer"
        renderer_version = "1"

        def render(self, request, report_id, generated_at, output: Path, cancelled):
            output.write_bytes(b"%PDF-partial")
            raise OSError("Synthetic disk-full write failure")

    service = BootstrapReportService(BrokenRenderer(), FileReportRegistry())
    with pytest.raises(OSError, match="disk-full"):
        service.generate_bootstrap_report(tmp_path / "register", {})
    assert list((tmp_path / "register").iterdir()) == []


def test_truncated_renderer_output_cannot_enter_register(tmp_path):
    class TruncatedRenderer:
        renderer_id = "truncated-test-renderer"
        renderer_version = "1"

        def render(self, request, report_id, generated_at, output, cancelled):
            output.write_bytes(b"%PDF-incomplete")

    service = BootstrapReportService(TruncatedRenderer(), FileReportRegistry())
    with pytest.raises(ValueError, match="incomplete PDF"):
        service.generate_bootstrap_report(tmp_path / "register", {})
    assert list((tmp_path / "register").iterdir()) == []


def test_late_cancellation_leaves_no_registration(tmp_path):
    class CancelAfterRender:
        renderer_id = "cancel-test-renderer"
        renderer_version = "1"

        def render(self, request, report_id, generated_at, output, cancelled):
            output.write_bytes(b"%PDF-staged")
            state["cancelled"] = True

    state = {"cancelled": False}
    service = BootstrapReportService(CancelAfterRender(), FileReportRegistry())
    with pytest.raises(ReportCancelled):
        service.generate_bootstrap_report(
            tmp_path / "register",
            {},
            cancelled=lambda: state["cancelled"],
        )
    assert list((tmp_path / "register").iterdir()) == []
