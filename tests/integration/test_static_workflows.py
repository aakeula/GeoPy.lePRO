"""Atomic test capture/imports, spawned jobs, reports and historical provenance."""

import csv
from uuid import uuid4

import pytest
from openpyxl import Workbook, load_workbook

from geopy_lepro.application.construction.demo import installation
from geopy_lepro.application.projects.contracts import ProjectError
from geopy_lepro.application.static_tests import demo
from geopy_lepro.application.static_tests.service import BASE_FIELDS
from geopy_lepro.infrastructure.persistence.projects import LocalProjectGateway
from geopy_lepro.infrastructure.reporting import create_report_service


@pytest.fixture
def project(tmp_path):
    gateway = LocalProjectGateway(tmp_path / "settings", create_report_service())
    session = gateway.create(
        tmp_path / "SYN.ngfproj",
        dict(name="SYNTHETIC static tests", code="SYN8", synthetic=True),
        "Tester",
    )
    design = session.design_save(
        "design:input:" + str(uuid4()),
        dict(
            pile=dict(
                id="SYN-P1",
                diameter=0.6,
                length=10,
                head_level=10,
                toe_level=0,
                unit="m",
                datum="SYN datum",
            ),
            dependencies={},
            findings=["SYN fixture; no approved ground model"],
        ),
        0,
        "Tester",
    )
    installed = session.construction().save("installation", installation(design), "Tester")
    path = tmp_path / "SYN-calibration.txt"
    path.write_text("SYNTHETIC calibration evidence only; not an authenticated certificate")
    attachment = session.add_attachment(path, "Tester")
    api = session.static_tests()
    setup = api.save("setup", demo.setup(installed, design, attachment["attachment_id"]), "Tester")
    assert not setup.payload["findings"], setup.payload["findings"]
    yield session, api, setup, design, installed, gateway
    session.close()


def configure(project):
    session, api, setup, *_ = project
    attempt = api.manual(setup.key, demo.readings(), "Tester")
    assert attempt.payload["ready"], attempt.payload["findings"]
    api.commit(attempt.key, "Tester")
    settings = api.save("settings", demo.settings(setup.key), "Tester")
    requirements = api.save("requirements", demo.requirements(setup.key), "Tester")
    return settings, requirements


def test_spawned_processing_all_reports_reopen_and_backup(project, tmp_path):
    s, api, setup, _, _, gateway = project
    configure(project)
    progress = []
    activity = api.run(setup.key, "Tester", progress=lambda a, b: progress.append((a, b)))
    result = activity.snapshot.payload["details"]["result"]
    assert result["execution_completeness"] == "complete_observations", result
    assert result["worker"]["qt_loaded"] is False and progress
    assert result["interpretations"][0]["load_kN"] == pytest.approx(90, rel=0, abs=1e-7)
    sha = activity.snapshot.sha256
    for fmt in ("pdf", "csv", "xlsx", "png", "svg"):
        report = s.generate_activity_report(activity.activity_id, format=fmt)
        path = s.export_report(report, tmp_path / ("static-result." + fmt))
        assert path.exists()
        assert report.manifest.activity.snapshot.sha256 == sha
    backup = s.backup(tmp_path / "static.ngfpack")
    restored = gateway.restore(backup, tmp_path / "Restored.ngfproj", "Tester")
    copy = gateway.open(restored, "Tester")
    try:
        assert (
            len(copy.static_tests().records("readings")[0].payload["rows"]) == 12
            and len(copy.list_reports()) == 5
        )
    finally:
        copy.close()
    root = s.root
    s.close()
    reopened = gateway.open(root, "Tester")
    try:
        assert (
            reopened.static_tests()
            .records("run")[0]
            .payload["result"]["observed"]["residual_movement_mm"]
            == 2
        )
    finally:
        reopened.close()


def csv_source(path, rows):
    fields = list(BASE_FIELDS) + ["gauge:G1", "gauge:G2"]
    with path.open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            mapped = {k: row.get(k, "") for k in BASE_FIELDS}
            mapped.update({"gauge:" + g: v for g, v in row["gauges"].items()})
            writer.writerow(mapped)
    return dict(
        mapping={f: f for f in fields},
        decimal="dot",
        units_confirmed=True,
        references_confirmed=True,
    )


