"""Real design repository, spawned worker, immutable reports and revision propagation."""

import pytest
from pypdf import PdfReader

from geopy_lepro.application.designs.demo import synthetic_design, synthetic_pile_model
from geopy_lepro.application.designs.service import DesignService
from geopy_lepro.application.investigation.demo import synthetic_water
from geopy_lepro.application.projects.contracts import ProjectError
from geopy_lepro.infrastructure.persistence.projects import LocalProjectGateway
from geopy_lepro.infrastructure.reporting import create_report_service


def approve(api, record):
    for state, who in (("submitted", "Author"), ("checked", "Checker"), ("approved", "Approver")):
        record = api.review(
            record.key,
            record.revision,
            state,
            who,
            "SYNTHETIC workflow, not engineering method approval",
        )
    return record


@pytest.fixture
def project(tmp_path):
    gateway = LocalProjectGateway(tmp_path / "settings", create_report_service())
    session = gateway.create(
        tmp_path / "Pile.ngfproj",
        {"name": "SYNTHETIC pile verification", "code": "SYN-P6", "synthetic": True},
        "Tester",
    )
    evidence = session.seed_investigation_demo("Tester")
    api = session.investigation()
    model = approve(api, api.save_model(None, synthetic_pile_model(evidence), 0, "Author"))
    water = approve(
        api,
        api.save_water(None, synthetic_water(model.key, evidence["water_evidence"]), 0, "Author"),
    )
    service = session.designs()
    record = service.save(None, synthetic_design(model, water), 0, "Tester")
    assert not record.payload["findings"], record.payload["findings"]
    yield session, service, record, model, water, gateway
    session.close()


def test_spawned_calculation_and_all_reports(project, tmp_path):
    session, service, record, _, _, gateway = project
    progress = []
    activity = service.run(
        record.key,
        record.revision,
        "Tester",
        progress=lambda done, total: progress.append((done, total)),
    )
    result = activity.snapshot.payload["details"]["result"]
    assert activity.execution_status.value == "succeeded", result
    case = result["cases"][0]["result"]
    assert case["resistance"]["total_unfactored_kN"] == pytest.approx(
        334.800749509145, rel=0, abs=1e-7
    )
    assert result["worker"]["qt_loaded"] is False
    assert progress == [(0, 1), (1, 1)]
    assert result["overall_assessment"] == "incomplete" and activity.review_status.value == "draft"
    sha = activity.snapshot.sha256
    reports = []
    for fmt in ("pdf", "csv", "xlsx", "png", "svg"):
        report = session.generate_activity_report(activity.activity_id, format=fmt)
        assert report.manifest.activity.snapshot.sha256 == sha
        assert report.artifact_path.stat().st_size > 100
        destination = tmp_path / ("pile-result." + fmt)
        assert session.export_report(report, destination) == destination.resolve()
        assert destination.read_bytes() == report.artifact_path.read_bytes()
        reports.append(report)
    text = "".join(p.extract_text() for p in PdfReader(reports[0].artifact_path).pages)
    assert (
        "Settlement assessment not implemented" in text and "334.800" in text and "blocked" in text
    )
    root = session.root
    session.close()
    reopened = gateway.open(root, "Tester")
    try:
        assert any(a.activity_id == activity.activity_id for a in reopened.activities())
        assert reopened.read_record(record.key).record_id == record.record_id
        assert len(reopened.list_reports()) >= 5
    finally:
        reopened.close()


def test_comparison_retains_invalid_candidates_and_geometry_scopes_factors(project):
    session, service, record, *_ = project
    activity = service.run(
        record.key, record.revision, "Tester", {"diameters": [0.5, 0.75], "toe_depths": [2, 4]}
    )
    result = activity.snapshot.payload["details"]["result"]
    assert len(result["cases"]) == 4
    assert result["status"] == "incomplete"
    assert result["cases"][-1]["result"]["resistance"] == {}
    valid = [c for c in result["cases"] if c["result"]["status"] == "succeeded"]
    assert valid[0]["result"]["factor_arithmetic"]["design_resistance_kN"] is None
    session.generate_activity_report(activity.activity_id, format="svg")


