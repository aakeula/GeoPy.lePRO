"""SYNTHETIC monitoring transactions, provenance and response/recovery checks."""

import csv

import pytest
from openpyxl import load_workbook

from geopy_lepro.application.monitoring import demo
from geopy_lepro.application.projects.contracts import OperationCancelled, ProjectError
from geopy_lepro.infrastructure.persistence.projects import LocalProjectGateway
from geopy_lepro.infrastructure.reporting import create_report_service


@pytest.fixture
def project(tmp_path):
    gateway = LocalProjectGateway(tmp_path / "settings", create_report_service())
    s = gateway.create(
        tmp_path / "SYN11E.ngfproj",
        dict(name="SYNTHETIC monitoring", code="SYN11E", synthetic=True),
        "SYN operator",
    )
    yield s, s.monitoring(), gateway
    if not s.closed:
        s.close()


def seeded(project):
    s, api, gateway = project
    d = demo.seed(api, "SYN operator")
    r = api.evaluate_configuration(d["configuration"].key, d["as_of"], "SYN operator")
    return s, api, gateway, d, r


def test_hand_algebra_and_event_dedup(project):
    s, api, _, d, run = seeded(project)
    result = run.payload["result"]
    a = [r for r in result["rows"] if r["point_id"] == "SYN-A"]
    assert a[1]["change"] == pytest.approx(0.006, abs=1e-12)
    assert a[1]["rate"] == pytest.approx(0.003, abs=1e-12)
    assert a[2]["interval_days"] == 1.5
    assert a[2]["rate"] == pytest.approx(0.002, abs=1e-12)
    assert result["differences"][1]["value"] == pytest.approx(0.004, abs=1e-12)
    assert all(a["provisional"] for a in result["assessments"])
    original_events = {e.key: e.payload for e in api.records("event")}
    again = api.evaluate_configuration(d["configuration"].key, d["as_of"], "SYN operator")
    assert again.key != run.key
    assert {e.key: e.payload for e in api.records("event")} == original_events
    assert s.read_record(run.key).payload == run.payload


def test_correction_baseline_stale_history_and_new_series(project):
    s, api, _, d, run = seeded(project)
    o = d["observations"][1]
    corrected = api.save(
        "observation",
        dict(o.payload, reading=107, revision_reason="SYN source transcription correction"),
        "SYN operator",
        o.key,
        o.revision,
    )
    assert corrected.payload["lineage"] == o.payload["lineage"]
    assert s.record_revision(o.key, 1).payload["reading"] == 106
    assert s.read_record(run.key).freshness == "stale"
    old_event_keys = {e.key for e in api.records("event")}
    api.evaluate_configuration(d["configuration"].key, d["as_of"], "SYN operator")
    assert old_event_keys.issubset({e.key for e in api.records("event")})
    p = d["points"][0]
    api.change_series(
        p.key,
        p.revision,
        "instrument_replacement",
        "2026-10-05T00:00:00Z",
        "SYN replacement",
        {"schedule": None},
        "SYN operator",
    )
    assert s.read_record(d["baselines"][0].key).freshness == "stale"
    with pytest.raises(ProjectError, match="stale"):
        api.evaluate_configuration(d["configuration"].key, d["as_of"], "SYN operator")
    with pytest.raises(ProjectError, match="series"):
        api.save("observation", dict(o.payload, timestamp="2026-10-06T00:00:00Z"), "SYN operator")
    assert len(api.records("series_event")) == 1


