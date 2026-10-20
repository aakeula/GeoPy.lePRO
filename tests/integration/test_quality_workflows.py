"""QA evidence, atomic surveys, attributed closure and immutable dossiers."""

import csv
from uuid import uuid4

import pytest
from openpyxl import load_workbook

from geopy_lepro.application.projects.contracts import ProjectError
from geopy_lepro.domain.quality import SURVEY_FIELDS
from geopy_lepro.infrastructure.persistence.projects import LocalProjectGateway
from geopy_lepro.infrastructure.reporting import create_report_service


@pytest.fixture
def project(tmp_path):
    gateway = LocalProjectGateway(tmp_path / "settings", create_report_service())
    s = gateway.create(
        tmp_path / "SYN.ngfproj", dict(name="SYN QA", code="SYN9", synthetic=True), "Tester"
    )
    d = s.design_save(
        "design:input:" + str(uuid4()),
        dict(
            pile=dict(
                id="SYN-P1",
                diameter=0.6,
                length=10,
                head_level=10,
                toe_level=0,
                unit="m",
                datum="SYN bench",
            ),
            dependencies={},
        ),
        0,
        "Tester",
    )
    api = s.quality()
    pile = next(iter(api.piles()))
    original = tmp_path / "SYN-external-report.txt"
    original.write_text("SYN external reviewed evidence only")
    attachment = s.add_attachment(original, "Tester")["attachment_id"]
    yield s, api, pile, d, attachment, gateway
    s.close()


def approve(api, r):
    for state, name in [("submitted", "Author"), ("checked", "Checker"), ("approved", "Approver")]:
        r = api.review(
            r.key, r.revision, state, name, "SYN local review; not engineering method acceptance"
        )
    return r


def point(pile, role, **changes):
    return dict(
        dict(
            point_id="SYN-" + role,
            pile_id="SYN-P1",
            pile_uuid=pile,
            role=role,
            point_kind="head",
            easting=100 if role == "design" else 100.03,
            northing=200 if role == "design" else 200.04,
            level=10 if role == "design" else 9.98,
            unit="m",
            crs="SYN local Cartesian",
            horizontal_datum="SYN origin",
            vertical_datum="SYN bench",
            reference_level="cutoff",
            survey_date="2026-10-19",
            surveyor="SYN surveyor",
            uncertainty=0,
            source="SYN evidence",
            coordinate_type="projected_cartesian",
        ),
        **changes,
    )


def configured(project):
    s, api, pile, *_ = project
    profile = approve(
        api,
        api.save(
            "profile",
            dict(
                version="SYN-1",
                source="SYN project limit",
                applicability="SYN only",
                limits=dict(radial_m=0.04, absolute_level_m=0.03),
            ),
            "Tester",
        ),
    )
    requirements = approve(
        api,
        api.save(
            "requirements",
            dict(
                version="SYN-1",
                source="SYN project checklist",
                closure_authorities=["Authority"],
                rules=[
                    dict(
                        category="survey", minimum_state="reviewed", source="SYN survey requirement"
                    ),
                    dict(
                        category="integrity_test",
                        attribution="SYN external specialist",
                        report_revision="SYN-R1",
                        minimum_state="accepted",
                        source="SYN external report",
                    ),
                ],
            ),
            "Tester",
        ),
    )
    design = api.save("survey", point(pile, "design"), "Tester")
    measured = api.save("survey", point(pile, "surveyed"), "Tester")
    return design, measured, profile, requirements


