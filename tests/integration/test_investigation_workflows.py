"""Synthetic investigation activities, immutable evidence and report persistence."""

import pytest
from pypdf import PdfReader

from geopy_lepro.application.investigation.demo import (
    synthetic_model,
    synthetic_spt_configuration,
    synthetic_water,
)
from geopy_lepro.application.projects.contracts import (
    OperationCancelled,
    ProjectError,
    StaleRevision,
)
from geopy_lepro.infrastructure.persistence.projects import LocalProjectGateway
from geopy_lepro.infrastructure.reporting import create_report_service


@pytest.fixture
def project(tmp_path):
    gateway = LocalProjectGateway(tmp_path / "settings", create_report_service())
    session = gateway.create(
        tmp_path / "Synthetic.ngfproj",
        {"name": "SYNTHETIC investigation", "code": "S5", "synthetic": True},
        "Tester",
    )
    evidence = session.seed_investigation_demo("Tester")
    yield session, evidence, gateway
    session.close()


def approve(api, record):
    for target, author in [
        ("submitted", "Author"),
        ("checked", "Checker"),
        ("approved", "Approver"),
    ]:
        record = api.review(
            record.key,
            record.revision,
            target,
            author,
            "SYNTHETIC local workflow verification; not method acceptance",
        )
    return record


def models(session, evidence):
    api = session.investigation()
    model = api.save_model(None, synthetic_model(evidence["model_evidence"]), 0, "Author")
    assert not model.payload["findings"]
    model = approve(api, model)
    water = api.save_water(
        None, synthetic_water(model.key, evidence["water_evidence"]), 0, "Author"
    )
    assert not water.payload["findings"]
    return api, model, approve(api, water)


def test_stress_reports_and_reopening(project, tmp_path):
    session, evidence, gateway = project
    api, model, water = models(session, evidence)
    activity = api.run_stress(model.key, water.key, [0, 1, 2, 5], "Tester")
    details = activity.snapshot.payload["details"]
    assert details["result"]["status"] == "succeeded"
    assert details["result"]["rows"][-1]["effective_kPa"] == pytest.approx(61, abs=1e-8)
    original = activity.snapshot.sha256
    reports = []
    for fmt in ("pdf", "csv", "xlsx", "png", "svg"):
        report = session.generate_activity_report(activity.activity_id, format=fmt)
        reports.append(report)
        assert report.artifact_path.stat().st_size > 100
        assert report.manifest.activity.snapshot.sha256 == original
        copy = session.export_report(report, tmp_path / ("copy." + fmt))
        assert copy.read_bytes() == report.artifact_path.read_bytes()
    text = "".join(page.extract_text() for page in PdfReader(reports[0].artifact_path).pages)
    assert "61" in text and "SYNTHETIC" in text and "FHWA" in text
    path = session.root
    session.close()
    reopened = gateway.open(path, "Tester")
    try:
        assert any(a.activity_id == activity.activity_id for a in reopened.activities())
        assert len(reopened.list_reports()) >= 5
        assert reopened.read_record(model.key).review == "approved"
    finally:
        reopened.close()


def test_staleness_preserves_snapshots(project):
    session, evidence, _ = project
    api, model, water = models(session, evidence)
    activity = api.run_stress(model.key, water.key, [5], "Tester")
    before = activity.snapshot.sha256
    revised = dict(model.payload, notes="Revised synthetic interpretation")
    new = api.save_model(model.key, revised, model.revision, "Author")
    assert new.review == "draft"
    assert session.read_record(water.key).freshness == "stale"
    current = next(a for a in session.activities() if a.activity_id == activity.activity_id)
    assert current.freshness_status.value == "stale"
    assert current.snapshot.sha256 == before
    with pytest.raises((StaleRevision, ProjectError)):
        api.run_stress(model.key, water.key, [5], "Tester")
    report = session.generate_activity_report(activity.activity_id)
    assert report.manifest.activity.freshness_status.value == "stale"


def test_spt_refusal_missing_factors_and_cancellation(project):
    session, _, _ = project
    api = session.investigation()
    keys = [r.key for r in session.list_records() if r.kind == "imported:spt"]
    activity = api.run_spt_profile(keys, synthetic_spt_configuration(), "Tester")
    result = activity.snapshot.payload["details"]["result"]
    assert result["status"] == "incomplete"
    assert [r["n60"] for r in result["rows"][:2]] == pytest.approx([40, 80 / 3], abs=1e-9)
    assert result["rows"][-1]["raw_n"] is None
    for fmt in ("pdf", "csv", "xlsx", "png", "svg"):
        assert session.generate_activity_report(
            activity.activity_id, format=fmt
        ).artifact_path.exists()
    config = synthetic_spt_configuration()
    config["factors"].pop("CR")
    a = api.run_spt_profile(keys, config, "Tester")
    assert all(r["n60"] is None for r in a.snapshot.payload["details"]["result"]["rows"])
    count = len(api.records("run"))
    with pytest.raises(OperationCancelled):
        api.run_spt_profile(keys, config, "Tester", lambda: True)
    assert len(api.records("run")) == count