def test_csv_import_preview_exclusions_duplicates_and_evidence(project, tmp_path):
    s, api, setup, *_ = project
    path = tmp_path / "SYN-readings.csv"
    rows = demo.readings()
    rows.append(dict(rows[-1], id="R11", timestamp="broken"))
    config = csv_source(path, rows)
    attempt = api.start_import(setup.key, path, "Tester")
    preview = api.validate_import(attempt.key, "CSV", config, "Tester")
    assert not preview.payload["ready"]
    s.generate_activity_report(
        next(a.activity_id for a in s.activities() if preview.record_id in a.entity_ids)
    )
    config["decisions"] = {
        "14": dict(action="exclude", reason="SYN malformed duplicate retained as evidence")
    }
    preview = api.validate_import(attempt.key, "CSV", config, "Tester")
    assert preview.payload["ready"], preview.payload["findings"]
    record = api.commit(preview.key, "Tester")
    assert len(record.payload["rows"]) == 12 and record.payload["attachment_ids"]
    assert record.payload["rows"][0]["lineage"]["row"] == 2
    with pytest.raises(ProjectError):
        api.commit(preview.key, "Tester")
    attempt2 = api.start_import(setup.key, path, "Tester")
    again = api.validate_import(attempt2.key, "CSV", config, "Tester")
    assert not again.payload["ready"]
    assert len(s.static_tests().related(setup.key, "readings").payload["rows"]) == 12


def test_xlsx_formula_rejection_and_blank_versioned_templates(project, tmp_path):
    s, api, setup, *_ = project
    for ext in ("csv", "xlsx"):
        path = api.files.template(tmp_path / ("template." + ext), ["G1", "G2"])
        assert path.exists()
    book = load_workbook(tmp_path / "template.xlsx")
    assert book["Data"].max_row == 1 and "SYNTHETIC examples" in book.sheetnames
    book.close()
    bad = Workbook()
    sheet = bad.active
    sheet.append(["id"])
    sheet.append(["=1+1"])
    bad.save(tmp_path / "formula.xlsx")
    bad.close()
    attempt = api.start_import(setup.key, tmp_path / "formula.xlsx", "Tester")
    config = dict(
        mapping={"id": "id"}, decimal="dot", units_confirmed=True, references_confirmed=True
    )
    preview = api.validate_import(attempt.key, "Sheet", config, "Tester")
    assert not preview.payload["ready"] and "formula" in str(preview.payload["findings"])


def test_source_revisions_cancellation_rollback_and_recovery(project):
    s, api, setup, *_ = project
    settings, _ = configure(project)
    activity = api.run(setup.key, "Tester")
    original = activity.snapshot.sha256
    data = settings.payload
    data["zero_adjustments"]["G1"]["value"] = 0.1
    data["revision_reason"] = "SYN zero correction"
    api.save("settings", data, "Tester", settings.key, settings.revision)
    old = next(a for a in s.activities() if a.activity_id == activity.activity_id)
    assert old.freshness_status.value == "stale" and old.snapshot.sha256 == original
    cancelled = api.run(setup.key, "Tester", cancelled=lambda: True)
    assert (
        cancelled.execution_status.value == "cancelled"
        and not cancelled.snapshot.payload["details"]["result"]["processed"]
    )

    def fault(phase):
        if phase == "static_before_commit":
            raise OSError("SYN interrupted completion")

    s.fault = fault
    with pytest.raises(OSError):
        api.run(setup.key, "Tester")
    s.fault = lambda phase: None
    assert any(r.payload["state"] == "running" for r in api.records("run"))
    gateway = project[-1]
    root = s.root
    s.close()
    reopened = gateway.open(root, "Tester")
    try:
        assert not any(
            r.payload["state"] in {"queued", "running"}
            for r in reopened.static_tests().records("run")
        )
    finally:
        reopened.close()


def test_manual_invalid_data_is_reportable_and_no_partial_commit(project):
    s, api, setup, *_ = project
    rows = demo.readings()
    rows[2]["gauges"]["G1"] = "not tested"
    attempt = api.manual(setup.key, rows, "Tester")
    assert not attempt.payload["ready"]
    with pytest.raises(ProjectError):
        api.commit(attempt.key, "Tester")
    assert not api.related(setup.key, "readings")
    activity = next(a for a in s.activities() if attempt.record_id in a.entity_ids)
    for fmt in ("pdf", "csv", "xlsx"):
        s.generate_activity_report(activity.activity_id, format=fmt)