def test_deviation_dossier_all_formats_stale_reopen_restore(project, tmp_path):
    s, api, pile, _, _, gateway = project
    design, measured, profile, requirements = configured(project)
    run = api.compare(design.key, measured.key, profile.key, "Tester")
    assert run.payload["result"]["measurements"]["radial_m"] == pytest.approx(0.05, rel=0, abs=1e-9)
    assert len(api.records("issue")) == 1
    dossier = api.dossier(pile, requirements.key, "Tester")
    summary = dossier.payload["result"]
    assert (
        summary["readiness"] == "incomplete"
        and summary["missing_evidence"]
        and summary["open_issues"]
    )
    activity = next(a for a in s.activities() if dossier.record_id in a.entity_ids)
    sha = activity.snapshot.sha256
    for fmt in ("pdf", "csv", "xlsx", "png", "svg"):
        report = s.generate_activity_report(activity.activity_id, format=fmt)
        assert s.export_report(report, tmp_path / ("dossier." + fmt)).exists()
        assert report.manifest.activity.snapshot.sha256 == sha
    data = profile.payload
    data.update(version="SYN-2", revision_reason="Explicit limit revision")
    api.save("profile", data, "Tester", profile.key, profile.revision)
    assert s.read_record(run.key).freshness == s.read_record(dossier.key).freshness == "stale"
    assert (
        next(a for a in s.activities() if a.activity_id == activity.activity_id).snapshot.sha256
        == sha
    )
    backup = s.backup(tmp_path / "qa.ngfpack")
    restored = gateway.restore(backup, tmp_path / "Restored.ngfproj", "Tester")
    copy = gateway.open(restored, "Tester")
    try:
        assert len(copy.quality().records("survey")) == 2 and len(copy.list_reports()) == 5
    finally:
        copy.close()


def test_explicit_matching_duplicates_exclusions_and_atomic_import(project, tmp_path):
    s, api, pile, *_ = project
    path = tmp_path / "SYN-survey.csv"
    rows = [point(pile, "design"), point(pile, "surveyed"), point(pile, "surveyed")]
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=SURVEY_FIELDS)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: row[k] for k in SURVEY_FIELDS})
    attempt = api.start_import(path, "Tester")
    config = dict(
        mapping={k: k for k in SURVEY_FIELDS},
        matches={},
        decimal="dot",
        units_confirmed=True,
        references_confirmed=True,
        coordinate_type="projected_cartesian",
    )
    attempt = api.validate_import(attempt.key, "CSV", config, "Tester")
    assert not attempt.payload["ready"]
    config.update(
        matches={"SYN-P1": pile},
        decisions={"4": dict(action="exclude", reason="SYN duplicated source retained")},
    )
    attempt = api.validate_import(attempt.key, "CSV", config, "Tester")
    assert attempt.payload["ready"], attempt.payload["findings"]

    def fault(phase):
        if phase == "qa_before_commit":
            raise OSError("SYN interrupted commit")

    s.fault = fault
    with pytest.raises(OSError):
        api.commit_import(attempt.key, "Tester")
    s.fault = lambda phase: None
    assert not api.records("survey") and s.read_record(attempt.key).payload["state"] == "validated"
    api.commit_import(attempt.key, "Tester")
    assert len(api.records("survey")) == 2
    assert api.records("survey")[0].payload["lineage"]["sha256"] == attempt.payload["source_sha256"]
    with pytest.raises(ProjectError):
        api.commit_import(attempt.key, "Tester")