def test_transactional_rollback_and_review_gate(project):
    session, evidence, _ = project
    api, model, water = models(session, evidence)
    before = len(api.records("run"))
    activities = len(session.activities())
    old = session.fault

    def fault(point):
        if point == "investigation_before_commit":
            raise OSError("simulated interrupted commit")

    session.fault = fault
    try:
        with pytest.raises(OSError):
            api.run_stress(model.key, water.key, [5], "Tester")
    finally:
        session.fault = old
    assert len(api.records("run")) == before and len(session.activities()) == activities
    draft = api.save_model(None, synthetic_model(evidence["model_evidence"]), 0, "Author")
    with pytest.raises(ValueError):
        api.review(draft.key, draft.revision, "approved", "Approver", "No skipped states")
    bad = synthetic_model(evidence["model_evidence"])
    bad["layers"][1]["top"] = 1
    invalid = api.save_model(None, bad, 0, "Author")
    assert invalid.payload["findings"]
    with pytest.raises(ProjectError):
        api.review(invalid.key, invalid.revision, "submitted", "Author", "Invalid")


def test_ground_and_review_reports_and_blocked_live_methods(project, tmp_path):
    session, evidence, gateway = project
    api, model, water = models(session, evidence)
    activities = [a for a in session.activities() if a.module == "ground_model"]
    assert activities
    for activity in (activities[0], activities[-1]):
        for fmt in ("pdf", "csv", "xlsx"):
            report = session.generate_activity_report(activity.activity_id, format=fmt)
            assert report.artifact_path.exists()
    live = gateway.create(
        tmp_path / "Live.ngfproj", {"name": "Live", "code": "L5", "synthetic": False}, "Tester"
    )
    try:
        with pytest.raises(ProjectError, match="review"):
            live.investigation().run_spt_profile([], synthetic_spt_configuration(), "Tester")
    finally:
        live.close()


def test_report_cancellation_and_explicit_recalculation(project):
    from geopy_lepro.application.reports.contracts import ReportCancelled

    session, evidence, _ = project
    api, model, water = models(session, evidence)
    first = api.run_stress(model.key, water.key, [5], "Tester")
    issued = session.generate_activity_report(first.activity_id)
    previous = issued.artifact_path.read_bytes()
    count = len(session.list_reports())
    for fmt in ("pdf", "xlsx", "png", "svg"):
        with pytest.raises(ReportCancelled):
            session.generate_activity_report(first.activity_id, cancelled=lambda: True, format=fmt)
    assert len(session.list_reports()) == count
    assert issued.artifact_path.read_bytes() == previous
    revised = dict(water.payload, depth=2)
    changed = api.save_water(water.key, revised, water.revision, "Author")
    changed = approve(api, changed)
    second = api.run_stress(model.key, changed.key, [5], "Tester")
    assert second.activity_id != first.activity_id
    assert second.snapshot.payload["details"]["result"]["rows"][-1][
        "effective_kPa"
    ] == pytest.approx(69, abs=1e-8)
    assert first.snapshot.payload["details"]["result"]["rows"][-1][
        "effective_kPa"
    ] == pytest.approx(61, abs=1e-8)


def test_invalid_links_and_test_specific_normalization(project):
    session, evidence, _ = project
    api = session.investigation()
    model = synthetic_model(evidence["model_evidence"])
    model["layers"][0]["parameters"][0]["links"] = ["design_basis"]
    invalid = api.save_model(None, model, 0, "Author")
    assert invalid.payload["findings"]
    keys = [r.key for r in session.list_records() if r.kind == "imported:spt"]
    config = synthetic_spt_configuration()
    config["overburden"] = {"method": "spt-cn-sand-sqrt-v1"}
    activity = api.run_spt_profile(keys, config, "Tester")
    results = activity.snapshot.payload["details"]["result"]["rows"]
    assert results[0]["n60"] == pytest.approx(40, abs=1e-9)
    assert all(r["n1_60"] is None for r in results)


def test_source_revision_propagates_and_artifact_saves_are_atomic(project, tmp_path, monkeypatch):
    import geopy_lepro.infrastructure.reporting.artifact_registry as registry

    session, evidence, _ = project
    api, model, water = models(session, evidence)
    stress = api.run_stress(model.key, water.key, [5], "Tester")
    source = session.read_record(evidence["model_evidence"])
    payload = dict(source.payload)
    payload["values"] = dict(payload["values"], description="Revised observation evidence")
    session.save_record(source.key, source.kind, payload, source.revision, "Tester")
    assert session.read_record(model.key).freshness == "stale"
    assert session.read_record(water.key).freshness == "stale"
    assert (
        next(
            a for a in session.activities() if a.activity_id == stress.activity_id
        ).freshness_status.value
        == "stale"
    )
    ground_activity = next(
        a
        for a in session.activities()
        if a.module == "ground_model" and model.record_id in a.entity_ids
    )
    for activity in (stress, ground_activity):
        for fmt in ("pdf", "xlsx", "png", "svg"):
            report = session.generate_activity_report(activity.activity_id, format=fmt)
            destination = tmp_path / (str(activity.activity_id) + "." + fmt)
            destination.write_bytes(b"previous external artifact")
            assert session.export_report(report, None) is None
            with monkeypatch.context() as patch:

                def denied(*args):
                    raise PermissionError("Synthetic denied or interrupted replace")

                patch.setattr(registry.os, "replace", denied)
                with pytest.raises(PermissionError):
                    session.export_report(report, destination)
            assert destination.read_bytes() == b"previous external artifact"
            session.export_report(report, destination)
            assert destination.read_bytes() == report.artifact_path.read_bytes()
