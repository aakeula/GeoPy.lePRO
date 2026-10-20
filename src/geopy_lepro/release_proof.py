"""Single-project release journey through real services, with native Qt report preview.

This composition-root diagnostic creates only explicitly synthetic projects. It is
software evidence, not independent engineering acceptance or a manual usability test.
"""

import hashlib
import json
import sys
import traceback
import zipfile
from pathlib import Path
from uuid import uuid4

from geopy_lepro import __version__


def run(output: Path):
    from PySide6.QtPdf import QPdfDocument

    from geopy_lepro.application.construction import demo as concrete
    from geopy_lepro.application.designs.demo import synthetic_design, synthetic_pile_model
    from geopy_lepro.application.investigation.demo import (
        synthetic_spt_configuration,
        synthetic_water,
    )
    from geopy_lepro.application.quality import demo as quality
    from geopy_lepro.application.reports.contracts import available_formats
    from geopy_lepro.application.static_tests import demo as static
    from geopy_lepro.infrastructure.persistence.projects import LocalProjectGateway
    from geopy_lepro.infrastructure.reporting import create_report_service
    from geopy_lepro.presentation.desktop.app import create_application
    from geopy_lepro.presentation.desktop.durable_shell import DurableShellWindow

    output.mkdir(parents=True, exist_ok=True)
    app = create_application(["GeoPy.lePRO SYNTHETIC release verification"])
    reporting = create_report_service()
    gateway = LocalProjectGateway(output / "settings", reporting)
    evidence = dict(
        version=__version__,
        frozen=bool(getattr(sys, "frozen", False)),
        status="running",
        clean_windows="NOT PERFORMED",
        engineering_review="PENDING",
        reports=[],
        steps=[],
    )
    session = window = None

    def approve(api, record):
        for target, who in (
            ("submitted", "SYN Author"),
            ("checked", "SYN Checker"),
            ("approved", "SYN Approver"),
        ):
            record = api.review(
                record.key,
                record.revision,
                target,
                who,
                "SYN local attribution only; not engineering method approval",
            )
        return record

    try:
        root = output / ("SYN-release-" + uuid4().hex[:8] + ".ngfproj")
        session = gateway.create(
            root,
            dict(name="SYNTHETIC release workflow", code="SYN10", synthetic=True),
            "SYN Operator",
        )
        identity = session.manifest["project_id"]
        imported = session.seed_investigation_demo("SYN Operator")
        evidence["steps"].extend(["create project", "six CSV datasets imported transactionally"])
        api = session.investigation()
        spt = api.run_spt_profile(
            [r.key for r in session.list_records() if r.kind == "imported:spt"],
            synthetic_spt_configuration(),
            "SYN Operator",
        )
        model = approve(api, api.save_model(None, synthetic_pile_model(imported), 0, "SYN Author"))
        water = approve(
            api,
            api.save_water(
                None, synthetic_water(model.key, imported["water_evidence"]), 0, "SYN Author"
            ),
        )
        stress = api.run_stress(model.key, water.key, [0, 1, 2, 5], "SYN Operator")
        assert (
            abs(stress.snapshot.payload["details"]["result"]["rows"][-1]["effective_kPa"] - 61)
            < 1e-8
        )
        design = session.designs().save(None, synthetic_design(model, water), 0, "SYN Author")
        design_run = session.designs().run(design.key, design.revision, "SYN Operator")
        assert design_run.execution_status.value == "succeeded"
        evidence["steps"].extend(
            [
                "SPT/refusal preserved",
                "local model/water review",
                "hydrostatic stress",
                "synthetic axial design; incomplete checks",
            ]
        )
        # Match the measured installation and static setup to this same design geometry.
        installation = concrete.installation(design)
        pile = design.payload["pile"]
        installation["boring_end_depth"] = pile["length"]
        installation["actual"].update(
            diameter=pile["diameter"],
            ground_level=pile["head_level"],
            platform_level=pile["head_level"],
            cutoff_level=pile["head_level"],
            founding_level=pile["toe_level"],
            placement_top_level=pile["head_level"],
            datum=pile["vertical_datum"],
        )
        installed = session.construction().save("installation", installation, "SYN Operator")
        ticket = concrete.ticket(installed.payload["pile_uuid"])
        ticket["allocations"][0]["extent"].update(
            top_level=pile["head_level"], toe_level=pile["toe_level"], datum=pile["vertical_datum"]
        )
        session.construction().save("ticket", ticket, "SYN Operator")
        reconciliation = session.construction().run(
            installed.key, concrete.configuration(), "SYN Operator"
        )
        original = output / "SYN-calibration.txt"
        original.write_text("SYNTHETIC calibration fixture; no authenticated certificate", "utf-8")
        attachment = session.add_attachment(original, "SYN Operator")
        tests = session.static_tests()
        setup_data = static.setup(installed, design, attachment["attachment_id"])
        setup_data.update(
            diameter=pile["diameter"],
            length=pile["length"],
            pile_head_level=pile["head_level"],
            pile_toe_level=pile["toe_level"],
            datum=pile["vertical_datum"],
        )
        setup = tests.save("setup", setup_data, "SYN Operator")
        assert not setup.payload["findings"], setup.payload["findings"]
        attempt = tests.manual(setup.key, static.readings(), "SYN Operator")
        assert attempt.payload["ready"], attempt.payload["findings"]
        tests.commit(attempt.key, "SYN Operator")
        settings = static.settings(setup.key)
        for method in settings["interpretations"]:
            method["diameter"] = pile["diameter"]
            if "axial_length" in method:
                method["axial_length"] = pile["length"]
        tests.save("settings", settings, "SYN Operator")
        tests.save("requirements", static.requirements(setup.key), "SYN Operator")
        static_run = tests.run(setup.key, "SYN Operator")
        evidence["steps"].extend(
            ["same-pile installation/concrete", "static readings/interpretation"]
        )
        qa = session.quality()
        data = quality.prepare(qa, "SYN Operator")
        profile = approve(qa, qa.save("profile", data["profile"], "SYN Operator"))
        requirements = approve(qa, qa.save("requirements", data["requirements"], "SYN Operator"))
        points = [qa.save("survey", row, "SYN Operator") for row in data["rows"]]
        qa.compare(points[0].key, points[1].key, profile.key, "SYN Operator")
        issue = next(r for r in qa.records("issue") if r.payload["issue_state"] == "open")
        qa.issue_decision(
            issue.key,
            issue.revision,
            "assign",
            "SYN Operator",
            "SYN unresolved deviation retained for review",
            requirements.key,
            responsible_person="SYN accountable owner",
        )
        dossier = qa.dossier(data["pile_uuid"], requirements.key, "SYN Operator")
        assert dossier.payload["result"]["readiness"] == "incomplete"
        evidence["steps"].extend(
            [
                "distinct design/survey coordinates",
                "QA issue assigned, open",
                "draft incomplete dossier; missing evidence retained",
            ]
        )
        selected = {}
        for activity in session.activities():
            selected.setdefault(activity.module, activity)
        selected.update(
            investigation=stress,
            design=design_run,
            construction=reconciliation,
            static_test=static_run,
        )
        selected["quality"] = next(
            a for a in session.activities() if dossier.record_id in a.entity_ids
        )
        # Also preserve an SPT report with the refusal diagnostics.
        selected["spt"] = spt
        selected["ground_model"] = next(
            a
            for a in session.activities()
            if model.record_id in a.entity_ids and a.module == "ground_model"
        )
        exports = output / "exports"
        exports.mkdir(exist_ok=True)
        for label, activity in selected.items():
            for fmt in available_formats(activity):
                report = session.generate_activity_report(activity.activity_id, format=fmt)
                path = session.export_report(report, exports / (label + "." + fmt))
                assert report.manifest.activity.snapshot.sha256 == activity.snapshot.sha256
                if fmt == "pdf":
                    doc = QPdfDocument()
                    assert doc.load(str(path)) == QPdfDocument.Error.None_
                    assert doc.pageCount() > 0
                    assert doc.render(0, doc.pagePointSize(0).toSize()).save(
                        str(exports / (label + "-preview.png"))
                    )
                    doc.close()
                if fmt == "zip":
                    with zipfile.ZipFile(path) as archive:
                        manifest = json.loads(archive.read("manifest.json"))
                        assert (
                            hashlib.sha256(archive.read("summary.pdf")).hexdigest()
                            == (manifest["summary"]["sha256"])
                        )
                evidence["reports"].append(
                    dict(
                        module=activity.module,
                        format=fmt,
                        path=str(path),
                        snapshot=activity.snapshot.sha256,
                        report_id=str(report.manifest.report_id),
                    )
                )
        audited = set()
        evidence["activity_kind_reports"] = []
        for activity in session.activities():
            kind = (activity.module, activity.activity_type)
            if kind in audited:
                continue
            audited.add(kind)
            report = session.generate_activity_report(activity.activity_id)
            evidence["activity_kind_reports"].append(
                dict(
                    module=kind[0],
                    activity=kind[1],
                    report_id=str(report.manifest.report_id),
                    path=str(report.artifact_path),
                )
            )
        evidence["activity_audit"] = [
            dict(
                module=a.module,
                activity=a.activity_type,
                id=str(a.activity_id),
                formats=available_formats(a),
            )
            for a in session.activities()
        ]
        window = DurableShellWindow(reporting, output / "diagnostics", lambda _: None, gateway)
        window.attach_session(session)
        window.navigate("reports")
        window.show()
        app.processEvents()
        assert window.grab().save(str(output / "report-register.png"))
        window.resize(1280, 720)
        app.processEvents()
        assert window.grab().save(str(output / "report-register-1280.png"))
        archive = session.backup(output / "SYNTHETIC-complete.ngfpack")
        restored_path = gateway.restore(
            archive, output / ("Restored-" + uuid4().hex[:8] + ".ngfproj"), "SYN Operator"
        )
        restored = gateway.open(restored_path, "SYN Operator")
        try:
            assert restored.manifest["project_id"] == identity
            assert len(restored.list_reports()) == len(session.list_reports())
            assert restored.read_record(dossier.key).payload == dossier.payload
        finally:
            restored.close()
        evidence["steps"].append("backup/restore same project identity, reports and dossier")
        evidence.update(
            status="passed",
            project=str(root),
            sample=str(archive),
            project_id=identity,
            interface_scope="native register/Qt PDF rendering; workflow uses real services",
        )
    except Exception:
        evidence.update(status="failed", error=traceback.format_exc())
    finally:
        if window:
            window.session = None
            window.close()
        if session:
            session.close()
        (output / "release-test.json").write_text(json.dumps(evidence, indent=2), "utf-8")
    return 0 if evidence["status"] == "passed" else 1