def test_input_actions_basis_and_ground_changes_mark_jobs_stale(project):
    session, service, record, model, _, _ = project
    activity = service.run(record.key, record.revision, "Tester")
    old = activity.snapshot.sha256
    payload = record.payload
    payload["actions"][0]["permanent"] = 150
    saved = service.save(record.key, payload, record.revision, "Tester")
    assert saved.revision == 2
    assert (
        next(
            a for a in session.activities() if a.activity_id == activity.activity_id
        ).freshness_status.value
        == "stale"
    )
    assert (
        next(
            a for a in session.activities() if a.activity_id == activity.activity_id
        ).snapshot.sha256
        == old
    )
    second = service.run(saved.key, saved.revision, "Tester")
    assert second.activity_id != activity.activity_id
    basis = session.read_record("design_basis")
    session.save_record(
        basis.key, basis.kind, dict(basis.payload, notes="Changed basis"), basis.revision, "Tester"
    )
    assert session.read_record(saved.key).freshness == "stale"
    assert (
        next(
            a for a in session.activities() if a.activity_id == second.activity_id
        ).freshness_status.value
        == "stale"
    )


class FailedExecutor:
    def execute(self, *args):
        raise RuntimeError("SYNTHETIC process failure")


def test_cancellation_and_worker_failure_are_reportable_without_partial_results(project):
    session, service, record, *_ = project
    cancelled = service.run(record.key, record.revision, "Tester", cancelled=lambda: True)
    assert cancelled.execution_status.value == "cancelled"
    assert cancelled.snapshot.payload["details"]["result"]["cases"] == []
    session.generate_activity_report(cancelled.activity_id)
    failed = DesignService(session, FailedExecutor()).run(record.key, record.revision, "Tester")
    assert failed.execution_status.value == "failed"
    assert failed.snapshot.payload["details"]["result"]["cases"] == []
    session.generate_activity_report(failed.activity_id, format="xlsx")
    progress = []

    def on_progress(done, total):
        progress.append(done)

    activity = service.run(
        record.key,
        record.revision,
        "Tester",
        {"diameters": [0.4, 0.5], "toe_depths": [2, 3, 4]},
        cancelled=lambda: 1 in progress,
        progress=on_progress,
    )
    assert activity.execution_status.value == "cancelled"
    assert not activity.snapshot.payload["details"]["result"]["cases"]


def test_interrupted_transaction_is_recovered_on_reopen(project):
    session, service, record, _, _, gateway = project
    previous = len(session.activities())

    def fault(phase):
        if phase == "design_before_commit":
            raise OSError("SYNTHETIC interrupted result commit")

    session.fault = fault
    with pytest.raises(OSError):
        service.run(record.key, record.revision, "Tester")
    jobs = [r for r in session.list_records() if r.kind == "design:job"]
    assert jobs[-1].payload["state"] == "running" and "result" not in jobs[-1].payload
    session.fault = lambda phase: None
    root = session.root
    session.close()
    reopened = gateway.open(root, "Tester")
    try:
        recovered = reopened.read_record(jobs[-1].key)
        assert recovered.payload["state"] == "failed" and recovered.payload["result"]["cases"] == []
        assert any(a.activity_type == "pile_job_interrupted" for a in reopened.activities())
        assert len(reopened.activities()) > previous
    finally:
        reopened.close()


def test_no_live_execution_or_duplicate_pile_ids(project, tmp_path):
    session, service, record, _, _, gateway = project
    with pytest.raises(ProjectError, match="Duplicate"):
        service.save(None, record.payload, 0, "Tester")
    live = gateway.create(
        tmp_path / "Live.ngfproj", {"name": "Live", "code": "L6", "synthetic": False}, "Tester"
    )
    try:
        with pytest.raises(ProjectError, match="acceptance"):
            live.designs().run("unavailable", 0, "Tester")
    finally:
        live.close()