def test_external_inconclusive_review_closure_reopen_and_replacement(project):
    s, api, pile, design, attachment, *_ = project
    _, _, _, requirements = configured(project)
    e = api.save(
        "evidence",
        dict(
            pile_uuid=pile,
            category="integrity_test",
            attribution="SYN external specialist",
            report_revision="SYN-R1",
            evidence_state="inconclusive",
            description="SYN no toe reflection; not failure",
            source="SYN external specialist",
            attachment_ids=[attachment],
        ),
        "Tester",
    )
    assert api.evidence_register(pile, requirements.key)["missing_evidence"]
    approved = approve(api, e)
    assert (
        next(
            e
            for e in api.evidence_register(pile, requirements.key)["evidence"]
            if e["key"] == approved.key
        )["state"]
        == "inconclusive"
    )
    issue = api.save(
        "issue",
        dict(
            affected_piles=[pile],
            classification="test_review",
            description="SYN investigate",
            responsible_person="Owner",
            source="SYN",
            affected_caps=["SYN-CAP-1"],
            affected_records=[dict(key=design.key, revision=design.revision)],
        ),
        "Tester",
    )
    issue = api.issue_decision(
        issue.key,
        issue.revision,
        "propose",
        "Author",
        "SYN replacement proposal",
        requirements.key,
        decision="replacement",
    )
    issue = api.issue_decision(
        issue.key, issue.revision, "review", "Checker", "SYN review", requirements.key
    )
    with pytest.raises(ProjectError):
        api.issue_decision(
            issue.key,
            issue.revision,
            "close",
            "Other",
            "SYN close",
            requirements.key,
            evidence_ids=[attachment],
        )
    replacement = s.design_save(
        "design:input:" + str(uuid4()),
        dict(pile=dict(design.payload["pile"], id="SYN-P2"), dependencies={}),
        0,
        "Tester",
    )
    issue = api.issue_decision(
        issue.key,
        issue.revision,
        "close",
        "Authority",
        "SYN supported closure",
        requirements.key,
        evidence_ids=[attachment],
        replacement_pile_uuid=replacement.record_id,
    )
    assert (
        issue.payload["issue_state"] == "closed"
        and issue.payload["replacement_pile_uuid"] == replacement.record_id
    )
    issue = api.issue_decision(
        issue.key, issue.revision, "reopen", "Owner", "New SYN evidence", requirements.key
    )
    assert issue.payload["issue_state"] == "open" and len(issue.payload["history"]) == 4
    assert s.record_revision(issue.key, issue.revision - 1).payload["issue_state"] == "closed"
    assert any(
        i["uuid"] == issue.record_id
        for i in api.evidence_register(replacement.record_id, requirements.key)["issues"]
    )


def test_template_cancellation_and_new_evidence_stales_dossier(project, tmp_path):
    s, api, pile, *_ = project
    design, measured, profile, requirements = configured(project)
    for fmt in ("csv", "xlsx"):
        api.files.template(tmp_path / ("survey." + fmt))
    book = load_workbook(tmp_path / "survey.xlsx")
    assert book["Data"].max_row == 1
    book.close()
    dossier = api.dossier(pile, requirements.key, "Tester")
    cancelled = api.compare(design.key, measured.key, profile.key, "Tester", cancelled=lambda: True)
    assert cancelled.execution == "cancelled" and not cancelled.payload["result"]["measurements"]
    api.save(
        "evidence",
        dict(
            pile_uuid=pile,
            category="inspection",
            evidence_state="pending",
            description="SYN new inspection",
            source="SYN",
        ),
        "Tester",
    )
    assert s.read_record(dossier.key).freshness == "stale"


def test_corresponding_measurements_remain_current_on_evidence_review_and_issued_exports(
    project, tmp_path, monkeypatch
):
    s, api, pile, _, attachment, *_ = project
    design, measured, profile, requirements = configured(project)
    run = api.compare(design.key, measured.key, profile.key, "Tester")
    dossier = api.dossier(pile, requirements.key, "Tester")
    activity = next(a for a in s.activities() if dossier.record_id in a.entity_ids)
    report = s.generate_activity_report(activity.activity_id)
    original = report.artifact_path.read_bytes()
    e = api.save(
        "evidence",
        dict(
            pile_uuid=pile,
            category="inspection",
            evidence_state="accepted",
            description="SYN inspection",
            source="SYN report",
            attribution="SYN checker",
            report_revision="1",
            attachment_ids=[attachment],
        ),
        "Tester",
    )
    approve(api, e)
    assert (
        s.read_record(run.key).freshness == "current"
        and s.read_record(dossier.key).freshness == "stale"
    )
    assert s.export_report(report, None) is None
    destination = tmp_path / "already-issued.pdf"
    destination.write_bytes(b"old issued bytes")

    def denied(*args):
        raise PermissionError("SYN denied/interrupted destination")

    with monkeypatch.context() as context:
        context.setattr("geopy_lepro.infrastructure.reporting.artifact_registry.os.replace", denied)
        with pytest.raises(PermissionError):
            s.export_report(report, destination)
    assert (
        destination.read_bytes() == b"old issued bytes"
        and report.artifact_path.read_bytes() == original
    )
    s.export_report(report, destination)
    assert destination.read_bytes() == original
    with pytest.raises(FileNotFoundError):
        s.export_report(report, tmp_path / "absent" / "out.pdf")
    second = s.generate_activity_report(activity.activity_id)
    assert second.manifest.report_id != report.manifest.report_id
    assert second.manifest.activity.freshness_status.value == "stale"


