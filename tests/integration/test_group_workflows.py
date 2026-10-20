"""Group workflows, immutable evidence, worker failures, reports and revision propagation."""

import copy

import pytest
from pypdf import PdfReader

from geopy_lepro.application.groups.demo import create_demo
from geopy_lepro.application.groups.service import GroupService
from geopy_lepro.application.projects.contracts import ProjectError
from geopy_lepro.engineering.foundationdesign_py.groups import solve
from geopy_lepro.infrastructure.persistence.projects import LocalProjectGateway
from geopy_lepro.infrastructure.reporting import create_report_service


@pytest.fixture
def group_project(tmp_path):
    gateway = LocalProjectGateway(tmp_path / "settings", create_report_service())
    session = gateway.create(
        tmp_path / "SYN-group.ngfproj",
        dict(name="SYNTHETIC group verification", code="SYN11C", synthetic=True),
        "Tester",
    )
    try:
        value = create_demo(session, "Tester")
        record = session.groups().save(None, value, 0, "Tester")
        yield session, record, gateway
    finally:
        session.close()


def test_spawn_activity_reports_backup_restore_and_stale(group_project, tmp_path):
    s, record, gateway = group_project
    setup = next(a for a in s.activities() if record.record_id in a.entity_ids)
    assert setup.module == "group" and setup.evidence
    s.generate_activity_report(setup.activity_id)
    progress = []
    variant = copy.deepcopy(record.payload)
    variant["isolated"]["stiffness_kN_per_m"] /= 2
    variant["isolated"]["source"] = "SYNTHETIC half stiffness sensitivity, no physical claim"
    activity = s.groups().run(
        record.key,
        "Tester",
        progress=lambda a, b: progress.append((a, b)),
        sensitivity=[dict(label="Half isolated stiffness", model=variant)],
    )
    assert activity.execution_status.value == "succeeded", activity.snapshot.payload
    result = activity.snapshot.payload["details"]["result"]
    assert not result["worker"]["qt_loaded"] and len(result["cases"]) == 2 and progress
    assert result["overall_assessment"] == "incomplete"
    from geopy_lepro.application.reports.group_content import group_tables

    variant_rows = group_tables(activity)["Variant input 2"]
    assert any("stiffness_kN_per_m" in str(row[0]) and row[1] == 5000 for row in variant_rows)
    for fmt in ("pdf", "csv", "xlsx", "png", "svg", "zip"):
        report = s.generate_activity_report(activity.activity_id, format=fmt)
        assert report.manifest.activity.snapshot.sha256 == activity.snapshot.sha256
        path = s.export_report(report, tmp_path / ("group." + fmt))
        assert path.stat().st_size > 100
        if fmt == "pdf":
            text = "".join(p.extract_text() for p in PdfReader(path).pages)
            assert "EXPERIMENTAL" in text and "INCOMPLETE" in text and "PENDING" in text
    job = next(r for r in s.list_records() if r.kind == "group:job")
    review = s.groups().request_review(job.key, "SYNTHETIC pending external assessment", "Tester")
    review_activity = next(a for a in s.activities() if review.record_id in a.entity_ids)
    s.generate_activity_report(review_activity.activity_id)
    backup = s.backup(tmp_path / "group.ngfpack")
    path = gateway.restore(backup, tmp_path / "Restored.ngfproj", "Tester")
    restored = gateway.open(path, "Tester")
    try:
        assert restored.read_record(record.key).payload == record.payload
        assert restored.read_record(job.key).payload == job.payload
        assert restored.validation_check_evidence(record.payload["interaction"]["evidence_ids"])
    finally:
        restored.close()
    member = s.read_record(record.payload["piles"][0]["design_key"])
    s.design_save(
        member.key, dict(member.payload, name="Changed design revision"), member.revision, "Tester"
    )
    assert s.read_record(record.key).freshness == "stale"
    assert s.read_record(job.key).freshness == "stale"
    assert s.read_record(review.key).freshness == "stale"
    with pytest.raises(ProjectError):
        s.groups().run(record.key, "Tester")
    issued = s.generate_activity_report(activity.activity_id, format="csv")
    assert issued.manifest.activity.snapshot.sha256 == activity.snapshot.sha256