def test_responses_do_not_auto_close_and_require_evidence(project, tmp_path):
    _, api, _, d, _ = seeded(project)
    event = next(e for e in api.records("event") if e.payload["category"] == "threshold")
    event = api.respond(
        event.key, event.revision, "acknowledge", "SYN acknowledged", "", "SYN observer"
    )
    assert event.payload["status"] == "acknowledged"
    with pytest.raises(ProjectError):
        api.respond(
            event.key,
            event.revision,
            "close",
            "SYN closure",
            "SYN conclusion",
            "SYN responsible person",
        )
    event = api.respond(
        event.key, event.revision, "investigate", "SYN verify benchmark", "", "SYN observer"
    )
    event = api.respond(
        event.key,
        event.revision,
        "disposition",
        "SYN investigation complete",
        "SYN monitoring continues; no adequacy claim",
        "SYN responsible person",
    )
    evidence = tmp_path / "SYN-disposition.txt"
    evidence.write_text("SYNTHETIC TEST ONLY; not a real engineering review")
    attachment = api.repository.add_attachment(evidence, "SYN operator")["attachment_id"]
    event = api.respond(
        event.key,
        event.revision,
        "close",
        "SYN explicit reviewed disposition",
        "SYN test closure",
        "SYN responsible person",
        [attachment],
    )
    assert event.payload["status"] == "closed"
    api.evaluate_configuration(d["configuration"].key, d["as_of"], "SYN operator")
    assert api.get(event.key, "event").payload["status"] == "closed"
    assert len(api.get(event.key, "event").payload["history"]) == 4


def csv_source(path, p, rows):
    fields = (
        "point_id",
        "series_id",
        "timestamp",
        "reading",
        "unit",
        "observer",
        "source",
        "quality",
        "notes",
        "reference_datum",
        "attachment_ids",
    )
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(fields)
        for time, value, quality in rows:
            writer.writerow(
                [
                    p.payload["point_id"],
                    p.payload["series_id"],
                    time,
                    value,
                    "mm",
                    "SYN observer",
                    "SYN source",
                    quality,
                    "SYNTHETIC ONLY",
                    p.payload["datum"],
                    "",
                ]
            )
    return {f: f for f in fields}


def test_import_originals_exclusions_duplicates_and_rollback(project, tmp_path):
    s, api, _ = project
    p = api.save("point", demo.point(s.project_id, "C"), "SYN operator")
    path = tmp_path / "SYN-observations.csv"
    mapping = csv_source(
        path,
        p,
        [
            ("2026-10-01T00:00:00Z", 100, "good"),
            ("03/10/26", 106, "good"),
            ("2026-10-01T00:00:00Z", 101, "good"),
        ],
    )
    attempt = api.start_import(path, "SYN operator")
    attempt = api.validate_import(
        attempt.key, attempt.revision, "CSV", mapping, True, {}, "SYN operator"
    )
    assert len(attempt.payload["findings"]) == 2
    with pytest.raises(ProjectError):
        api.commit_import(attempt.key, attempt.revision, "SYN operator")
    attempt = api.validate_import(
        attempt.key,
        attempt.revision,
        "CSV",
        mapping,
        True,
        {"3": "SYN ambiguous date excluded", "4": "SYN duplicate excluded"},
        "SYN operator",
    )
    assert not attempt.payload["findings"]

    def fail(phase):
        if phase == "monitor_before_commit":
            raise OSError("SYN interrupted transaction")

    s.fault = fail
    with pytest.raises(OSError):
        api.commit_import(attempt.key, attempt.revision, "SYN operator")
    assert not api.records("observation")
    assert api.get(attempt.key, "import").payload["state"] == "validated"
    s.fault = lambda _: None
    committed = api.commit_import(attempt.key, attempt.revision, "SYN operator")
    assert committed.payload["included"] == 1 and committed.payload["excluded"] == 2
    o = api.records("observation")[0]
    assert o.payload["lineage"]["row"] == 2
    assert o.payload["lineage"]["sha256"] == committed.payload["source_sha256"]
    assert (
        s.attachment_path(committed.payload["attachment_ids"][0]).read_bytes() == path.read_bytes()
    )
    again = api.start_import(path, "SYN operator")
    again = api.validate_import(again.key, again.revision, "CSV", mapping, True, {}, "SYN operator")
    assert any("Duplicate" in f for f in again.payload["findings"])


