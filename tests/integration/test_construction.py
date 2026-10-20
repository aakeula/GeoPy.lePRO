"""Atomic pile-linked construction records, ledger, revisions and stored reports."""

from uuid import uuid4

import pytest
from pypdf import PdfReader

from geopy_lepro.application.construction.demo import configuration, installation, ticket
from geopy_lepro.application.projects.contracts import OperationCancelled, ProjectError
from geopy_lepro.infrastructure.persistence.projects import LocalProjectGateway
from geopy_lepro.infrastructure.reporting import create_report_service


@pytest.fixture
def project(tmp_path):
    gateway = LocalProjectGateway(tmp_path / "settings", create_report_service())
    session = gateway.create(
        tmp_path / "SYN.ngfproj",
        dict(name="SYNTHETIC construction", code="SYN7", synthetic=True),
        "Tester",
    )
    design = session.design_save(
        "design:input:" + str(uuid4()),
        dict(
            pile=dict(
                id="SYN-P1",
                diameter=1,
                length=10,
                head_level=10,
                toe_level=0,
                unit="m",
                datum="SYN datum",
            ),
            dependencies={},
            findings=["Construction fixture only"],
        ),
        0,
        "Tester",
    )
    path = tmp_path / "original-ticket.txt"
    path.write_text("SYNTHETIC concrete ticket evidence; no site record")
    attachment = session.add_attachment(path, "Tester")
    api = session.construction()
    data = installation(design)
    data["attachment_ids"] = [attachment["attachment_id"]]
    record = api.save("installation", data, "Tester")
    yield session, api, record, design, attachment, gateway
    session.close()


def saved_ticket(project):
    session, api, record, _, attachment, _ = project
    return api.save(
        "ticket", ticket(record.payload["pile_uuid"], [attachment["attachment_id"]]), "Tester"
    )


def test_installation_complete_incomplete_and_linked_uuid(project):
    s, api, r, d, *_ = project
    assert not r.payload["findings"] and r.payload["pile_uuid"] == d.record_id
    assert r.payload["planned"]["toe_level"] == 0 and r.payload["actual"]["cutoff_level"] == 9
    with pytest.raises(ProjectError, match="already"):
        api.save("installation", installation(d), "Tester")
    data = r.payload
    data["base_cleaning"] = ""
    data["correction_reason"] = "SYN missing field correction"
    changed = api.save("installation", data, "Tester", r.key, r.revision)
    assert "Missing base_cleaning" in changed.payload["findings"]
    assert s.record_revision(r.key, 1).payload["base_cleaning"]
    assert any("base_cleaning" in i.payload["description"] for i in api.records("issue"))
    with pytest.raises(ProjectError):
        api.review(changed.key, changed.revision, "submitted", "Author", "Missing record")


def test_duplicate_ticket_allocations_corrections_and_stale(project):
    s, api, r, *_ = project
    t = saved_ticket(project)
    with pytest.raises(ProjectError, match="Duplicate"):
        api.save("ticket", t.payload, "Tester")
    bad = t.payload
    bad["ticket_id"] = "SYN-other"
    with pytest.raises(ProjectError, match="Allocation"):
        api.save("ticket", bad, "Tester")
    activity = api.run(r.key, configuration(), "Tester")
    assert activity.snapshot.payload["details"]["result"]["volumes"]["placed_m3"] == 8
    changed = t.payload
    changed["returned"] = 1
    changed["allocations"][0]["quantity"] = 7.5
    changed["correction_reason"] = "SYN returned volume corrected"
    revised = api.save("ticket", changed, "Tester", t.key, t.revision)
    assert revised.revision == 2 and s.record_revision(t.key, 1).payload["returned"] == 0.5
    assert (
        next(
            a for a in s.activities() if a.activity_id == activity.activity_id
        ).freshness_status.value
        == "stale"
    )
    assert (
        api.run(r.key, configuration(), "Tester").snapshot.payload["details"]["result"]["volumes"][
            "placed_m3"
        ]
        == 7.5
    )


def test_reports_snapshot_reopen_and_backup(project, tmp_path):
    s, api, r, d, att, gateway = project
    saved_ticket(project)
    activity = api.run(r.key, configuration(), "Tester")
    sha = activity.snapshot.sha256
    for fmt in ("pdf", "csv", "xlsx", "png", "svg"):
        report = s.generate_activity_report(activity.activity_id, format=fmt)
        path = s.export_report(report, tmp_path / ("reconciliation." + fmt))
        assert path.exists()
        assert report.manifest.activity.snapshot.sha256 == sha
        if fmt == "pdf":
            assert (
                "Concrete" in "".join(p.extract_text() for p in PdfReader(path).pages)
                or path.stat().st_size > 1000
            )
    for kind in ("installation", "ticket"):
        record = api.records(kind)[0]
        a = next(a for a in s.activities() if record.record_id in a.entity_ids)
        for fmt in ("pdf", "csv", "xlsx"):
            s.generate_activity_report(a.activity_id, format=fmt)
        assert att["sha256"] in str(a.evidence)
    backup = s.backup(tmp_path / "construction.ngfpack")
    restored = gateway.restore(backup, tmp_path / "Restored.ngfproj", "Tester")
    other = gateway.open(restored, "Tester")
    try:
        assert len(other.construction().records()) >= 3 and len(other.list_reports()) == 11
    finally:
        other.close()
    root = s.root
    s.close()
    reopened = gateway.open(root, "Tester")
    try:
        assert (
            reopened.record_revision(d.key, 1).record_id == d.record_id
            and len(reopened.list_reports()) == 11
        )
    finally:
        reopened.close()


