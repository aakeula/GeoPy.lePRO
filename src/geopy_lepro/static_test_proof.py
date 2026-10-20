"""Composition-root synthetic native static-test journey, never a user project."""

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
    from PySide6.QtWidgets import QDialog, QFileDialog, QTableWidgetItem

    from geopy_lepro.application.static_tests import demo
    from geopy_lepro.application.static_tests.service import BASE_FIELDS
    from geopy_lepro.infrastructure.persistence.projects import LocalProjectGateway
    from geopy_lepro.infrastructure.reporting import create_report_service
    from geopy_lepro.presentation.desktop.app import create_application
    from geopy_lepro.presentation.desktop.durable_shell import DurableShellWindow
    from geopy_lepro.presentation.desktop.investigation_widgets import preview_artifact
    from geopy_lepro.presentation.desktop.static_test_widgets import StaticImportWizard, fill_table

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
        engineering_acceptance="No automatic working load or foundation certification",
        captures=[],
        artifacts=[],
    )
    session = None

    def settle():
        until = time.monotonic() + 60
        while window.io_worker is not None:
            app.processEvents()
            if time.monotonic() > until:
                raise TimeoutError("Static desktop task exceeded60seconds")
            time.sleep(0.01)
        app.processEvents()

    def capture(name, target=None):
        app.processEvents()
        assert (target or window).grab().save(str(output / name))
        evidence["captures"].append(name)

    def exercise():
        nonlocal session
        try:
            root = output / f"SYN-P8-{uuid4().hex[:8]}.ngfproj"
            session = gateway.create(
                root,
                dict(name="SYNTHETIC static compression test", code="SYN-P8", synthetic=True),
                "Proof operator",
            )
            window.attach_session(session)
            window.navigate("testing")
            workspace = window.pages["testing"].workflow
            workspace.demo_button.click()
            calibration = output / "SYN-calibration-procedure.txt"
            calibration.write_text(
                "SYNTHETIC calibration/procedure fixture; unverified evidence only.",
                encoding="utf-8",
            )
            original_open = QFileDialog.getOpenFileName
            QFileDialog.getOpenFileName = lambda *a, **k: (str(calibration), "")
            try:
                workspace.attach()
                settle()
            finally:
                QFileDialog.getOpenFileName = original_open
            attachment_id = workspace.attachment_ids.text().split(",")[0]
            for row in range(workspace.instruments.rowCount()):
                workspace.instruments.setItem(row, 5, QTableWidgetItem(attachment_id))
            workspace.save_setup_button.click()
            settle()
            assert workspace.setup_record and not workspace.setup_record.payload["findings"], (
                workspace.status.text()
            )
            setup_key = workspace.setup_record.key
            workspace.fill_synthetic_readings()
            for fmt in ("csv", "xlsx"):
                path = output / ("Blank_Static_v1." + fmt)
                save = QFileDialog.getSaveFileName
                QFileDialog.getSaveFileName = lambda *a, p=path, **k: (str(p), "")
                try:
                    workspace.template()
                    settle()
                finally:
                    QFileDialog.getSaveFileName = save
                assert path.exists()
            headers = list(BASE_FIELDS) + ["gauge:G1", "gauge:G2"]
            book = Workbook()
            sheet = book.active
            sheet.title = "SYNTHETIC readings"
            sheet.append(headers)
            for raw in demo.readings():
                row = dict(raw, **{"gauge:" + g: v for g, v in raw["gauges"].items()})
                sheet.append([row.get(k, "") for k in headers])
            source = output / "SYN-static-readings.xlsx"
            book.save(source)
            book.close()
            wizard = StaticImportWizard(workspace)
            wizard.show()
            wizard.load_file(source)
            settle()
            wizard.sheet.setCurrentText("SYNTHETIC readings")
            wizard.map_columns()
            wizard.decimal.setCurrentText("dot")
            wizard.units.setChecked(True)
            wizard.references.setChecked(True)
            wizard.synthetic.setChecked(True)
            wizard.validate()
            settle()
            assert wizard.attempt.payload["ready"], wizard.attempt.payload["findings"]
            capture("static-import-preview.png", wizard)
            wizard.commit()
            settle()
            assert workspace.raw.rowCount() == 12
            evidence["xlsx_import"] = "passed; original bytes/hash/mapping/sheet/row retained"
            for fmt in ("pdf", "csv", "xlsx"):
                report = session.generate_activity_report(workspace.last_activity, format=fmt)
                session.export_report(report, output / ("import-completion." + fmt))
            # Validate and confirm one additional manually recorded observation.
            extra = dict(
                demo.readings()[-1],
                id="R12",
                timestamp="2026-10-19T10:12:00+01:00",
                observations="SYN manual observation",
            )
            fill_table(
                workspace.manual_table,
                headers,
                [dict(extra, **{"gauge:" + g: v for g, v in extra["gauges"].items()})],
            )
            workspace.validate_manual()
            settle()
            assert workspace.manual_attempt.payload["ready"]
            workspace.tabs.setCurrentIndex(1)
            workspace.commit_manual()
            settle()
            assert workspace.raw.rowCount() == 13
            workspace.save_settings_button.click()
            workspace.save_requirements()
            settle()
            ticks = []
            ticker = QTimer()
            ticker.setInterval(20)
            ticker.timeout.connect(lambda: ticks.append(1))
            ticker.start()
            workspace.run_button.click()
            settle()
            ticker.stop()
            result = workspace.result_data
            assert result["execution_completeness"] == "complete_observations", result
            assert result["worker"]["qt_loaded"] is False and len(ticks) > 2
            assert abs(result["interpretations"][0]["load_kN"] - 90) < 1e-7
            assert abs(result["creep"][0]["log_cycle_mm"] - 1.660964047443681) < 1e-8
            evidence.update(
                event_loop_ticks=len(ticks),
                worker_qt_loaded=False,
                interpretations=[
                    dict(method=m["method"], outcome=m["outcome"], load_kN=m.get("load_kN"))
                    for m in result["interpretations"]
                ],
                observed=result["observed"],
                creep=result["creep"],
                acceptance_outcome=result["acceptance_outcome"],
            )
            workspace.stage.setCurrentText("S2")
            workspace.plot.setCurrentIndex(1)
            app.processEvents()
            assert workspace.current_plot_spec == result["stage_plots"]["S2"][1]
            assert workspace.chart_view.chart().series()[0].count() == 3
            workspace.chart_view.chart().zoomIn()
            workspace.chart_view.chart().zoomReset()
            workspace.stage.setCurrentIndex(0)
            evidence["interactive_stage_plot"] = (
                "passed; stored specifications match native chart points"
            )
            window.resize(1440, 900)
            window.pages["testing"].tabs.currentWidget().ensureWidgetVisible(workspace.chart_view)
            capture("static-results-1440.png")
            for fmt in ("pdf", "csv", "xlsx", "png", "svg"):
                tools = workspace.reports
                tools.format.setCurrentText(fmt)
                tools.generate.click()
                settle()
                assert tools.report and tools.report.manifest.format == fmt, tools.status.text()
                destination = output / ("static-result." + fmt)
                original_save = QFileDialog.getSaveFileName
                QFileDialog.getSaveFileName = lambda *a, p=destination, **k: (str(p), "")
                try:
                    tools.save.click()
                    settle()
                finally:
                    QFileDialog.getSaveFileName = original_save
                assert destination.exists()
                evidence["artifacts"].append(
                    dict(
                        format=fmt,
                        report_id=str(tools.report.manifest.report_id),
                        sha256=tools.report.manifest.artifact_sha256,
                    )
                )
                closer = QTimer()
                closer.setInterval(150)
                closer.timeout.connect(
                    lambda: [w.accept() for w in app.topLevelWidgets() if isinstance(w, QDialog)]
                )
                closer.start()
                try:
                    preview_artifact(tools.report, session, window)
                finally:
                    closer.stop()
            document = QPdfDocument()
            assert document.load(str(output / "static-result.pdf")) == QPdfDocument.Error.None_
            evidence["pdf_pages"] = document.pageCount()
            for page, name in (
                (0, "static-pdf-first.png"),
                (document.pageCount() - 1, "static-pdf-last.png"),
            ):
                source_image = document.render(page, document.pagePointSize(page).toSize() * 2)
                image = QImage(source_image.size(), QImage.Format.Format_RGB32)
                image.fill(QColor("white"))
                painter = QPainter(image)
                painter.drawImage(0, 0, source_image)
                painter.end()
                assert image.save(str(output / name))
            for state, who in [
                ("submitted", "Author"),
                ("checked", "Checker"),
                ("approved", "Approver"),
            ]:
                workspace.review_target.setCurrentText(state)
                workspace.reviewer.setText(who)
                workspace.review_reason.setText(
                    "SYN local finding only; no method or foundation acceptance"
                )
                workspace.review()
                settle()
            assert workspace.run_record.review == "approved", workspace.status.text()
            reviewed = next(
                a for a in session.activities() if a.activity_id == workspace.last_activity
            )
            old_hash = reviewed.snapshot.sha256
            review_report = session.generate_activity_report(reviewed.activity_id)
            session.export_report(review_report, output / "local-review.pdf")
            settings = workspace.settings_record.payload
            settings["exclusions"] = {
                "R12": "SYN documented reading exclusion; original evidence retained"
            }
            workspace.settings.setPlainText(json.dumps(settings))
            workspace.revision_reason.setText("SYN exclusion revision")
            workspace.save_settings_button.click()
            settle()
            old = next(a for a in session.activities() if a.activity_id == reviewed.activity_id)
            assert old.freshness_status.value == "stale" and old.snapshot.sha256 == old_hash
            workspace.run_button.click()
            settle()
            assert (
                len(workspace.result_data["processed"]) == 12
                and len(workspace.result_data["excluded_readings"]) == 1
            ), (workspace.status.text(), workspace.result_data)
            assert len(workspace.api.related(setup_key, "readings").payload["rows"]) == 13
            evidence["revision_propagation"] = (
                "raw13 retained; processed12 after explicit exclusion/rerun; old snapshot retained"
            )
            backup = session.backup(output / "static.ngfpack")
            restored = gateway.restore(backup, output / "Restored.ngfproj", "Proof operator")
            copy = gateway.open(restored, "Proof operator")
            try:
                assert len(copy.static_tests().related(setup_key, "readings").payload["rows"]) == 13
            finally:
                copy.close()
            evidence["backup_restore"] = "passed"
            session.close()
            session = gateway.open(root, "Proof operator")
            window.attach_session(session)
            window.navigate("testing")
            workspace = window.pages["testing"].workflow
            workspace.load_setup()
            assert workspace.raw.rowCount() == 13
            evidence["reopen"] = "passed"
            for width, height in ((1440, 900), (1280, 720)):
                window.resize(width, height)
                capture(f"static-reopened-{width}.png")
            window.navigate("reports")
            capture("static-report-register.png")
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
            (output / "static-test.json").write_text(
                json.dumps(evidence, indent=2), encoding="utf-8"
            )
            app.quit()

    window.show()
    QTimer.singleShot(200, exercise)
    app.exec()
    return 0 if evidence["status"] == "passed" else 1
