"""Independent status transitions; all reviewer identities here are FICTIONAL TEST ONLY."""

import copy
import json
from pathlib import Path

import pytest
from pypdf import PdfReader

from geopy_lepro.application.projects.contracts import ProjectError
from geopy_lepro.application.validation.service import ValidationService
from geopy_lepro.domain.validation import EngineeringValidation as EV
from geopy_lepro.engineering.geoprobe_py.spt import correct_spt
from geopy_lepro.infrastructure.persistence.projects import LocalProjectGateway
from geopy_lepro.infrastructure.reporting import create_report_service

FIXTURE = Path(__file__).resolve().parents[2] / "examples/validation/synthetic_spt_benchmark.json"


@pytest.fixture
def context(tmp_path):
    gateway = LocalProjectGateway(tmp_path / "settings", create_report_service())
    session = gateway.create(
        tmp_path / "review.ngfproj",
        dict(name="SYNTHETIC REVIEW TEST", code="SYN", synthetic=True),
        "Test operator",
    )
    api = session.validation_reviews()
    attachment = session.add_attachment(FIXTURE, "Test operator")
    data = json.loads(FIXTURE.read_text(encoding="utf-8"))
    data["evidence_ids"] = [attachment["attachment_id"]]
    data["benchmarks"][0]["source_evidence_id"] = attachment["attachment_id"]
    package = api.package(data, "Test operator")
    output = tmp_path / "SYN-actual-results.json"
    actual = correct_spt(data["benchmarks"][0]["inputs"])["n60"]
    output.write_text(json.dumps(dict(n60=actual, build_id=api.build_id)), encoding="utf-8")
    actual_evidence = session.add_attachment(output, "Test operator")
    yield session, api, package, attachment, actual_evidence, gateway
    session.close()


def run(context, value=40):
    _, api, package, _, actual, _ = context
    return api.benchmark_run(
        package.key,
        {"SYN-N60-40": dict(value=value, unit="blows/0.30m")},
        [actual["attachment_id"]],
        "Test operator",
    )


def fictional_review(context, decision="accepted with restrictions"):
    _, api, package, source, actual, _ = context
    return dict(
        decision=decision,
        reviewer_name="FICTIONAL TEST REVIEWER",
        organization="TEST ONLY",
        qualifications="Fictional test qualification; no credential asserted",
        registration="Not applicable: fictional test",
        relationship="Fictional external test role",
        conflicts="Fictional no conflicts declaration",
        independence_rationale="State-machine fixture only",
        independent=True,
        scope=package.payload["scope"],
        build_id=api.build_id,
        findings="TEST ONLY acceptance of synthetic arithmetic",
        unresolved_issues=[],
        restrictions=["Synthetic arithmetic only; no field validation"],
        date="2026-10-19",
        review_document_id=source["attachment_id"],
        evidence_reviewed_ids=[source["attachment_id"], actual["attachment_id"]],
        requirement_dispositions={
            r: dict(finding="TEST ONLY disposition", evidence_id=source["attachment_id"])
            for r in package.payload["validation_requirements"]
        },
    )


def authorize(context):
    _, api, _, source, _, _ = context
    api.authority(
        ["Test registrar"],
        "FICTIONAL TEST local authority",
        [source["attachment_id"]],
        "Test operator",
    )


def test_pass_never_implies_independent_review(context):
    run(context)
    _, api, package, *_ = context
    status = api.status(package.key)
    assert status["software_verification"] == "passed"
    assert status["engineering_validation"] == "not assessed"
    assert status["independent_review"] == "not requested"
    assert not status["reviewed_use"]
    api.review(package.key, dict(decision="pending", reviewer_name=None), "Test operator")
    assert api.status(package.key)["independent_review"] == "pending"


def test_missing_evidence_and_unauthorized_cannot_approve(context):
    _, api, package, source, *_ = context
    with pytest.raises(ProjectError):
        api.review(package.key, dict(decision="accepted"), "Test operator")
    run(context)
    with pytest.raises(ProjectError, match="registrar"):
        api.review(package.key, fictional_review(context), "Test operator")
    authorize(context)
    data = fictional_review(context)
    data["requirement_dispositions"] = {}
    with pytest.raises(ProjectError):
        api.review(package.key, data, "Test registrar")
    with pytest.raises(ProjectError):
        api.assess(
            package.key, EV.VALIDATED, "Not allowed", [source["attachment_id"]], "Test operator"
        )


def test_restrictions_and_failed_verification(context):
    _, api, package, *_ = context
    run(context)
    authorize(context)
    api.review(package.key, fictional_review(context), "Test registrar")
    status = api.status(package.key)
    assert status["reviewed_use"]
    assert status["restrictions"] == ["Synthetic arithmetic only; no field validation"]
    run(context, 41)
    assert api.status(package.key)["engineering_validation"] == "unresolved"
    assert not api.status(package.key)["reviewed_use"]
    with pytest.raises(ProjectError, match="Failed software"):
        api.require_experimental(["spt-explicit-v1"])
    with pytest.raises(ProjectError):
        api.review(package.key, fictional_review(context), "Test registrar")


