"""Numerical section activity/report/revision lifecycle and non-adoption gates."""

import copy

import pytest
from pypdf import PdfReader

from geopy_lepro.application.projects.contracts import ProjectError
from geopy_lepro.application.structural.demo import pending_basis, synthetic_model
from geopy_lepro.application.structural.service import StructuralService
from geopy_lepro.engineering.foundationdesign_py.structural.sections import solve
from geopy_lepro.infrastructure.persistence.projects import LocalProjectGateway
from geopy_lepro.infrastructure.reporting import create_report_service


@pytest.fixture
def section_project(tmp_path):
    gateway = LocalProjectGateway(tmp_path / "settings", create_report_service())
    s = gateway.create(
        tmp_path / "SYN-section.ngfproj",
        dict(name="SYNTHETIC section", code="SYN11D", synthetic=True),
        "Tester",
    )
    try:
        r = s.structural().save(None, synthetic_model(), 0, "Tester")
        yield s, r, gateway
    finally:
        s.close()


def test_spawn_reports_restore_stale(section_project, tmp_path):
    s, r, gateway = section_project
    setup = next(a for a in s.activities() if r.record_id in a.entity_ids)
    assert setup.module == "structural"
    s.generate_activity_report(setup.activity_id)
    variant = copy.deepcopy(r.payload)
    variant["settings"]["edge_subdivisions"] *= 2
    a = s.structural().run(
        r.key, "Tester", sensitivity=[dict(label="Boundary sampling x2", model=variant)]
    )
    assert a.execution_status.value == "succeeded", a.snapshot.payload
    result = a.snapshot.payload["details"]["result"]
    assert result["overall_assessment"] == "incomplete" and not result["worker"]["qt_loaded"]
    assert len(result["cases"]) == 2
    for fmt in ("pdf", "csv", "xlsx", "png", "svg", "zip"):
        report = s.generate_activity_report(a.activity_id, format=fmt)
        assert report.manifest.activity.snapshot.sha256 == a.snapshot.sha256
        path = s.export_report(report, tmp_path / ("section." + fmt))
        assert path.stat().st_size > 100
        if fmt == "pdf":
            text = "".join(p.extract_text() for p in PdfReader(path).pages)
            assert all(
                word in text for word in ("EXPERIMENTAL", "INCOMPLETE", "PENDING", "DISABLED")
            )
    job = next(r for r in s.list_records() if r.kind == "structural:job")
    review = s.structural().request_review(job.key, "SYN review pending", "Tester")
    activity = next(a for a in s.activities() if review.record_id in a.entity_ids)
    s.generate_activity_report(activity.activity_id)
    backup = s.backup(tmp_path / "section.ngfpack")
    restored = gateway.open(
        gateway.restore(backup, tmp_path / "restored.ngfproj", "Tester"), "Tester"
    )
    try:
        assert restored.read_record(job.key).payload == job.payload
        assert restored.read_record(review.key).payload == review.payload
    finally:
        restored.close()
    s.structural().save(
        r.key, dict(r.payload, name="Changed material/model revision"), r.revision, "Tester"
    )
    assert s.read_record(job.key).freshness == "stale"
    assert s.read_record(review.key).freshness == "stale"
    assert s.read_record(job.key).payload == job.payload


def test_basis_drafts_no_code_adoption(section_project):
    s, _, _ = section_project
    p = pending_basis()
    r = s.structural().save_basis(p, "Tester")
    a = next(a for a in s.activities() if r.record_id in a.entity_ids)
    s.generate_activity_report(a.activity_id)
    assert r.kind == "structural:basis"
    with pytest.raises(ProjectError, match="separate profile version"):
        s.structural().save_basis(dict(p, edition="Future explicitly supplied edition"), "Tester")
    future = s.structural().save_basis(
        dict(p, profile_version="2", edition="Pending external confirmation"), "Tester"
    )
    assert future.key != r.key and s.read_record(r.key).payload["profile"]["edition"] is None
    for operation in (
        lambda: s.structural().require_formal_use(),
        lambda: s.structural().save_basis(dict(p, status="approved"), "Tester"),
    ):
        with pytest.raises(ProjectError):
            operation()


