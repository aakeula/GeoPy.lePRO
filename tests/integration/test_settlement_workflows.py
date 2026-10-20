"""Real immutable activities, spawned solver, reports, recovery and dependency checks."""

import copy
from uuid import uuid4

import pytest
from pypdf import PdfReader

from geopy_lepro.application.investigation.demo import (
    synthetic_model as ground_model,
)
from geopy_lepro.application.investigation.demo import (
    synthetic_water,
)
from geopy_lepro.application.projects.contracts import ProjectError
from geopy_lepro.application.settlement.demo import synthetic_model
from geopy_lepro.infrastructure.persistence.projects import LocalProjectGateway
from geopy_lepro.infrastructure.reporting import create_report_service


def approve(api, record):
    for state, who in (("submitted", "Author"), ("checked", "Checker"), ("approved", "Approver")):
        record = api.review(
            record.key, record.revision, state, who, "SYNTHETIC local workflow only"
        )
    return record


@pytest.fixture
def project(tmp_path):
    gateway = LocalProjectGateway(tmp_path / "settings", create_report_service())
    s = gateway.create(
        tmp_path / "SYN.ngfproj",
        dict(name="SYNTHETIC axial", code="SYN11A", synthetic=True),
        "Tester",
    )
    evidence = s.seed_investigation_demo("Tester")
    api = s.investigation()
    model = approve(
        api, api.save_model(None, ground_model(evidence["model_evidence"]), 0, "Author")
    )
    water = approve(
        api,
        api.save_water(None, synthetic_water(model.key, evidence["water_evidence"]), 0, "Author"),
    )
    value = synthetic_model()
    value.update(model_key=model.key, water_key=water.key)
    record = s.settlements().save("settlement:input:" + str(uuid4()), value, 0, "Tester")
    yield s, record, model, water, gateway
    s.close()


def test_spawn_reports_reopen_restore_stale(project, tmp_path):
    s, record, model, water, gateway = project
    progress = []
    activity = s.settlements().run(
        record.key,
        "Tester",
        progress=lambda a, b: progress.append((a, b)),
        sensitivity=[
            (
                "Finer mesh",
                dict(record.payload["settings"], mesh_m=0.125),
                record.payload["loads_kN"],
            )
        ],
    )
    assert activity.execution_status.value == "succeeded", activity.snapshot.payload
    result = activity.snapshot.payload["details"]["result"]
    assert not result["worker"]["qt_loaded"] and len(result["cases"]) == 2 and progress
    for fmt in ("pdf", "csv", "xlsx", "png", "svg", "zip"):
        report = s.generate_activity_report(activity.activity_id, format=fmt)
        assert report.manifest.activity.snapshot.sha256 == activity.snapshot.sha256
        path = s.export_report(report, tmp_path / ("axial." + fmt))
        assert path.stat().st_size > 100
        if fmt == "pdf":
            text = "".join(p.extract_text() for p in PdfReader(path).pages)
            assert "EXPERIMENTAL" in text and "serviceability" in text
    backup = s.backup(tmp_path / "axial.ngfpack")
    restored_path = gateway.restore(backup, tmp_path / "Restored.ngfproj", "Tester")
    restored = gateway.open(restored_path, "Tester")
    assert restored.read_record(record.key).payload == record.payload
    restored.close()
    source = s.read_record(model.key)
    s.investigation().save_model(
        source.key, dict(source.payload, name="Changed source"), source.revision, "Author"
    )
    assert s.read_record(record.key).freshness == "stale"
    with pytest.raises(ProjectError):
        s.settlements().run(record.key, "Tester")
    issued = s.generate_activity_report(activity.activity_id, format="csv")
    assert issued.manifest.activity.snapshot.sha256 == activity.snapshot.sha256


def test_cancel_failure_and_transaction_rollback(project):
    s, record, *_ = project
    cancelled = s.settlements().run(record.key, "Tester", cancelled=lambda: True)
    assert cancelled.execution_status.value == "cancelled"
    m = copy.deepcopy(record.payload)
    m["loads_kN"] = [0, 1e8]
    changed = s.settlements().save(record.key, m, record.revision, "Tester")
    failed = s.settlements().run(changed.key, "Tester")
    assert failed.execution_status.value == "failed"
    old = s.read_record(changed.key)

    def fault(point):
        if point == "settlement_input_before_commit":
            raise RuntimeError("Injected rollback")

    s.fault = fault
    with pytest.raises(RuntimeError):
        s.settlements().save(changed.key, changed.payload, changed.revision, "Tester")
    assert s.read_record(changed.key).revision == old.revision
    s.fault = lambda point: None


