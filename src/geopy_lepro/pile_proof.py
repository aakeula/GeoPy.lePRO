"""Composition-root proof of the labelled synthetic pile workflow; never modifies a user project."""

import json
import sys
import time
from pathlib import Path
from uuid import uuid4

from geopy_lepro import PRODUCT_NAME, __version__


def run(output: Path):
    from PySide6.QtCore import QTimer
    from PySide6.QtGui import QColor, QImage, QPainter
    from PySide6.QtPdf import QPdfDocument
    from PySide6.QtWidgets import QDialog

    from geopy_lepro.infrastructure.persistence.projects import LocalProjectGateway
    from geopy_lepro.infrastructure.reporting import create_report_service
    from geopy_lepro.presentation.desktop.app import create_application
    from geopy_lepro.presentation.desktop.durable_shell import DurableShellWindow
    from geopy_lepro.presentation.desktop.investigation_widgets import preview_artifact

    output.mkdir(parents=True, exist_ok=True)
    app = create_application([PRODUCT_NAME])
    reporting = create_report_service()
    gateway = LocalProjectGateway(output / "settings", reporting)
    window = DurableShellWindow(reporting, output / "diagnostics", lambda _: None, gateway)
    original_task = window._task
    window._task = lambda fn, success=None, quiet=False: original_task(fn, success, quiet=True)
    evidence = {
        "version": __version__,
        "frozen": bool(getattr(sys, "frozen", False)),
        "status": "running",
        "clean_machine_test": "NOT PERFORMED",
        "independent_engineering_acceptance": "PENDING",
        "formal_code_profiles": "NONE ENABLED",
        "overall_assessment": "incomplete",
        "captures": [],
        "artifacts": [],
    }
    session = None

    def settle():
        until = time.monotonic() + 60
        while window.io_worker is not None:
            app.processEvents()
            if time.monotonic() > until:
                raise TimeoutError("Pile desktop task exceeded60seconds")
            time.sleep(0.01)
        app.processEvents()

    def capture(name):
        app.processEvents()
        if not window.grab().save(str(output / name)):
            raise OSError(name)
        evidence["captures"].append(name)

    def exercise():
        nonlocal session
        try:
            root = output / f"SYN-P6-{uuid4().hex[:8]}.ngfproj"
            session = gateway.create(
                root,
                {"name": "SYNTHETIC initial pile design", "code": "SYN-P6", "synthetic": True},
                "Proof operator",
            )
            window.attach_session(session)
            window.navigate("design")
            design = window.pages["design"].workflow
            design.demo_button.click()
            settle()
            assert len(session.investigation().records("model")) == 1, (
                window.statusBar().currentMessage()
            )
            window.navigate("ground")
            ground = window.pages["ground"].workflow
            ground.load_model()
            for target, who in (
                ("submitted", "Author"),
                ("checked", "Checker"),
                ("approved", "Approver"),
            ):
                ground.review_entity.setCurrentIndex(0)
                ground.review_target.setCurrentText(target)
                ground.reviewer.setText(who)
                ground.review_reason.setText(
                    "SYNTHETIC local review; not independent method acceptance"
                )
                ground.review()
                settle()
            assert ground.model_record.review == "approved"
            ground.load_water()
            ground.save_water()
            settle()
            for target, who in (
                ("submitted", "Author"),
                ("checked", "Checker"),
                ("approved", "Approver"),
            ):
                ground.review_entity.setCurrentIndex(1)
                ground.review_target.setCurrentText(target)
                ground.reviewer.setText(who)
                ground.review()
                settle()
            assert ground.water_record.review == "approved"
            window.navigate("design")
            design.demo_design_button.click()
            design.save_button.click()
            settle()
            assert design.record and not design.record.payload["findings"], design.status.text()
            record_key = design.record.key
            saved_report = session.generate_activity_report(design.last_activity)
            session.export_report(saved_report, output / "input-activity.pdf")
            window.resize(1440, 900)
            capture("pile-inputs-1440.png")
            ticks = []
            ticker = QTimer()
            ticker.setInterval(25)
            ticker.timeout.connect(lambda: ticks.append(1))
            ticker.start()
            design.run_button.click()
            settle()
            ticker.stop()
            assert len(ticks) > 2, "Qt event loop did not remain responsive"
            activity = next(
                a for a in session.activities() if a.activity_id == design.last_activity
            )
            result = activity.snapshot.payload["details"]["result"]
            assert result["status"] == "succeeded", result
            initial_sha = activity.snapshot.sha256
            case = result["cases"][0]["result"]
            assert abs(case["resistance"]["total_unfactored_kN"] - 334.800749509145) < 1e-7
            assert case["factor_arithmetic"]["design_resistance_kN"] == 300
            assert case["factor_arithmetic"]["governing"]["ratio"] == 1.05
            assert result["worker"]["qt_loaded"] is False
            evidence["event_loop_ticks_during_job"] = len(ticks)
            evidence["resistance_kN"] = case["resistance"]
            evidence["sandbox_governing_ratio"] = case["factor_arithmetic"]["governing"]["ratio"]
            evidence["worker_qt_loaded"] = result["worker"]["qt_loaded"]
            for fmt in ("pdf", "csv", "xlsx", "png", "svg"):
                tools = design.reports
                tools.format.setCurrentText(fmt)
                tools.generate.click()
                settle()
                report = tools.report
                assert report and report.manifest.format == fmt, window.statusBar().currentMessage()
                session.export_report(report, output / ("pile-result." + fmt))
                evidence["artifacts"].append(
                    {
                        "format": fmt,
                        "report_id": str(report.manifest.report_id),
                        "sha256": report.manifest.artifact_sha256,
                    }
                )
                closer = QTimer()
                closer.setInterval(150)
                closer.timeout.connect(
                    lambda: [w.accept() for w in app.topLevelWidgets() if isinstance(w, QDialog)]
                )
                closer.start()
                try:
                    preview_artifact(report, session, window)
                finally:
                    closer.stop()
                if fmt == "pdf":
                    document = QPdfDocument()
                    document.load(str(report.preview_path))
                    assert document.pageCount() > 0
                    evidence["pdf_pages"] = document.pageCount()
                    for page, name in (
                        (0, "pile-pdf-first.png"),
                        (document.pageCount() - 1, "pile-pdf-last.png"),
                    ):
                        rendered = document.render(page, document.pagePointSize(page).toSize() * 2)
                        image = QImage(rendered.size(), QImage.Format.Format_RGB32)
                        image.fill(QColor("white"))
                        painter = QPainter(image)
                        painter.drawImage(0, 0, rendered)
                        painter.end()
                        assert image.save(str(output / name))
                    document.close()
            design.compare_button.click()
            settle()
            comparison = next(
                a for a in session.activities() if a.activity_id == design.last_activity
            )
            assert len(comparison.snapshot.payload["details"]["result"]["cases"]) == 6
            assert design.results.rowCount() == 6
            for fmt in ("csv", "svg"):
                report = session.generate_activity_report(comparison.activity_id, format=fmt)
                session.export_report(report, output / ("comparison." + fmt))
            evidence["comparison_candidates"] = 6
            scroll = window.pages["design"].tabs.currentWidget()
            scroll.verticalScrollBar().setValue(scroll.verticalScrollBar().maximum())
            capture("pile-results-1440.png")
            design.geometry["diameter"].setText("0.4")
            design.save_button.click()
            settle()
            old = next(a for a in session.activities() if a.activity_id == activity.activity_id)
            assert old.freshness_status.value == "stale" and old.snapshot.sha256 == initial_sha
            evidence["source_revision_staleness"] = "passed; original snapshot preserved"
            design.run_button.click()
            settle()
            current = next(a for a in session.activities() if a.activity_id == design.last_activity)
            assert current.activity_id != activity.activity_id
            assert (
                current.snapshot.payload["details"]["result"]["cases"][0]["result"][
                    "factor_arithmetic"
                ]["design_resistance_kN"]
                is None
            )
            evidence["explicit_recalculation"] = (
                "new result; characteristic values not reused for changed geometry"
            )
            archive = session.backup(output / f"pile-{uuid4().hex[:8]}.ngfpack")
            restored = gateway.restore(
                archive, output / f"Restored-{uuid4().hex[:8]}.ngfproj", "Proof"
            )
            copy = gateway.open(restored, "Proof")
            try:
                assert copy.read_record(record_key).revision == 2
                assert len(copy.list_reports()) >= 8
                assert len(copy.attachments()) >= 6
            finally:
                copy.close()
            evidence["backup_restore"] = "passed"
            session.close()
            window.session = None
            session = gateway.open(root, "Proof")
            window.attach_session(session)
            window.navigate("design")
            design = window.pages["design"].workflow
            design.load()
            assert design.geometry["diameter"].text() == "0.4"
            design.inspect()
            evidence["reopen"] = "passed"
            for width, height in ((1440, 900), (1280, 720)):
                window.resize(width, height)
                capture(f"pile-reopened-{width}.png")
            window.navigate("reports")
            capture("pile-report-register.png")
            evidence["project"] = str(root)
            evidence["status"] = "passed"
        except Exception as error:
            evidence.update(
                status="failed",
                error=f"{type(error).__name__}: {error}",
                desktop_status=window.statusBar().currentMessage(),
            )
        finally:
            if session:
                session.close()
            window.session = None
            window.pending.clear()
            window.dirty = False
            window.close()
            (output / "pile-test.json").write_text(json.dumps(evidence, indent=2), encoding="utf-8")
            app.quit()

    window.show()
    QTimer.singleShot(200, exercise)
    app.exec()
    return 0 if evidence["status"] == "passed" else 1