def test_cancel_failure_recovery_and_rollback(group_project):
    s, record, gateway = group_project
    a = s.groups().run(record.key, "Tester", cancelled=lambda: True)
    assert a.execution_status.value == "cancelled"
    assert a.snapshot.payload["details"]["result"]["cases"] == []
    value = record.payload
    value["actions"][0]["Mx_kNm"] = 1000
    record = s.groups().save(record.key, value, record.revision, "Tester")
    a = s.groups().run(record.key, "Tester")
    assert a.execution_status.value == "failed"
    assert a.snapshot.payload["details"]["result"]["cases"][0]["result"]["cases"][0][
        "tension_required"
    ]

    def fault(phase):
        if phase == "group_input_before_commit":
            raise RuntimeError("Injected transaction rollback")

    s.fault = fault
    with pytest.raises(RuntimeError):
        s.groups().save(record.key, record.payload, record.revision, "Tester")
    assert s.read_record(record.key).revision == record.revision
    s.fault = lambda _: None
    job = s.group_begin(
        dict(
            operation="group_analysis",
            input=record.payload,
            dependencies={record.key: record.revision},
        ),
        "Tester",
    )
    root = s.root
    s.close()
    reopened = gateway.open(root, "Tester")
    try:
        assert reopened.read_record(job.key).execution == "failed"
    finally:
        reopened.close()


def test_invalid_reference_evidence_and_ground(group_project):
    s, record, _ = group_project
    for field in ("uuid", "design_revision", "EA_kN"):
        value = record.payload
        value["piles"][0][field] = "wrong"
        with pytest.raises(ProjectError):
            s.groups().save(None, value, 0, "Tester")
    value = record.payload
    value["interaction"]["evidence_ids"] = ["missing"]
    with pytest.raises(ProjectError):
        s.groups().save(None, value, 0, "Tester")
    water = s.read_record(record.payload["water_key"])
    s.investigation().save_water(water.key, dict(water.payload, depth=2), water.revision, "Tester")
    assert s.read_record(record.key).freshness == "stale"


def test_numerical_validation_keeps_review_pending(group_project):
    s, _, _ = group_project
    result = s.groups().numerical_validation("Tester")
    assert result["status"]["software_verification"] == "passed"
    assert result["status"]["independent_review"] == "pending"
    assert result["status"]["engineering_validation"] == "not assessed"
    assert result["status"]["reviewed_use"] is False
    package = s.read_record(result["package_key"])
    assert all(
        c["generated_by_tested_implementation"] is False for c in package.payload["benchmarks"]
    )


def test_sources_changed_during_solve_discard_result(group_project):
    s, record, _ = group_project

    class ChangingExecutor:
        def execute(self, candidates, cancelled, progress):
            result = solve(candidates[0][1])
            s.groups().save(
                record.key,
                dict(record.payload, name="Changed while calculating"),
                record.revision,
                "Tester",
            )
            return dict(cases=[dict(candidate="Original", result=result)])

    activity = GroupService(s, ChangingExecutor()).run(record.key, "Tester")
    assert activity.execution_status.value == "failed"
    assert activity.freshness_status.value == "stale"
    assert activity.snapshot.payload["details"]["result"]["cases"] == []


def test_report_cancel_overwrite_denied_and_interrupted_save(group_project, tmp_path, monkeypatch):
    from geopy_lepro.application.reports.contracts import ReportCancelled
    from geopy_lepro.infrastructure.reporting import artifact_registry

    s, record, _ = group_project
    activity = s.groups().run(record.key, "Tester")
    report = s.generate_activity_report(activity.activity_id)
    count = len(s.list_reports())
    with pytest.raises(ReportCancelled):
        s.generate_activity_report(activity.activity_id, cancelled=lambda: True)
    assert len(s.list_reports()) == count
    target = tmp_path / "existing.pdf"
    target.write_bytes(b"old issued artifact")
    assert s.export_report(report, None) is None
    for failure in (PermissionError("Denied"), OSError("Interrupted")):
        with monkeypatch.context() as patch:

            def fail(*args, error=failure):
                raise error

            patch.setattr(artifact_registry.os, "replace", fail)
            with pytest.raises(type(failure)):
                s.export_report(report, target)
        assert target.read_bytes() == b"old issued artifact"
    s.export_report(report, target)
    assert target.read_bytes() == report.artifact_path.read_bytes()


def test_changed_build_stales_inputs_and_prior_results(group_project, monkeypatch):
    import geopy_lepro.infrastructure.persistence.groups as adapter

    s, record, gateway = group_project
    s.groups().run(record.key, "Tester")
    job = next(r for r in s.list_records() if r.kind == "group:job")
    s.close()
    monkeypatch.setattr(adapter, "validation_build_id", lambda: "DIFFERENT TEST BUILD")
    reopened = gateway.open(s.root, "Tester")
    try:
        assert reopened.read_record(record.key).freshness == "stale"
        assert reopened.read_record(job.key).freshness == "stale"
        assert reopened.read_record(job.key).payload == job.payload
    finally:
        reopened.close()