def test_changed_version_and_build_never_inherit(context):
    session, api, package, *_ = context
    run(context)
    authorize(context)
    api.review(package.key, fictional_review(context), "Test registrar")
    changed = ValidationService(session, "DIFFERENT SOFTWARE BUILD")
    assert not changed.status(package.key)["reviewed_use"]
    data = copy.deepcopy(package.payload)
    data["method_version"] = "2"
    with pytest.raises(ProjectError, match="impact"):
        api.package(data, "Test operator")
    impact = api.impact(
        package.key, "2", "Processing changed", "Revalidate all benchmarks", True, "Test operator"
    )
    data["impact_assessment_key"] = impact.key
    new = api.package(data, "Test operator")
    assert api.status(new.key)["software_verification"] == "not run"
    assert api.status(new.key)["independent_review"] == "not requested"
    assert api.status(package.key)["independent_review"] == "accepted with restrictions"


def test_no_self_generated_expected_and_fixed_tolerances(context):
    _, api, package, *_ = context
    data = copy.deepcopy(package.payload)
    impact = api.impact(package.key, "1", "New evidence", "Review source", True, "Test operator")
    data["impact_assessment_key"] = impact.key
    data["benchmarks"][0]["generated_by_tested_implementation"] = True
    with pytest.raises(ProjectError, match="independent"):
        api.package(data, "Test operator")
    with pytest.raises(ProjectError):
        api.benchmark_run(package.key, {}, data["evidence_ids"], "Test operator")


def test_preliminary_opt_in_requires_current_pass(context):
    session, api, package, *_ = context
    project = session.read_record("project")
    session.save_record(
        "project",
        project.kind,
        dict(project.payload, synthetic=False),
        project.revision,
        "Test operator",
    )
    with pytest.raises(ProjectError, match="acknowledgement"):
        api.require_experimental(["spt-explicit-v1"])
    api.preliminary_policy(["spt-explicit-v1"], True, "Test operator")
    with pytest.raises(ProjectError, match="passing"):
        api.require_experimental(["spt-explicit-v1"])
    run(context)
    assert api.require_experimental(["spt-explicit-v1"])["mode"] == "EXPERIMENTAL PRELIMINARY"
    assert not api.status(package.key)["reviewed_use"]


def test_history_backup_restore_and_dossier(context, tmp_path):
    session, api, package, source, _, gateway = context
    run(context)
    authorize(context)
    api.review(package.key, fictional_review(context), "Test registrar")
    dossier = api.dossier("Test operator")
    activity = next(
        a
        for a in session.activities()
        if a.snapshot.payload.get("details", {}).get("record_key") == dossier.key
    )
    reports = [
        session.generate_activity_report(activity.activity_id, format=f)
        for f in ("pdf", "csv", "xlsx")
    ]
    text = "\n".join(p.extract_text() for p in PdfReader(reports[0].artifact_path).pages)
    assert "accepted with restrictions" in " ".join(text.split())
    assert "not an authenticated" in text
    assert "SYN-N60-40" in text
    assert "FICTIONAL TEST REVIEWER" in text
    assert source["sha256"] in text.replace("\n", "")
    assert session.export_report(reports[0], None) is None
    session.export_report(reports[0], tmp_path / "dossier.pdf")
    archive = session.backup(tmp_path / "evidence.ngfpack")
    restored_path = gateway.restore(archive, tmp_path / "restored.ngfproj", "Test operator")
    restored = gateway.open(restored_path, "Test operator")
    try:
        assert restored.validation_reviews().status(package.key)["restrictions"]
        assert restored.validation_check_evidence([source["attachment_id"]])
        assert len(restored.validation_reviews().records()) == len(api.records())
    finally:
        restored.close()


def test_generic_save_cannot_rewrite_review_history(context):
    session, _, package, *_ = context
    with pytest.raises(ProjectError, match="Validation"):
        session.save_record(package.key, package.kind, dict(approved=True), 1, "Test operator")
    with pytest.raises(ProjectError, match="Validation"):
        session.save_record(package.key, "generic", dict(approved=True), 1, "Test operator")
    with pytest.raises(ProjectError, match="type/key"):
        session.workflow_save(package.key, "model", dict(approved=True), 1, "Test operator")
    assert session.read_record(package.key).payload == package.payload


def test_changed_actual_run_needs_new_review_even_when_passing(context):
    _, api, package, *_ = context
    run(context)
    authorize(context)
    api.review(package.key, fictional_review(context), "Test registrar")
    run(context)
    assert not api.status(package.key)["reviewed_use"]
    assert api.status(package.key)["independent_review"] == "accepted with restrictions"


def test_review_scope_build_and_restrictions_are_required(context):
    _, api, package, *_ = context
    run(context)
    authorize(context)
    for field, value in (
        ("scope", "Unsupported broad scope"),
        ("build_id", "other build"),
        ("restrictions", []),
        ("independent", False),
    ):
        data = fictional_review(context)
        data[field] = value
        with pytest.raises(ProjectError):
            api.review(package.key, data, "Test registrar")


