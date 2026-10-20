"""PIT imports, immutable evidence, spawned processing, reviews and activity reports."""

import copy
import csv
from uuid import uuid4

import pytest
from pypdf import PdfReader

from geopy_lepro.application.construction.demo import installation
from geopy_lepro.application.pit import demo
from geopy_lepro.application.projects.contracts import ProjectError
from geopy_lepro.infrastructure.persistence.projects import LocalProjectGateway
from geopy_lepro.infrastructure.reporting import create_report_service


@pytest.fixture
def project(tmp_path):
    gateway = LocalProjectGateway(tmp_path / "settings", create_report_service())
    s = gateway.create(
        tmp_path / "SYN.ngfproj",
        dict(name="SYNTHETIC PIT", code="SYN11B", synthetic=True),
        "Tester",
    )
    design = s.design_save(
        "design:input:" + str(uuid4()),
        dict(
            pile=dict(
                id="SYN-PIT-P1",
                diameter=0.6,
                length=10.0,
                head_level=10.0,
                toe_level=0.0,
                unit="m",
                datum="SYN datum",
            ),
            dependencies={},
            findings=["Synthetic only"],
        ),
        0,
        "Tester",
    )
    installed = s.construction().save("installation", installation(design), "Tester")
    cal = tmp_path / "SYN-calibration.txt"
    cal.write_text("SYNTHETIC calibration placeholder; not an instrument certificate")
    attachment = s.add_attachment(cal, "Tester")
    api = s.pit()
    setup = api.save("setup", demo.setup(installed, attachment["attachment_id"]), "Tester")
    source = tmp_path / "SYN-signals.csv"
    with source.open("w", newline="") as stream:
        w = csv.DictWriter(stream, fieldnames=["impact_id", "sample_index", "time", "value"])
        w.writeheader()
        w.writerows(demo.rows())
    yield s, api, setup, source, gateway
    s.close()


def imported(project):
    s, api, setup, path, *_ = project
    attempt = api.begin_import(setup.key, path, "Tester")
    assert attempt.payload["state"] == "loaded", attempt.payload
    checked = api.validate_import(
        attempt.key,
        "CSV",
        {f: f for f in ("impact_id", "sample_index", "time", "value")},
        "dot",
        "Tester",
    )
    assert checked.payload["ready"], checked.payload["findings"]
    raw = api.commit(checked.key, "Tester")
    profile = api.save("profile", demo.profile(setup.key), "Tester")
    return raw, profile, checked


def test_spawn_reports_reopen_restore_review_and_stale(project, tmp_path):
    s, api, setup, source, gateway = project
    raw, profile, checked = imported(project)
    activity = api.process(raw.key, profile.key, demo.interpretation(), "Tester")
    result = activity.snapshot.payload["details"]["result"]
    assert activity.execution_status.value == "succeeded", result
    assert result["worker"]["qt_loaded"] is False
    assert result["reflections"][0]["candidate_depth_m"] == pytest.approx(10, abs=1e-10)
    assert result["repeatability"][0]["correlation"] == pytest.approx(1, abs=1e-10)
    assert raw.payload["source_sha256"] and raw.payload["impacts"][0]["lineage"][0]["row"] == 2
    for fmt in ("pdf", "csv", "xlsx", "png", "svg", "zip"):
        report = s.generate_activity_report(activity.activity_id, format=fmt)
        assert report.manifest.activity.snapshot.sha256 == activity.snapshot.sha256
        dest = s.export_report(report, tmp_path / ("PIT." + fmt))
        assert dest.stat().st_size > 100
        if fmt == "pdf":
            assert "withdrawn" in "".join(p.extract_text() for p in PdfReader(dest).pages)
    validation = next(a for a in s.activities() if checked.record_id in a.entity_ids)
    assert s.generate_activity_report(validation.activity_id).artifact_path.exists()
    run = next(r for r in s.list_records() if r.kind == "pit:job")
    interpretation = api.save(
        "interpretation",
        dict(
            run_key=run.key,
            notes="SYN candidate only",
            recommendations="Specialist field investigation",
            length_assessment="inconclusive",
            limitations="Synthetic signals; no toe evidence",
            evidence_keys=[setup.payload["installation_key"]],
        ),
        "Tester",
    )
    for target, who in (
        ("submitted", "SYN Author"),
        ("checked", "SYN Specialist"),
        ("approved", "SYN Reviewer"),
    ):
        interpretation = s.pit_review(
            interpretation.key,
            interpretation.revision,
            target,
            who,
            "Simulated local review only",
            "SYN specialist role",
        )
    assert interpretation.review == "approved"
    review = next(a for a in s.activities() if interpretation.record_id in a.entity_ids)
    assert s.generate_activity_report(review.activity_id, format="pdf").artifact_path.exists()
    backup = s.backup(tmp_path / "PIT.ngfpack")
    restored = gateway.open(
        gateway.restore(backup, tmp_path / "Restored.ngfproj", "Tester"), "Tester"
    )
    assert restored.read_record(raw.key).payload == raw.payload
    restored.close()
    old = s.read_record(profile.key)
    api.save("profile", dict(old.payload, name="Changed settings"), "Tester", old.key, old.revision)
    assert s.read_record(run.key).freshness == "stale"
    assert s.read_record(interpretation.key).freshness == "stale"
    assert (
        s.generate_activity_report(
            activity.activity_id, format="csv"
        ).manifest.activity.snapshot.sha256
        == activity.snapshot.sha256
    )