def test_saved_input_and_calculation_report_safety_and_literals(project, tmp_path, monkeypatch):
    from openpyxl import load_workbook

    import geopy_lepro.infrastructure.reporting.artifact_registry as registry
    from geopy_lepro.application.reports.contracts import ReportCancelled

    session, service, record, *_ = project
    payload = record.payload
    payload["notes"] = "=DANGEROUS_TEXT()"
    record = service.save(record.key, payload, record.revision, "Tester")
    saved = next(
        a
        for a in session.activities()
        if a.activity_type == "pile_input_saved" and a.result_revision == "2"
    )
    for fmt in ("pdf", "csv", "xlsx"):
        assert session.generate_activity_report(
            saved.activity_id, format=fmt
        ).artifact_path.exists()
    calculation = service.run(record.key, record.revision, "Tester")
    for fmt in ("pdf", "csv", "xlsx", "png", "svg"):
        report = session.generate_activity_report(calculation.activity_id, format=fmt)
        count = len(session.list_reports())
        with pytest.raises(ReportCancelled):
            session.generate_activity_report(
                calculation.activity_id, cancelled=lambda: True, format=fmt
            )
        assert len(session.list_reports()) == count
        original = report.artifact_path.read_bytes()
        destination = tmp_path / ("existing." + fmt)
        destination.write_bytes(b"previous valid artifact")
        assert session.export_report(report, None) is None
        for error in (PermissionError("Denied"), OSError("Interrupted replace")):
            with monkeypatch.context() as patch:

                def fail(*args, error=error):
                    raise error

                patch.setattr(registry.os, "replace", fail)
                with pytest.raises(type(error)):
                    session.export_report(report, destination)
            assert destination.read_bytes() == b"previous valid artifact"
            assert report.artifact_path.read_bytes() == original
        session.export_report(report, destination)
        assert destination.read_bytes() == original
        if fmt == "xlsx":
            book = load_workbook(report.artifact_path, data_only=False)
            assert all(c.data_type != "f" for sheet in book for row in sheet for c in row)
            book.close()
    renderer = __import__(
        "geopy_lepro.infrastructure.reporting.renderers.import_tables", fromlist=["write_tables"]
    )
    before = len(session.list_reports())

    def interrupted(path, *args):
        path.write_bytes(b"partial bytes")
        raise OSError("SYNTHETIC interrupted rendering")

    with monkeypatch.context() as patch:
        patch.setattr(renderer, "write_tables", interrupted)
        with pytest.raises(OSError):
            session.generate_activity_report(calculation.activity_id, format="xlsx")
    assert len(session.list_reports()) == before


def crashing_worker(candidates, connection, stop):
    connection.close()  # Simulate a child exiting before producing a completed batch.


def test_real_worker_exit_and_inflight_input_revision(project, monkeypatch):
    from geopy_lepro.engineering.foundationdesign_py.axial import run_axial
    from geopy_lepro.infrastructure.workers import designs as worker_module

    session, service, record, *_ = project
    with monkeypatch.context() as patch:
        patch.setattr(worker_module, "design_worker", crashing_worker)
        failed = service.run(record.key, record.revision, "Tester")
    assert (
        failed.execution_status.value == "failed"
        and not failed.snapshot.payload["details"]["result"]["cases"]
    )

    class ChangedExecutor:
        def execute(self, candidates, cancelled, progress):
            result = run_axial(candidates[0][1])
            revised = record.payload
            revised["actions"][0]["permanent"] = 333
            service.save(record.key, revised, record.revision, "Concurrent editor")
            return {"cases": [{"candidate": candidates[0][0], "result": result}]}

    activity = DesignService(session, ChangedExecutor()).run(record.key, record.revision, "Tester")
    assert activity.execution_status.value == "failed"
    assert activity.freshness_status.value == "stale"
    assert activity.snapshot.payload["details"]["result"]["cases"] == []