def test_cancellation_failed_import_and_namespace_guard(project, tmp_path):
    s, api, _ = project
    p = api.save("point", demo.point(s.project_id, "C"), "SYN operator")
    with pytest.raises(ProjectError, match="application workflow"):
        s.save_record("monitor:point:bad", "monitor:point", p.payload, 0, "SYN operator")
    path = tmp_path / "malformed.csv"
    path.write_text("point_id,point_id\nx,y")
    attempt = api.start_import(path, "SYN operator")
    assert attempt.payload["state"] == "failed"
    assert attempt.payload["source_sha256"]
    path = tmp_path / "SYN.csv"
    mapping = csv_source(path, p, [("2026-10-01T00:00:00Z", "", "missing")])
    attempt = api.start_import(path, "SYN operator")
    attempt = api.validate_import(
        attempt.key, attempt.revision, "CSV", mapping, True, {}, "SYN operator"
    )
    with pytest.raises(OperationCancelled):
        api.commit_import(attempt.key, attempt.revision, "SYN operator", lambda: True)
    assert not api.records("observation")
    attempt = api.get(attempt.key, "import")
    assert attempt.payload["state"] == "cancelled"
    assert attempt.execution == "cancelled"


def test_reports_restart_backup_restore_and_formula_injection(project, tmp_path):
    s, api, gateway, d, run = seeded(project)
    activity = next(
        a
        for a in s.activities()
        if a.module == "monitoring"
        and a.result_revision == str(run.revision)
        and run.record_id in a.entity_ids
    )
    reports = [
        s.generate_activity_report(activity.activity_id, format=f)
        for f in ("pdf", "csv", "xlsx", "png", "svg")
    ]
    from pypdf import PdfReader

    assert "Monitoring" in "".join(
        p.extract_text() for p in PdfReader(reports[0].artifact_path).pages
    )
    assert "0.006" in reports[1].artifact_path.read_text(
        encoding="utf-8-sig"
    ) or "0.005999" in reports[1].artifact_path.read_text(encoding="utf-8-sig")
    book = load_workbook(reports[2].artifact_path)
    assert all(c.data_type != "f" for sheet in book for row in sheet for c in row)
    book.close()
    old_snapshot = reports[0].manifest.activity.snapshot.sha256
    assert s.export_report(reports[0], None) is None
    destination = tmp_path / "export.pdf"
    s.export_report(reports[0], destination)
    s.export_report(reports[0], destination)
    assert destination.read_bytes() == reports[0].artifact_path.read_bytes()
    archive = tmp_path / "SYN11E.ngfpack"
    s.backup(archive)
    root = s.root
    s.close()
    reopened = gateway.open(root, "SYN reopen")
    assert reopened.monitoring().get(run.key, "run").payload == run.payload
    reopened.close()
    restored_path = gateway.restore(archive, tmp_path / "restored.ngfproj", "SYN restore")
    restored = gateway.open(restored_path, "SYN restore")
    assert restored.monitoring().get(run.key, "run").payload == run.payload
    assert restored.list_reports()[0].manifest.activity.snapshot.sha256 == old_snapshot
    restored.close()


def test_threshold_revisions_and_review_gate(project):
    s, api, _, d, run = seeded(project)
    t = d["threshold"]
    with pytest.raises(ProjectError, match="version"):
        api.save(
            "threshold",
            dict(t.payload, value=0.02, revision_reason="SYN change"),
            "SYN operator",
            t.key,
            t.revision,
        )
    t = api.save(
        "threshold",
        dict(t.payload, value=0.02, version="SYN alert2", revision_reason="SYN limit change"),
        "SYN operator",
        t.key,
        t.revision,
    )
    assert t.review == "draft" and s.read_record(run.key).freshness == "stale"
    assert s.read_record(d["configuration"].key).freshness == "stale"
    assert any(
        e.payload["assessment"].get("threshold", {}).get("version") == "SYN alert1"
        for e in api.records("event")
    )
    with pytest.raises(ProjectError):
        api.review(t.key, t.revision, "approved", "SYN responsible person", "SYN no evidence")