def test_invalid_raw_duplicate_cancel_and_rollback(project, tmp_path):
    s, api, setup, source, *_ = project
    raw, profile, _ = imported(project)
    attempt = api.begin_import(setup.key, source, "Tester")
    valid = api.validate_import(
        attempt.key,
        "CSV",
        {f: f for f in ("impact_id", "sample_index", "time", "value")},
        "dot",
        "Tester",
    )
    with pytest.raises(ProjectError):
        api.commit(valid.key, "Tester")
    cancelled = api.process(
        raw.key, profile.key, demo.interpretation(), "Tester", cancelled=lambda: True
    )
    assert cancelled.execution_status.value == "cancelled"
    bad = tmp_path / "bad.csv"
    bad.write_text("impact_id,sample_index,time,value\nSYN-I1,0,0,\n")
    attempt = api.begin_import(setup.key, bad, "Tester")
    checked = api.validate_import(
        attempt.key,
        "CSV",
        {f: f for f in ("impact_id", "sample_index", "time", "value")},
        "dot",
        "Tester",
    )
    assert not checked.payload["ready"] and checked.payload["source_rows"][0]["issues"]
    assert len(api.records("raw")) == 1
    before = len(api.records("profile"))

    def fault(point):
        if point == "pit_before_save_commit":
            raise OSError("Injected transaction failure")

    s.fault = fault
    with pytest.raises(OSError):
        api.save("profile", demo.profile(setup.key), "Tester")
    assert len(api.records("profile")) == before
    s.fault = lambda point: None


def test_templates_macro_free_and_formula_source_rejected(project, tmp_path):
    from openpyxl import load_workbook

    s, api, setup, _, _ = project
    for fmt in ("csv", "xlsx"):
        path = api.files.template(tmp_path / ("PIT-template." + fmt))
        assert path.exists()
        if fmt == "csv":
            with pytest.raises(ProjectError):
                api.files.read(path, path.name, lambda: False, lambda a, b: None)
            with path.open("a", newline="", encoding="utf-8") as stream:
                csv.DictWriter(
                    stream, fieldnames=["impact_id", "sample_index", "time", "value"]
                ).writerows(demo.rows())
        tables = api.files.read(path, path.name, lambda: False, lambda a, b: None)
        assert any(t.get("template_version") == "pit-signal-1" for t in tables.values())
    book = load_workbook(tmp_path / "PIT-template.xlsx", data_only=False)
    assert book["Data"].max_row == 1
    assert all(c.data_type != "f" for sheet in book for row in sheet for c in row)
    book.close()


def test_report_cancellation_overwrite_denied_and_interrupted(project, tmp_path, monkeypatch):
    from geopy_lepro.application.reports.contracts import ReportCancelled
    from geopy_lepro.infrastructure.reporting import artifact_registry as registry

    s, api, *_ = project
    raw, profile, _ = imported(project)
    activity = api.process(raw.key, profile.key, demo.interpretation(), "Tester")
    for fmt in ("pdf", "csv", "xlsx", "png", "svg"):
        report = s.generate_activity_report(activity.activity_id, format=fmt)
        count = len(s.list_reports())
        with pytest.raises(ReportCancelled):
            s.generate_activity_report(activity.activity_id, format=fmt, cancelled=lambda: True)
        assert len(s.list_reports()) == count
        target = tmp_path / ("previous." + fmt)
        target.write_bytes(b"previous")
        assert s.export_report(report, None) is None
        for error in (PermissionError("Denied"), OSError("Interrupted replace")):
            with monkeypatch.context() as patch:

                def fail(*args, error=error):
                    raise error

                patch.setattr(registry.os, "replace", fail)
                with pytest.raises(type(error)):
                    s.export_report(report, target)
            assert target.read_bytes() == b"previous"
        s.export_report(report, target)
        assert target.read_bytes() == report.artifact_path.read_bytes()


def test_inflight_profile_changes_and_interrupted_recovery(project):
    from geopy_lepro.application.pit.service import PitService
    from geopy_lepro.engineering.piletest_py.integrity.pulse_echo import run

    s, api, setup, _, gateway = project
    raw, profile, _ = imported(project)

    class Changed:
        def execute(self, candidates, cancelled, progress):
            result = run(candidates[0][1])
            api.save(
                "profile",
                dict(profile.payload, name="Changed during processing"),
                "Tester",
                profile.key,
                profile.revision,
            )
            return dict(cases=[dict(result=result)], worker={})

    activity = PitService(s, api.files, Changed()).process(
        raw.key, profile.key, demo.interpretation(), "Tester"
    )
    assert (
        activity.execution_status.value == "failed" and activity.freshness_status.value == "stale"
    )
    assert not activity.snapshot.payload["details"]["result"]["impacts"]
    job = s.pit_begin(
        dict(operation="pit_processing", dependencies={setup.key: setup.revision}, input={}),
        "Tester",
    )
    root = s.root
    s.close()
    reopened = gateway.open(root, "Tester")
    try:
        assert reopened.read_record(job.key).execution == "failed"
    finally:
        reopened.close()