def test_original_instrument_units_survive_setup_revision(project):
    from geopy_lepro.domain.static_tests import normalize_row

    s, api, setup, *_ = project
    configure(project)
    original = api.related(setup.key, "readings")
    row = original.payload["rows"][1]
    assert normalize_row(row, setup.payload)["raw_gauges_mm"]["G1"] == 10.2
    data = setup.payload
    data["instruments"][1]["unit"] = "m"
    data["revision_reason"] = "SYN new instrument convention for future rows"
    revised = api.save("setup", data, "Tester", setup.key, setup.revision)
    assert api.related(setup.key, "readings").freshness == "stale"
    relinked = api.revalidate_originals(setup.key, "Tester", "SYN verify original units unchanged")
    assert relinked.payload["rows"] == original.payload["rows"]
    assert normalize_row(row, revised.payload)["raw_gauges_mm"]["G1"] == 10.2
    captured = s._call(lambda: s._dependency_snapshots({setup.key: setup.revision}))
    assert captured[setup.key]["payload"]["instruments"][1]["unit"] == "mm"
    assert captured[setup.key]["revision"] == 1
    assert captured[setup.key]["current_revision"] == revised.revision


def test_reviewed_finding_initiates_draft_and_preserves_history(project):
    s, api, setup, design, *_ = project
    configure(project)
    activity = api.run(setup.key, "Tester")
    run = next(r for r in api.records("run") if r.record_id in activity.entity_ids)
    with pytest.raises(ProjectError):
        api.initiate_design_revision(run.key, "Tester", "Unreviewed")
    for state, who in (("submitted", "Author"), ("checked", "Checker"), ("approved", "Approver")):
        run = api.review(
            run.key, run.revision, state, who, "SYN local review; no foundation acceptance"
        )
    revised = api.initiate_design_revision(run.key, "Tester", "SYN investigate reviewed finding")
    assert revised.revision == design.revision + 1 and revised.review == "draft"
    assert s.record_revision(design.key, design.revision).payload == design.payload
    assert s.read_record(run.key).freshness == "stale"


def test_import_commit_rollback_and_report_export_failures(project, tmp_path, monkeypatch):
    s, api, setup, *_ = project
    attempt = api.manual(setup.key, demo.readings(), "Tester")

    def interrupt(phase):
        if phase == "static_before_commit":
            raise OSError("SYN interrupted transaction")

    s.fault = interrupt
    with pytest.raises(OSError):
        api.commit(attempt.key, "Tester")
    s.fault = lambda phase: None
    assert not api.related(setup.key, "readings")
    assert s.read_record(attempt.key).payload["state"] != "committed"
    api.commit(attempt.key, "Tester")
    activity = next(a for a in s.activities() if attempt.record_id in a.entity_ids)
    report = s.generate_activity_report(activity.activity_id)
    original = report.artifact_path.read_bytes()
    assert s.export_report(report, None) is None
    target = tmp_path / "issued.pdf"
    target.write_bytes(b"old issued artifact")

    def denied(*args):
        raise PermissionError("SYN denied destination")

    with monkeypatch.context() as patch:
        patch.setattr("geopy_lepro.infrastructure.reporting.artifact_registry.os.replace", denied)
        with pytest.raises(PermissionError):
            s.export_report(report, target)
    assert target.read_bytes() == b"old issued artifact"
    assert report.artifact_path.read_bytes() == original
    s.export_report(report, target)
    assert target.read_bytes() == original


def test_spawned_progress_cancellation_and_changed_source_discard_result(project):
    s, api, setup, *_ = project
    settings, _ = configure(project)
    stopped = []
    cancelled = api.run(
        setup.key,
        "Tester",
        cancelled=lambda: bool(stopped),
        progress=lambda *_: stopped.append(True),
    )
    assert stopped and cancelled.execution_status.value == "cancelled"
    assert not cancelled.snapshot.payload["details"]["result"]["processed"]
    changed = []

    def revise(*_):
        if changed:
            return
        data = settings.payload
        data["revision_reason"] = "SYN source edited while worker executes"
        data["zero_adjustments"]["G1"]["value"] = 0.1
        api.save("settings", data, "Tester", settings.key, settings.revision)
        changed.append(True)

    failed = api.run(setup.key, "Tester", progress=revise)
    assert changed and failed.execution_status.value == "failed"
    assert failed.freshness_status.value == "stale"
    assert not failed.snapshot.payload["details"]["result"].get("processed")