def test_templates_and_xlsx_formula_rejection(project, tmp_path):
    _, api, _ = project
    for suffix in ("csv", "xlsx"):
        path = tmp_path / ("blank." + suffix)
        api.files.template(path)
        assert path.is_file()
    book = load_workbook(tmp_path / "blank.xlsx")
    assert "SYNTHETIC examples" in book.sheetnames
    book["Data"].append(["=1+1", "SYN", "2026-10-01T00:00:00Z"])
    book.save(tmp_path / "formula.xlsx")
    book.close()
    attempt = api.start_import(tmp_path / "formula.xlsx", "SYN operator")
    assert "formula/error" in str(attempt.payload["tables"]["Data"]["rows"][0]["errors"])


def test_exact_delta_threshold_boundary_baseline_revision_and_missing_rate(project):
    s, api, _ = project
    d = demo.seed(api, "SYN operator")
    t = d["threshold"]
    t = api.save(
        "threshold",
        dict(t.payload, value=0.006, version="SYN exact6mm", revision_reason="SYN boundary"),
        "SYN operator",
        t.key,
        t.revision,
    )
    r = api.evaluate(d["as_of"], [b.key for b in d["baselines"]], [t.key], [], "SYN operator")
    hit = next(
        a for a in r.payload["result"]["assessments"] if a["timestamp"] == "2026-10-03T00:00:00Z"
    )
    assert hit["exceeds"]
    o = d["observations"][1]
    api.save(
        "observation",
        dict(
            o.payload, reading=None, quality="missing", revision_reason="SYN original unavailable"
        ),
        "SYN operator",
        o.key,
        o.revision,
    )
    r = api.evaluate(d["as_of"], [b.key for b in d["baselines"]], [], [], "SYN operator")
    a = [row for row in r.payload["result"]["rows"] if row["point_id"] == "SYN-A"]
    assert a[1]["value"] is None and a[1]["change"] is None
    assert a[2]["rate"] is None
    assert any(e.payload["category"] == "data_quality" for e in api.records("event"))
    b = d["baselines"][0]
    api.save(
        "baseline",
        dict(
            b.payload,
            observation_key=d["observations"][2].key,
            version="SYN baseline2",
            revision_reason="SYN baseline re-selection",
        ),
        "SYN operator",
        b.key,
        b.revision,
    )
    assert s.read_record(t.key).freshness == "stale"
    assert s.read_record(r.key).freshness == "stale"


def test_processing_rolls_back_events_and_cancelled_attempt_report(project, tmp_path):
    s, api, _ = project
    d = demo.seed(api, "SYN operator")
    s.fault = lambda phase: (
        (_ for _ in ()).throw(OSError("SYN rollback")) if phase == "monitor_before_commit" else None
    )
    with pytest.raises(OSError):
        api.evaluate_configuration(d["configuration"].key, d["as_of"], "SYN operator")
    assert not api.records("run") and not api.records("event")
    s.fault = lambda _: None
    attempt = api.start_import(tmp_path / "unread-cancelled.csv", "SYN operator", lambda: True)
    assert attempt.payload["state"] == "cancelled"
    assert attempt.payload["source_sha256"] is None
    activity = next(a for a in s.activities() if attempt.record_id in a.entity_ids)
    assert s.generate_activity_report(activity.activity_id).artifact_path.is_file()


def test_live_processing_requires_validation_framework_and_no_automatic_approval(project):
    s, api, _ = project
    d = demo.seed(api, "SYN operator")
    p = s.read_record("project")
    s.save_record("project", p.kind, dict(p.payload, synthetic=False), p.revision, "SYN operator")
    with pytest.raises(ProjectError, match="preliminary-use"):
        api.evaluate(d["as_of"], [b.key for b in d["baselines"]], [], [], "SYN operator")
    inventory = next(
        m
        for m in s.validation_reviews().inventory()
        if m["method_id"] == "monitoring-differences/1"
    )
    assert not inventory["status"]["reviewed_use"]