def test_review_evidence_and_issue_closure(project):
    s, api, r, _, att, _ = project
    data = dict(
        installation_key=r.key,
        evidence_kind="strength_certificate",
        observed_date="2026-10-19",
        description="SYN certificate",
        specimen_id="SYN-S1",
        test_date="2026-11-16",
        reported_result=30,
        result_unit="MPa",
        requirements_reference="SYN project concrete requirements; no standard threshold",
        attachment_ids=[att["attachment_id"]],
    )
    api.save("metadata", {"requirements_reference": data["requirements_reference"]}, "Author")
    evidence = api.save("evidence", data, "Author")
    for state, who in [("submitted", "Author"), ("checked", "Checker"), ("approved", "Approver")]:
        evidence = api.review(
            evidence.key, evidence.revision, state, who, "SYN local review; no pile acceptance"
        )
    assert evidence.payload["evidence_status"] == "accepted"
    issue = api.save(
        "issue",
        dict(
            installation_key=r.key,
            description="SYN departure",
            responsible_person="Engineer",
            disposition="SYN reviewed instruction",
            reviewer_comments="SYN evidence reviewed",
            attachment_ids=[att["attachment_id"]],
        ),
        "Author",
    )
    with pytest.raises(ProjectError):
        api.review(issue.key, issue.revision, "approved", "Approver", "Cannot skip checks")
    for state, who in [("submitted", "Author"), ("checked", "Checker"), ("approved", "Approver")]:
        issue = api.review(issue.key, issue.revision, state, who, "SYN disposition")
    assert issue.payload["issue_status"] == "closed"
    for record in (evidence, issue):
        activity = next(a for a in s.activities() if record.record_id in a.entity_ids)
        s.generate_activity_report(activity.activity_id)


def test_transaction_cancel_and_no_uncommitted_results(project):
    s, api, r, *_ = project
    saved_ticket(project)
    before = len(api.records())
    with pytest.raises(OperationCancelled):
        api.run(r.key, configuration(), "Tester", lambda: True)
    assert len(api.records()) == before

    def fault(phase):
        if phase == "construction_before_commit":
            raise OSError("SYN interruption")

    s.fault = fault
    with pytest.raises(OSError):
        api.run(r.key, configuration(), "Tester")
    s.fault = lambda phase: None
    assert len(api.records()) == before


def test_reference_mismatch_timestamps_and_no_depth_inference(project):
    s, api, r, *_ = project
    t = saved_ticket(project)
    data = t.payload
    data["allocations"][0]["extent"]["datum"] = "different"
    data["delivery_time"] = "ambiguous"
    data["correction_reason"] = "SYN contradictory source"
    api.save("ticket", data, "Tester", t.key, t.revision)
    activity = api.run(r.key, configuration(), "Tester")
    result = activity.snapshot.payload["details"]["result"]
    assert "comparison" not in result and not result["curve"] and result["diagnostics"]
    s.generate_activity_report(activity.activity_id)
    with pytest.raises(ValueError):
        s.generate_activity_report(activity.activity_id, format="png")


def test_split_ticket_and_new_ticket_invalidate_ledger_snapshot(project):
    s, api, r, d, att, _ = project
    other_design = s.design_save(
        "design:input:" + str(uuid4()),
        dict(pile=dict(d.payload["pile"], id="SYN-P2"), dependencies={}),
        0,
        "Tester",
    )
    other = api.save("installation", installation(other_design), "Tester")
    t = ticket(r.payload["pile_uuid"], [att["attachment_id"]])
    t["allocations"][0]["quantity"] = 5
    allocation = dict(
        t["allocations"][0],
        allocation_id="SYN-A002",
        pile_uuid=other.payload["pile_uuid"],
        quantity=3,
    )
    t["allocations"].append(allocation)
    api.save("ticket", t, "Tester")
    first = api.run(r.key, configuration(), "Tester")
    second = api.run(other.key, configuration(), "Tester")
    assert first.snapshot.payload["details"]["result"]["volumes"]["placed_m3"] == 5
    assert second.snapshot.payload["details"]["result"]["volumes"]["placed_m3"] == 3
    new = ticket(r.payload["pile_uuid"], [att["attachment_id"]])
    new["ticket_id"] = "SYN-T002"
    new["allocations"][0]["allocation_id"] = "SYN-A003"
    api.save("ticket", new, "Tester")
    assert (
        next(a for a in s.activities() if a.activity_id == first.activity_id).freshness_status.value
        == "stale"
    )
    assert (
        api.run(r.key, configuration(), "Tester").snapshot.payload["details"]["result"]["volumes"][
            "placed_m3"
        ]
        == 13
    )