def test_altered_evidence_blocks_reviewed_and_experimental_use(context):
    session, api, package, source, *_ = context
    run(context)
    authorize(context)
    api.review(package.key, fictional_review(context), "Test registrar")
    original = session.attachment_path(source["attachment_id"])
    saved = original.read_bytes()
    try:
        original.write_bytes(b"ALTERED TEST EVIDENCE")
        assert not api.status(package.key)["reviewed_use"]
        with pytest.raises(ProjectError, match="integrity"):
            api.require_experimental(["spt-explicit-v1"])
    finally:
        original.write_bytes(saved)


def test_builtin_runner_preserves_independent_expected_and_reports_failure(context):
    _, api, package, *_ = context
    actual = api.run_spt_benchmarks(package.key, "Test operator")
    assert actual.payload["software_verification"] == "passed"
    assert actual.payload["method_basis"]["benchmarks"][0]["expected"] == 40
    assert api.status(package.key)["independent_review"] == "not requested"
    data = copy.deepcopy(package.payload)
    impact = api.impact(
        package.key,
        "1",
        "Test malformed actual input",
        "Failure must remain failed",
        True,
        "Test operator",
    )
    data["impact_assessment_key"] = impact.key
    data["benchmarks"][0]["inputs"]["factors"] = {}
    failed_package = api.package(data, "Test operator")
    failed = api.run_spt_benchmarks(failed_package.key, "Test operator")
    assert failed.payload["software_verification"] == "failed"
    assert failed.payload["results"][0]["actual"]["value"] is None


def test_real_activity_exports_cancel_overwrite_denied_and_interrupted(
    context, tmp_path, monkeypatch
):
    from geopy_lepro.application.reports.contracts import ReportCancelled

    session, api, package, *_ = context
    api.review(
        package.key,
        dict(decision="pending", reviewer_name=None, findings="=SUM(1,1)"),
        "Test operator",
    )
    dossier = api.dossier("Test operator")
    activity = next(
        a
        for a in session.activities()
        if a.snapshot.payload.get("details", {}).get("record_key") == dossier.key
    )
    with pytest.raises(ReportCancelled):
        session.generate_activity_report(activity.activity_id, cancelled=lambda: True)
    report = session.generate_activity_report(activity.activity_id)
    original = report.artifact_path.read_bytes()
    destination = tmp_path / "issued.pdf"
    destination.write_bytes(b"Prior deliverable")
    for error in (PermissionError, InterruptedError):
        with monkeypatch.context() as patch:

            def fail_replace(source, target, error=error):
                raise error("TEST ONLY interrupted or denied save")

            patch.setattr(
                "geopy_lepro.infrastructure.reporting.artifact_registry.os.replace", fail_replace
            )
            with pytest.raises(error):
                session.export_report(report, destination)
        assert destination.read_bytes() == b"Prior deliverable"
        assert report.artifact_path.read_bytes() == original
    session.export_report(report, destination)
    assert destination.read_bytes() == original
    xlsx = session.generate_activity_report(activity.activity_id, format="xlsx")
    from openpyxl import load_workbook

    book = load_workbook(xlsx.artifact_path, data_only=False)
    try:
        assert all(c.data_type != "f" for sheet in book for row in sheet for c in row)
    finally:
        book.close()


def test_preliminary_analysis_retains_numerical_guards(context):
    from geopy_lepro.application.investigation.demo import synthetic_spt_configuration

    session, api, _, *_ = context
    session.seed_investigation_demo("Test operator")
    project = session.read_record("project")
    session.save_record(
        "project",
        project.kind,
        dict(project.payload, synthetic=False),
        project.revision,
        "Test operator",
    )
    run(context)
    api.preliminary_policy(["spt-explicit-v1"], True, "Test operator")
    keys = [r.key for r in session.list_records() if r.kind == "imported:spt"]
    config = synthetic_spt_configuration()
    activity = session.investigation().run_spt_profile(keys, config, "Test operator")
    result = activity.snapshot.payload["details"]["result"]
    assert result["rows"][0]["n60"] == pytest.approx(40)
    assert "PRELIMINARY" in activity.snapshot.payload["details"]["label"]
    config["factors"].pop("CR")
    incomplete = session.investigation().run_spt_profile(keys, config, "Test operator")
    assert incomplete.snapshot.payload["details"]["result"]["status"] == "incomplete"


def test_malformed_review_types_cannot_create_acceptance(context):
    _, api, package, source, *_ = context
    with pytest.raises(ProjectError):
        api.authority("Test registrar", "Invalid type", [source["attachment_id"]], "Test operator")
    run(context)
    authorize(context)
    for field, value in (
        ("restrictions", "Unstructured restriction"),
        ("restrictions", None),
        ("reviewer_name", True),
    ):
        data = fictional_review(context)
        data[field] = value
        with pytest.raises(ProjectError):
            api.review(package.key, data, "Test registrar")
    assert not api.status(package.key)["reviewed_use"]