def test_manual_invalid_rows_profile_draft_and_correction_revisions(project):
    s, api, pile, *_ = project
    rows = [point(pile, "design"), point(pile, "surveyed", crs="unresolved")]
    attempt = api.manual(rows, "Tester")
    assert not attempt.payload["ready"]
    with pytest.raises(ProjectError):
        api.commit_import(attempt.key, "Tester")
    assert not api.records("survey")
    d, m, profile, requirements = configured(project)
    old = m.payload
    changed = dict(
        old, easting=100.02, revision_reason="SYN corrected transcription; original retained"
    )
    revised = api.save("survey", changed, "Tester", m.key, m.revision)
    assert s.record_revision(m.key, m.revision).payload == old
    assert revised.payload["lineage"] == old["lineage"]
    draft = api.save(
        "profile",
        dict(profile.payload, version="SYN-2", revision_reason="SYN limit change"),
        "Tester",
        profile.key,
        profile.revision,
    )
    result = api.compare(d.key, revised.key, draft.key, "Tester").payload["result"]
    assert not result["checks"] and result["findings"]
    with pytest.raises(ProjectError):
        api.save(
            "survey",
            dict(revised.payload, role="revised_design", revision_reason="bad identity"),
            "Tester",
            m.key,
            revised.revision,
        )


def test_malformed_formula_import_cancellation_and_literal_spreadsheet_output(project, tmp_path):
    from openpyxl import Workbook

    s, api, pile, *_ = project
    path = tmp_path / "malformed.xlsx"
    path.write_bytes(b"not an xlsx archive")
    malformed = api.start_import(path, "Tester")
    assert malformed.payload["state"] == "failed"
    report_activity = next(a for a in s.activities() if malformed.record_id in a.entity_ids)
    s.generate_activity_report(report_activity.activity_id)
    book = Workbook()
    book.active.append(SURVEY_FIELDS)
    values = point(pile, "design")
    values["easting"] = "=1+1"
    book.active.append([values[k] for k in SURVEY_FIELDS])
    book.save(path)
    book.close()
    attempt = api.start_import(path, "Tester")
    config = dict(
        mapping={k: k for k in SURVEY_FIELDS},
        matches={"SYN-P1": pile},
        decimal="dot",
        units_confirmed=True,
        references_confirmed=True,
        coordinate_type="projected_cartesian",
    )
    attempt = api.validate_import(attempt.key, "Sheet", config, "Tester")
    assert not attempt.payload["ready"] and "formula" in str(attempt.payload["findings"])
    api.cancel_import(attempt.key, "Tester")
    assert s.read_record(attempt.key).payload["state"] == "cancelled"
    manual = api.manual([point(pile, "surveyed", source="=HYPERLINK(bad)")], "Tester")
    api.commit_import(manual.key, "Tester")
    activity = next(a for a in s.activities() if manual.record_id in a.entity_ids)
    report = s.generate_activity_report(activity.activity_id, format="xlsx")
    data = load_workbook(report.artifact_path)
    assert all(c.data_type != "f" for sheet in data for row in sheet for c in row)
    data.close()