def test_geometry_revision_flags_design_jobs_without_overwriting_design(project):
    s, api, r, d, *_ = project
    job = s.design_begin(
        dict(
            operation="SYNTHETIC diagnostic fixture",
            source_input_id=d.record_id,
            dependencies={d.key: d.revision},
        ),
        "Tester",
    )
    before = d.canonical_json
    changed = r.payload
    changed["actual"]["diameter"] = 1.1
    changed["correction_reason"] = "SYN recorded diameter correction"
    api.save("installation", changed, "Tester", r.key, r.revision)
    assert s.read_record(job.key).freshness == "stale"
    assert s.read_record(d.key).canonical_json == before
    assert any(
        "design comparisons" in issue.payload["description"] for issue in api.records("issue")
    )


def test_export_safety_cancellation_and_interruption(project, tmp_path, monkeypatch):
    import geopy_lepro.infrastructure.reporting.artifact_registry as registry
    from geopy_lepro.application.reports.contracts import ReportCancelled

    s, api, r, *_ = project
    saved_ticket(project)
    activity = api.run(r.key, configuration(), "Tester")
    with pytest.raises(ReportCancelled):
        s.generate_activity_report(activity.activity_id, cancelled=lambda: True)
    report = s.generate_activity_report(activity.activity_id)
    assert s.export_report(report, None) is None
    dest = tmp_path / "existing.pdf"
    dest.write_bytes(b"previous")
    # Native overwrite confirmation belongs to the UI; atomic export preserves existing on failure.
    original = registry.os.replace
    monkeypatch.setattr(
        registry.os, "replace", lambda *a: (_ for _ in ()).throw(PermissionError("SYN denied"))
    )
    with pytest.raises(PermissionError):
        s.export_report(report, dest)
    assert dest.read_bytes() == b"previous"
    monkeypatch.setattr(registry.os, "replace", original)
    s.export_report(report, dest)
    assert dest.read_bytes().startswith(b"%PDF")


def test_ticket_chronology_and_identifier_history_are_traceable(project):
    s, api, r, _, att, _ = project
    data = ticket(r.payload["pile_uuid"], [att["attachment_id"]])
    data["allocations"][0]["placement_start"] = "2026-10-19T08:00:00+01:00"
    record = api.save("ticket", data, "Tester")
    assert any("chronology" in f for f in record.payload["findings"])
    assert any("chronology" in i.payload["description"] for i in api.records("issue"))
    changed = record.payload
    changed["ticket_id"] = "SYN-corrected-ID"
    changed["correction_reason"] = "SYN correction of original identifier"
    api.save("ticket", changed, "Tester", record.key, record.revision)
    original = ticket(r.payload["pile_uuid"], [att["attachment_id"]])
    original["allocations"][0]["allocation_id"] = "SYN-new-allocation"
    with pytest.raises(ProjectError, match="Duplicate"):
        api.save("ticket", original, "Tester")


def test_missing_and_revised_project_requirement_evidence(project):
    s, api, r, _, att, _ = project
    data = dict(
        installation_key=r.key,
        evidence_kind="inspection",
        observed_date="2026-10-19",
        description="SYN inspection",
        requirements_reference="SYN-REQ",
        attachment_ids=[att["attachment_id"]],
    )
    evidence = api.save("evidence", data, "Author")
    assert evidence.payload["evidence_status"] == "pending"
    with pytest.raises(ProjectError):
        api.review(evidence.key, evidence.revision, "submitted", "Author", "Missing configuration")
    requirement = api.save("metadata", {"requirements_reference": "SYN-REQ"}, "Author")
    data["correction_reason"] = "SYN link configured requirement"
    revised = api.save("evidence", data, "Author", evidence.key, evidence.revision)
    assert requirement.key in revised.payload["dependencies"] and not revised.payload["findings"]
    api.save(
        "metadata",
        dict(
            requirement.payload,
            requirements_reference="SYN-REQ revised",
            correction_reason="SYN requirements revision",
        ),
        "Author",
        requirement.key,
        requirement.revision,
    )
    assert s.read_record(revised.key).freshness == "stale"


def test_construction_spreadsheet_values_are_literal(project, tmp_path):
    from openpyxl import load_workbook

    s, api, r, *_ = project
    data = r.payload
    data["encountered_strata"] = "=MALICIOUS_TEXT()"
    data["correction_reason"] = "SYN literal export check"
    record = api.save("installation", data, "Tester", r.key, r.revision)
    activity = next(
        a
        for a in s.activities()
        if record.record_id in a.entity_ids and a.activity_type == "installation_saved"
    )
    report = s.generate_activity_report(activity.activity_id, format="xlsx")
    path = s.export_report(report, tmp_path / "literal.xlsx")
    workbook = load_workbook(path, data_only=False)
    cells = [cell for sheet in workbook for row in sheet for cell in row]
    assert not any(c.data_type == "f" for c in cells)
    assert any("MALICIOUS_TEXT" in str(c.value) for c in cells)
    assert (
        activity.snapshot.payload["details"]["record"]["encountered_strata"] == "=MALICIOUS_TEXT()"
    )