def test_report_cancel_and_denied_destination_preserve_registered_snapshot(project, tmp_path):
    s, _, _, _, run = seeded(project)
    from geopy_lepro.application.reports.contracts import ReportCancelled

    activity = next(a for a in s.activities() if run.record_id in a.entity_ids)
    before = len(s.list_reports())
    with pytest.raises(ReportCancelled):
        s.generate_activity_report(activity.activity_id, cancelled=lambda: True)
    assert len(s.list_reports()) == before
    report = s.generate_activity_report(activity.activity_id)
    original = report.artifact_path.read_bytes()
    with pytest.raises((OSError, ProjectError)):
        s.export_report(report, tmp_path / "absent" / "denied.pdf")
    assert report.artifact_path.read_bytes() == original


def test_automatic_evaluation_is_explicit_and_threshold_review_cannot_skip(project):
    _, api, _ = project
    d = demo.seed(api, "SYN operator")
    assert api.automatic_due(d["as_of"]) is None
    c = d["configuration"]
    c = api.save(
        "configuration",
        dict(
            c.payload,
            automatic=True,
            version="SYN automatic2",
            revision_reason="SYN explicit on-app evaluation",
        ),
        "SYN operator",
        c.key,
        c.revision,
    )
    assert api.automatic_due(d["as_of"]) == c.key
    t = d["threshold"]
    t = api.review(t.key, t.revision, "submitted", "SYN submitter", "SYN TEST ONLY")
    with pytest.raises(ProjectError, match="Different"):
        api.review(t.key, t.revision, "checked", "SYN submitter", "SYN TEST ONLY")
    t = api.review(t.key, t.revision, "checked", "SYN checker", "SYN TEST ONLY; not real review")
    with pytest.raises(ProjectError, match="evidence"):
        api.review(
            t.key, t.revision, "approved", "SYN responsible person", "SYN TEST ONLY; no attachment"
        )


def test_valid_xlsx_import_preserves_zero_missing_units_and_source_evidence(project, tmp_path):
    s, api, _ = project
    p = api.save("point", demo.point(s.project_id, "XLSX"), "SYN operator")
    path = tmp_path / "SYN-observations.xlsx"
    api.files.template(path)
    book = load_workbook(path)
    for time, value, quality in (
        ("2026-10-01T00:00:00Z", 0, "good"),
        ("2026-10-02T00:00:00Z", None, "missing"),
    ):
        book["Data"].append(
            [
                p.payload["point_id"],
                p.payload["series_id"],
                time,
                value,
                "cm",
                "SYN observer",
                "SYNTHETIC XLSX verification",
                quality,
                "SYN ONLY",
                p.payload["datum"],
                "",
            ]
        )
    book.save(path)
    book.close()
    r = api.start_import(path, "SYN operator")
    fields = r.payload["tables"]["Data"]["headers"]
    r = api.validate_import(
        r.key, r.revision, "Data", {f: f for f in fields}, True, {}, "SYN operator"
    )
    assert not r.payload["findings"]
    committed = api.commit_import(r.key, r.revision, "SYN operator")
    assert committed.payload["template_version"] == "monitoring-observations-1"
    observations = api.records("observation")
    assert sorted(o.payload["quality"] for o in observations) == ["good", "missing"]
    assert next(o.payload["value"] for o in observations if o.payload["quality"] == "good") == 0
    assert (
        next(o.payload["value"] for o in observations if o.payload["quality"] == "missing") is None
    )
    assert all(o.payload["lineage"]["sheet"] == "Data" for o in observations)
    assert all(
        committed.payload["attachment_ids"][0] in o.payload["attachment_ids"] for o in observations
    )