def test_closure_evidence_authority_and_source_change_reopen(project):
    s, api, pile, _, attachment, *_ = project
    d, m, profile, requirements = configured(project)
    api.compare(d.key, m.key, profile.key, "Tester")
    issue = api.records("issue")[0]
    issue = api.issue_decision(
        issue.key,
        issue.revision,
        "propose",
        "Owner",
        "SYN propose",
        requirements.key,
        decision="repair",
    )
    with pytest.raises(ProjectError):
        api.issue_decision(
            issue.key, issue.revision, "review", "Owner", "SYN self review", requirements.key
        )
    issue = api.issue_decision(
        issue.key, issue.revision, "review", "Checker", "SYN checked", requirements.key
    )
    with pytest.raises(ProjectError):
        api.issue_decision(
            issue.key, issue.revision, "close", "Authority", "SYN no evidence", requirements.key
        )
    issue = api.issue_decision(
        issue.key,
        issue.revision,
        "close",
        "Authority",
        "SYN close",
        requirements.key,
        evidence_ids=[attachment],
    )
    changed = dict(profile.payload, version="SYN-2", revision_reason="SYN changed basis")
    api.save("profile", changed, "Tester", profile.key, profile.revision)
    assert s.read_record(issue.key).freshness == "stale"
    reopened = api.issue_decision(
        issue.key,
        issue.revision,
        "reopen",
        "Owner",
        "SYN new basis explicitly acknowledged",
        requirements.key,
    )
    assert reopened.payload["basis_history"] and reopened.payload["issue_state"] == "open"
    assert reopened.freshness == "current"


def test_competing_designs_require_explicit_applicable_basis(project, monkeypatch):
    s, api, pile, design, *_ = project
    original = s.construction

    class References:
        def pile_reference(self, key, revision):
            ref = original().pile_reference(key, revision)
            return dict(ref, pile_uuid=pile)

    monkeypatch.setattr(s, "construction", lambda: References())
    alternative = s.design_save(
        "design:input:" + str(uuid4()),
        dict(design.payload, pile=dict(design.payload["pile"], id="SYN-alt")),
        0,
        "Tester",
    )
    assert api.piles()[pile]["ambiguous_design"]
    assert not api.manual([point(pile, "design")], "Tester").payload["ready"]
    with pytest.raises(ProjectError):
        api.save("survey", point(pile, "design"), "Tester")
    basis = api.save(
        "basis",
        dict(
            pile_uuid=pile,
            design_key=alternative.key,
            design_revision=alternative.revision,
            source="SYN explicit applicable design",
        ),
        "Tester",
    )
    approve(api, basis)
    assert (
        api.piles()[pile]["design_key"] == alternative.key
        and not api.piles()[pile]["ambiguous_design"]
    )
    saved = api.save("survey", point(pile, "design"), "Tester")
    assert saved.payload["design_reference"]["design_uuid"] == alternative.record_id
    approved = s.read_record(basis.key)
    revised = dict(approved.payload, revision_reason="SYN explicit basis change")
    api.save("basis", revised, "Tester", approved.key, approved.revision)
    assert api.piles()[pile]["ambiguous_design"]
    with pytest.raises(ProjectError):
        api.save("survey", point(pile, "surveyed"), "Tester")


def test_reviewed_test_setup_is_not_completed_test_evidence(project):
    from geopy_lepro.application.construction.demo import installation
    from geopy_lepro.application.static_tests.demo import setup as static_setup

    s, api, pile, design, attachment, *_ = project
    installed = s.construction().save("installation", installation(design), "Tester")
    static = s.static_tests()
    setup = static.save("setup", static_setup(installed, design, attachment), "Tester")
    for state, who in (("submitted", "Author"), ("checked", "Checker"), ("approved", "Approver")):
        setup = static.review(
            setup.key, setup.revision, state, who, "SYN setup only; no test readings"
        )
    policy = approve(
        api,
        api.save(
            "requirements",
            dict(
                version="SYN-tests",
                source="SYN specified test",
                closure_authorities=["Authority"],
                rules=[
                    dict(
                        category="static_test",
                        minimum_state="reviewed",
                        source="SYN required performed test",
                    )
                ],
            ),
            "Tester",
        ),
    )
    summary = api.evidence_register(pile, policy.key)
    assert any(e["category"] == "static_test_setup" for e in summary["evidence"])
    assert any("static_test:" in missing for missing in summary["missing_evidence"])