def test_conflicting_source_units_and_formula_cells_are_not_silently_used(project, tmp_path):
    s, api, setup, _, _ = project
    source = tmp_path / "mixed.csv"
    with source.open("w", newline="") as stream:
        w = csv.DictWriter(
            stream, fieldnames=["impact_id", "sample_index", "time", "value", "signal_unit"]
        )
        w.writeheader()
        w.writerows(
            dict(row, signal_unit="m/s" if row["sample_index"] == 5 else "mm/s")
            for row in demo.rows()
        )
    attempt = api.begin_import(setup.key, source, "Tester")
    checked = api.validate_import(
        attempt.key,
        "CSV",
        {f: f for f in ("impact_id", "sample_index", "time", "value")},
        "dot",
        "Tester",
    )
    assert not checked.payload["ready"] and any(
        "conflicts" in f for f in checked.payload["findings"]
    )
    from openpyxl import load_workbook

    template = api.files.template(tmp_path / "formula.xlsx")
    # Mutate an untrusted-source fixture, not the application's blank template.
    book = load_workbook(template)
    sheet = book["Data"]
    for row in demo.rows():
        sheet.append([row[f] for f in ("impact_id", "sample_index", "time", "value")])
    sheet["D2"] = "=1+1"
    book.save(template)
    book.close()
    attempt = api.begin_import(setup.key, template, "Tester")
    checked = api.validate_import(
        attempt.key,
        "Data",
        {f: f for f in ("impact_id", "sample_index", "time", "value")},
        "dot",
        "Tester",
    )
    assert not checked.payload["ready"] and checked.payload["source_rows"][0]["issues"]


def test_explicit_raw_correction_revision_preserves_evidence_and_stales_runs(project):
    s, api, setup, source, *_ = project
    raw, profile, _ = imported(project)
    activity = api.process(raw.key, profile.key, demo.interpretation(), "Tester")
    original_hash = raw.payload["source_sha256"]
    revised = copy.deepcopy(setup.payload)
    revised["impacts"][0]["scale"] = 2.0
    setup2 = api.save("setup", revised, "Tester", setup.key, setup.revision)
    assert s.read_record(raw.key).freshness == "stale"
    attempt = api.begin_import(setup2.key, source, "Tester")
    preview = api.validate_import(
        attempt.key,
        "CSV",
        {f: f for f in ("impact_id", "sample_index", "time", "value")},
        "dot",
        "Tester",
    )
    assert preview.payload["ready"] and not preview.payload["revision_target"]["exact_duplicate"]
    with pytest.raises(ProjectError, match="confirm_revision"):
        api.commit(preview.key, "Tester")
    correction = api.commit(preview.key, "Tester", confirm_revision=True)
    assert correction.key == raw.key and correction.revision == raw.revision + 1
    assert correction.payload["impacts"][0]["scale"] == 2.0
    assert s.record_revision(raw.key, raw.revision).payload["impacts"][0]["scale"] == 1.0
    assert correction.payload["source_sha256"] == original_hash
    assert (
        s.read_record(next(r.key for r in s.list_records() if r.kind == "pit:job")).freshness
        == "stale"
    )
    assert (
        next(
            a for a in s.activities() if a.activity_id == activity.activity_id
        ).freshness_status.value
        == "stale"
    )


def test_uncommitted_revalidation_does_not_change_committed_raw_basis(project):
    s, api, setup, _, _ = project
    raw, profile, validated = imported(project)
    activity = api.process(raw.key, profile.key, demo.interpretation(), "Tester")
    assert raw.payload["source_import_revision"] == validated.revision
    assert validated.key not in raw.payload["dependencies"]
    repeat = api.validate_import(
        validated.key,
        "CSV",
        {f: f for f in ("impact_id", "sample_index", "time", "value")},
        "dot",
        "Tester",
    )
    assert not repeat.payload["ready"]
    assert s.read_record(raw.key).freshness == "current"
    assert (
        next(
            a for a in s.activities() if a.activity_id == activity.activity_id
        ).freshness_status.value
        == "current"
    )


def test_raw_report_unit_is_sensor_unit_before_scaling(project):
    from geopy_lepro.application.reports.pit_content import pit_tables

    s, api, setup, _, _ = project
    value = copy.deepcopy(setup.payload)
    value["impacts"][0].update(raw_unit="counts", scale=2.0)
    api.save("setup", value, "Tester", setup.key, setup.revision)
    raw, profile, _ = imported(project)
    activity = api.process(raw.key, profile.key, demo.interpretation(), "Tester")
    table = pit_tables(activity)["Raw impact 1"]
    assert table[0][4] == "Raw unit" and table[1][4] == "counts"
    assert table[1][2] == raw.payload["impacts"][0]["value"][0]
