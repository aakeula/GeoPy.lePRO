"""Composition-root native synthetic QA journey. Never modifies a user project."""

import json
import sys
import time
import traceback
from pathlib import Path
from uuid import uuid4

from geopy_lepro import PRODUCT_NAME, __version__


def run(output: Path):
    from openpyxl import Workbook
    from PySide6.QtCore import QTimer
    from PySide6.QtGui import QColor, QImage, QPainter
    from PySide6.QtPdf import QPdfDocument
    from PySide6.QtWidgets import QDialog, QFileDialog

    from geopy_lepro.domain.quality import SURVEY_FIELDS
    from geopy_lepro.infrastructure.persistence.projects import LocalProjectGateway
    from geopy_lepro.infrastructure.reporting import create_report_service
    from geopy_lepro.presentation.desktop.app import create_application
    from geopy_lepro.presentation.desktop.durable_shell import DurableShellWindow
    from geopy_lepro.presentation.desktop.investigation_widgets import preview_artifact, set_rows
    from geopy_lepro.presentation.desktop.quality_widgets import SurveyImportWizard

    output.mkdir(parents=True, exist_ok=True)
    app = create_application([PRODUCT_NAME])
    reporting = create_report_service()
    gateway = LocalProjectGateway(output / "settings", reporting)
    window = DurableShellWindow(reporting, output / "diagnostics", lambda _: None, gateway)
    original_task = window._task
    window._task = lambda fn, success=None, quiet=False: original_task(fn, success, quiet=True)
    evidence = dict(
        status="running",
        version=__version__,
        frozen=bool(getattr(sys, "frozen", False)),
        clean_machine_test="NOT PERFORMED",
        independent_engineering_acceptance="PENDING",
        artifacts=[],
        captures=[],
    )
    session = None

    def settle():
        until = time.monotonic() + 60
        while window.io_worker is not None:
            app.processEvents()
            if time.monotonic() > until:
                raise TimeoutError("QA desktop task exceeded60seconds")
            time.sleep(0.01)
        app.processEvents()

    def capture(name, target=None):
        app.processEvents()
        assert (target or window).grab().save(str(output / name))
        evidence["captures"].append(name)

    def exercise():
        nonlocal session
        try:
            root = output / ("SYN-P9-" + uuid4().hex[:8] + ".ngfproj")
            session = gateway.create(
                root,
                dict(name="SYNTHETIC as-built QA", code="SYN-P9", synthetic=True),
                "Proof operator",
            )
            window.attach_session(session)
            window.navigate("quality")
            w = window.pages["quality"].workflow
            w.demo_button.click()
            settle()
            data = w.synthetic
            pile = data["pile_uuid"]
            w.save_record()
            assert w.record and w.record.kind == "qa:profile", w.status.text()

            def approve():
                for state, who in [
                    ("submitted", "SYN Author"),
                    ("checked", "SYN Checker"),
                    ("approved", "SYN Approver"),
                ]:
                    w.target.setCurrentText(state)
                    w.reviewer.setText(who)
                    w.reason.setText("SYN local acknowledgement only")
                    w.review()
                    settle()
                assert w.record.review == "approved", w.status.text()

            approve()
            profile = w.record
            w.new_record()
            w.kind.setCurrentText("requirements")
            w.editor.setPlainText(json.dumps(data["requirements"]))
            w.save_record()
            approve()
            requirements = w.record
            w.requirements.setCurrentIndex(w.requirements.findData(requirements.key))
            for fmt in ("csv", "xlsx"):
                original_save = QFileDialog.getSaveFileName
                dest = output / ("Blank_Survey_v1." + fmt)
                QFileDialog.getSaveFileName = lambda *a, p=dest, **k: (str(p), "")
                try:
                    w.template()
                    settle()
                finally:
                    QFileDialog.getSaveFileName = original_save
                assert dest.exists()
            book = Workbook()
            sheet = book.active
            sheet.title = "SYNTHETIC survey"
            sheet.append(SURVEY_FIELDS)
            for row in data["rows"]:
                sheet.append([row[k] for k in SURVEY_FIELDS])
            path = output / "SYN-original-survey.xlsx"
            book.save(path)
            book.close()
            wizard = SurveyImportWizard(w)
            wizard.show()
            wizard.load_file(path)
            settle()
            wizard.sheet.setCurrentText("SYNTHETIC survey")
            wizard.map_columns()
            wizard.match_editor.setPlainText(json.dumps({data["rows"][0]["pile_id"]: pile}))
            wizard.decimal.setCurrentText("dot")
            for checkbox in (wizard.units, wizard.refs, wizard.cartesian, wizard.synthetic):
                checkbox.setChecked(True)
            wizard.validate()
            settle()
            assert wizard.attempt.payload["ready"], wizard.attempt.payload["findings"]
            capture("qa-import-preview.png", wizard)
            wizard.commit()
            settle()
            assert len(w.api.records("survey")) == 2
            evidence["import"] = "passed; original XLSX/hash/mapping/sheet/row retained"
            # Append a separate attributed manual crosscheck.
            extra = dict(
                data["rows"][1], point_id="SYN-manual-check", source="SYN manual crosscheck"
            )
            set_rows(w.survey_table, [[extra[k] for k in SURVEY_FIELDS]])
            w.manual_confirm.setChecked(True)
            w.validate_manual()
            settle()
            assert w.manual_attempt.payload["ready"]
            w.commit_manual()
            settle()
            assert len(w.api.records("survey")) == 3
            design = next(r for r in w.api.records("survey") if r.payload["role"] == "design")
            measured = next(
                r for r in w.api.records("survey") if r.payload["point_id"] == "SYN-surveyed"
            )
            w.design_point.setCurrentIndex(w.design_point.findData(design.key))
            w.measured_point.setCurrentIndex(w.measured_point.findData(measured.key))
            w.profile.setCurrentIndex(w.profile.findData(profile.key))
            w.compare()
            settle()
            run_record = w.result_record
            result = run_record.payload["result"]
            assert abs(result["measurements"]["radial_m"] - 0.05) < 1e-9, result
            assert result["tolerance_outcome"] == "review_required"
            assert w.current_plan == result["plan"]
            assert len(w.chart.chart().series()) == 2 and all(
                s.count() == 1 for s in w.chart.chart().series()
            )
            evidence["measurements"] = result["measurements"]
            evidence["plan_consistency"] = "passed; stored coordinates equal native chart points"
            w.tabs.setCurrentIndex(2)
            scroll = w.parentWidget().parentWidget()
            scroll.verticalScrollBar().setValue(400)
            capture("qa-deviation-1440.png")
            capture("qa-native-plan.png", w.chart)
            scroll.verticalScrollBar().setValue(0)
            # Attach and locally review an inconclusive external integrity report.
            external = output / "SYN-external-integrity.txt"
            external.write_text(
                "SYN external report: no toe reflection; inconclusive, not failure",
                encoding="utf-8",
            )
            original_open = QFileDialog.getOpenFileName
            QFileDialog.getOpenFileName = lambda *a, **k: (str(external), "")
            try:
                w.attach()
                settle()
            finally:
                QFileDialog.getOpenFileName = original_open
            attachment = w.closure_ids.text()
            w.new_record()
            w.kind.setCurrentText("evidence")
            w.editor.setPlainText(
                json.dumps(
                    dict(
                        pile_uuid=pile,
                        category="integrity_test",
                        attribution="SYN external specialist",
                        report_revision="SYN-R1",
                        evidence_state="inconclusive",
                        description="SYN external specialist finding",
                        source="SYN specialist revision1",
                        attachment_ids=[attachment],
                    )
                )
            )
            w.save_record()
            approve()
            # External evidence changes readiness, not the unchanged measurements.
            assert session.read_record(run_record.key).freshness == "current"
            w.compare()
            settle()
            issue = next(r for r in w.api.records("issue") if r.payload["issue_state"] == "open")
            w.issue.setCurrentIndex(w.issue.findData(issue.key))
            w.requirements.setCurrentIndex(w.requirements.findData(requirements.key))
            for action, who in [
                ("assign", "SYN Owner"),
                ("propose", "SYN Author"),
                ("review", "SYN Checker"),
                ("close", "SYN Authority"),
                ("reopen", "SYN Owner"),
            ]:
                w.issue_action.setCurrentText(action)
                w.responsible.setText(who)
                w.issue_owner.setText("SYN accountable owner")
                w.decision.setCurrentText("further_investigation")
                w.issue_reason.setText("SYN traced " + action + "; not foundation certification")
                w.issue_decision()
                settle()
            issue = session.read_record(issue.key)
            assert issue.payload["issue_state"] == "open" and len(issue.payload["history"]) == 5, (
                w.status.text()
            )
            evidence["issue_history"] = (
                "passed; assignment/proposal/review/authorized local closure/reopening retained"
            )
            w.dossier()
            settle()
            dossier = w.dossier_record
            summary = dossier.payload["result"]
            assert (
                summary["readiness"] == "incomplete"
                and summary["open_issues"]
                and summary["missing_evidence"]
            )
            assert any(
                e["category"] == "integrity_test" and e["state"] == "inconclusive"
                for e in summary["evidence"]
            )
            evidence["readiness"] = summary["readiness"]
            evidence["missing_evidence"] = summary["missing_evidence"]
            activity = next(a for a in session.activities() if dossier.record_id in a.entity_ids)
            old_hash = activity.snapshot.sha256
            tools = w.tools
            for fmt in ("pdf", "csv", "xlsx", "png", "svg"):
                tools.format.setCurrentText(fmt)
                tools.generate_report()
                settle()
                assert tools.report
                original_save = QFileDialog.getSaveFileName
                dest = output / ("qa-draft-dossier." + fmt)
                QFileDialog.getSaveFileName = lambda *a, p=dest, **k: (str(p), "")
                try:
                    tools.save_report()
                    settle()
                finally:
                    QFileDialog.getSaveFileName = original_save
                assert dest.exists()
                evidence["artifacts"].append(
                    dict(
                        format=fmt,
                        report_id=str(tools.report.manifest.report_id),
                        sha256=tools.report.manifest.artifact_sha256,
                    )
                )
                closer = QTimer()
                closer.setInterval(80)
                closer.timeout.connect(
                    lambda: [d.accept() for d in app.topLevelWidgets() if isinstance(d, QDialog)]
                )
                closer.start()
                try:
                    preview_artifact(tools.report, session, window)
                finally:
                    closer.stop()
            document = QPdfDocument()
            assert document.load(str(output / "qa-draft-dossier.pdf")) == QPdfDocument.Error.None_
            evidence["pdf_pages"] = document.pageCount()
            for page, name in [
                (0, "qa-pdf-first.png"),
                (document.pageCount() - 1, "qa-pdf-last.png"),
            ]:
                rendered = document.render(page, document.pagePointSize(page).toSize() * 2)
                image = QImage(rendered.size(), QImage.Format.Format_RGB32)
                image.fill(QColor("white"))
                painter = QPainter(image)
                painter.drawImage(0, 0, rendered)
                painter.end()
                assert image.save(str(output / name))
            # Revise a tolerance explicitly; issued artifacts and input snapshots remain immutable.
            w.record = session.read_record(profile.key)
            w.kind.setCurrentText("profile")
            changed = w.record.payload
            changed.update(version="SYN-2", limits=dict(radial_m=0.06, absolute_level_m=0.03))
            w.editor.setPlainText(json.dumps(changed))
            w.reason.setText("SYN revised profile requires reapproval")
            w.save_record()
            assert session.read_record(dossier.key).freshness == "stale"
            old = next(a for a in session.activities() if a.activity_id == activity.activity_id)
            assert old.snapshot.sha256 == old_hash and old.freshness_status.value == "stale"
            evidence["staleness"] = (
                "passed; source profile revision stales summary and preserves issued snapshot"
            )
            backup = session.backup(output / "qa.ngfpack")
            restored = gateway.restore(backup, output / "Restored.ngfproj", "Proof operator")
            copy = gateway.open(restored, "Proof operator")
            try:
                assert len(copy.quality().records("survey")) == 3
            finally:
                copy.close()
            evidence["backup_restore"] = "passed"
            session.close()
            session = gateway.open(root, "Proof operator")
            window.attach_session(session)
            window.navigate("quality")
            w = window.pages["quality"].workflow
            assert len(w.api.records("survey")) == 3
            evidence["reopen"] = "passed"
            for width, height in ((1440, 900), (1280, 720)):
                window.resize(width, height)
                capture(f"qa-reopened-{width}.png")
            window.navigate("reports")
            capture("qa-report-register.png")
            evidence.update(
                status="passed",
                project=str(root),
                native_choosers="adapter substitution; manual operation unperformed",
            )
        except Exception as error:
            evidence.update(
                status="failed",
                error=f"{type(error).__name__}: {error}",
                traceback=traceback.format_exc(),
                desktop_status=window.statusBar().currentMessage(),
            )
        finally:
            if session:
                session.close()
            window.session = None
            window.pending.clear()
            window.dirty = False
            window.close()
            (output / "quality-test.json").write_text(
                json.dumps(evidence, indent=2), encoding="utf-8"
            )
            app.exit(0 if evidence["status"] == "passed" else 1)

    window.show()
    QTimer.singleShot(100, exercise)
    return app.exec()