def test_verification_not_review(section_project):
    s, _, _ = section_project
    data = s.structural().numerical_validation("Tester")
    status = data["status"]
    assert status["software_verification"] == "passed"
    assert status["engineering_validation"] == "not assessed"
    assert status["independent_review"] == "pending" and not status["reviewed_use"]
    with pytest.raises(ProjectError):
        s.structural().require_formal_use()


def test_cancel_failure_rollback_recovery(section_project):
    s, r, gateway = section_project
    a = s.structural().run(r.key, "Tester", cancelled=lambda: True)
    assert a.execution_status.value == "cancelled"
    assert not a.snapshot.payload["details"]["result"]["cases"]
    value = r.payload
    value["actions"][0]["components"][0]["N"] = 1e7
    r = s.structural().save(r.key, value, r.revision, "Tester")
    a = s.structural().run(r.key, "Tester")
    assert a.execution_status.value == "failed"

    def fault(phase):
        if phase == "structural_input_before_commit":
            raise RuntimeError("Injected rollback")

    s.fault = fault
    with pytest.raises(RuntimeError):
        s.structural().save(r.key, r.payload, r.revision, "Tester")
    assert s.read_record(r.key).revision == r.revision
    s.fault = lambda _: None
    job = s.structural_begin(
        dict(
            operation="structural_section_analysis",
            input=r.payload,
            dependencies={r.key: r.revision},
        ),
        "Tester",
    )
    s.close()
    reopened = gateway.open(s.root, "Tester")
    try:
        assert reopened.read_record(job.key).execution == "failed"
    finally:
        reopened.close()


def test_change_during_compute_discards_results(section_project):
    s, r, _ = section_project

    class ChangingExecutor:
        def execute(self, cases, cancelled, progress):
            result = solve(cases[0][1])
            s.structural().save(
                r.key, dict(r.payload, name="Changed during solve"), r.revision, "Tester"
            )
            return dict(cases=[dict(candidate="Original", result=result)])

    a = StructuralService(s, ChangingExecutor()).run(r.key, "Tester")
    assert a.execution_status.value == "failed" and a.freshness_status.value == "stale"
    assert not a.snapshot.payload["details"]["result"]["cases"]


def test_report_cancel_save_failures(section_project, tmp_path, monkeypatch):
    from geopy_lepro.application.reports.contracts import ReportCancelled
    from geopy_lepro.infrastructure.reporting import artifact_registry

    s, r, _ = section_project
    a = s.structural().run(r.key, "Tester")
    report = s.generate_activity_report(a.activity_id)
    count = len(s.list_reports())
    with pytest.raises(ReportCancelled):
        s.generate_activity_report(a.activity_id, cancelled=lambda: True)
    assert len(s.list_reports()) == count
    target = tmp_path / "old.pdf"
    target.write_bytes(b"old issued artifact")
    assert s.export_report(report, None) is None
    for error in (PermissionError("Denied"), OSError("Interrupted")):
        with monkeypatch.context() as patch:

            def fail(*args, error=error):
                raise error

            patch.setattr(artifact_registry.os, "replace", fail)
            with pytest.raises(type(error)):
                s.export_report(report, target)
        assert target.read_bytes() == b"old issued artifact"
    s.export_report(report, target)
    assert target.read_bytes() == report.artifact_path.read_bytes()


def test_changed_build_preserves_but_stales(section_project, monkeypatch):
    import geopy_lepro.infrastructure.persistence.structural as adapter

    s, r, gateway = section_project
    s.structural().run(r.key, "Tester")
    job = next(v for v in s.list_records() if v.kind == "structural:job")
    s.close()
    monkeypatch.setattr(adapter, "validation_build_id", lambda: "Different test build")
    reopened = gateway.open(s.root, "Tester")
    try:
        assert reopened.read_record(r.key).freshness == "stale"
        assert reopened.read_record(job.key).freshness == "stale"
        assert reopened.read_record(job.key).payload == job.payload
    finally:
        reopened.close()