def test_interrupted_recovery_and_gate(project):
    s, record, _, _, gateway = project
    details = dict(
        operation="axial_load_settlement",
        dependencies={record.key: record.revision},
        input=record.payload,
    )
    job = s.settlement_begin(details, "Tester")
    root = s.root
    s.close()
    reopened = gateway.open(root, "Tester")
    try:
        assert reopened.read_record(job.key).execution == "failed"
    finally:
        reopened.close()


def test_real_static_comparison_and_manual_calibration(project, tmp_path):
    from geopy_lepro.application.construction.demo import installation
    from geopy_lepro.application.static_tests import demo

    s, record, *_ = project
    design = s.design_save(
        "design:input:" + str(uuid4()),
        dict(
            pile=dict(
                id="SYN-STPILE",
                diameter=0.6,
                length=10,
                head_level=10,
                toe_level=0,
                unit="m",
                datum="SYN datum",
            ),
            dependencies={},
            findings=["Synthetic"],
        ),
        0,
        "Tester",
    )
    installed = s.construction().save("installation", installation(design), "Tester")
    path = tmp_path / "SYN-calibration.txt"
    path.write_text("SYNTHETIC evidence only")
    attachment = s.add_attachment(path, "Tester")
    api = s.static_tests()
    setup = api.save("setup", demo.setup(installed, design, attachment["attachment_id"]), "Tester")
    attempt = api.manual(setup.key, demo.readings(), "Tester")
    api.commit(attempt.key, "Tester")
    api.save("settings", demo.settings(setup.key), "Tester")
    api.save("requirements", demo.requirements(setup.key), "Tester")
    static_activity = api.run(setup.key, "Tester")
    assert static_activity.execution_status.value == "succeeded"
    test = next(r for r in s.list_records() if r.kind == "static:run")
    original = s.settlements().run(record.key, "Tester")
    prediction = next(r for r in s.list_records() if r.kind == "settlement:job")
    declarations = dict(
        load_reference="Applied incremental compression, kN",
        movement_reference="Stored independent frame; down positive mm",
        construction_differences="Different geometry deliberately demonstrated",
        purpose="comparison only",
        branch="B1",
    )
    comparison = s.settlements().compare(
        prediction.key, test.key, test.revision, declarations, "Tester"
    )
    assert comparison.kind == "settlement:comparison"
    assert comparison.payload["result"]["compatible"] is False
    assert len(comparison.payload["result"]["observations"]) == 4
    activity = next(a for a in s.activities() if comparison.record_id in a.entity_ids)
    for fmt in ("pdf", "csv", "xlsx", "png", "svg"):
        assert s.generate_activity_report(activity.activity_id, format=fmt).artifact_path.exists()
    calibrated = s.settlements().calibrate(
        record.key,
        dict(elastic_modulus_kPa=25000000),
        test.key,
        test.revision,
        "SYN manual adjustment, not unique",
        "Tester",
    )
    assert calibrated.key != record.key
    assert calibrated.payload["stiffness_provenance"]["category"] == "calibrated"
    assert calibrated.payload["calibration_history"][0]["static_revision"] == test.revision
    assert s.read_record(record.key).revision == record.revision
    assert (
        s.read_record(prediction.key).payload["result"]
        == original.snapshot.payload["details"]["result"]
    )
    assert s.settlements().run(calibrated.key, "Tester").execution_status.value == "succeeded"


def test_source_changes_during_calculation_discard_uncommitted_values(project):
    from geopy_lepro.application.settlement.service import SettlementService
    from geopy_lepro.engineering.foundationdesign_py.settlement import solve

    s, record, *_ = project

    class ChangingExecutor:
        def execute(self, candidates, cancelled, progress):
            result = solve(candidates[0][1])
            s.settlements().save(
                record.key,
                dict(record.payload, name="Revised during job"),
                record.revision,
                "Tester",
            )
            return dict(cases=[dict(candidate="Original", result=result)], worker={})

    activity = SettlementService(s, ChangingExecutor()).run(record.key, "Tester")
    assert activity.execution_status.value == "failed"
    assert activity.freshness_status.value == "stale"
    assert activity.snapshot.payload["details"]["result"]["cases"] == []


def test_export_cancellation_overwrite_denied_and_interruption(project, tmp_path, monkeypatch):
    from geopy_lepro.application.reports.contracts import ReportCancelled
    from geopy_lepro.infrastructure.reporting import artifact_registry as registry

    s, record, *_ = project
    activity = s.settlements().run(record.key, "Tester")
    for fmt in ("pdf", "csv", "xlsx", "png", "svg"):
        report = s.generate_activity_report(activity.activity_id, format=fmt)
        count = len(s.list_reports())
        with pytest.raises(ReportCancelled):
            s.generate_activity_report(activity.activity_id, format=fmt, cancelled=lambda: True)
        assert len(s.list_reports()) == count
        target = tmp_path / ("existing." + fmt)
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
