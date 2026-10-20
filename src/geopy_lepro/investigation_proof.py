"""Composition-root synthetic desktop proof; no user project is modified."""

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
    service = create_report_service()
    gateway = LocalProjectGateway(output / "settings", service)
    window = DurableShellWindow(service, output / "diagnostics", lambda _: None, gateway)
    original_task = window._task
    window._task = lambda function, success=None, quiet=False: original_task(
        function, success, quiet=True
    )
    evidence = {
        "version": __version__,
        "frozen": bool(getattr(sys, "frozen", False)),
        "status": "running",
        "independent_engineering_review": "PENDING",
        "clean_machine_test": "NOT PERFORMED",
        "captures": [],
    }
    session = None

    def settle():
        limit = time.monotonic() + 45
        while window.io_worker is not None:
            app.processEvents()
            if time.monotonic() > limit:
                raise TimeoutError("Desktop worker did not finish")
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
            root = output / f"SYNTHETIC-{uuid4().hex[:8]}.ngfproj"
            session = gateway.create(
                root,
                {"name": "SYNTHETIC Prompt 5 workflow", "code": "SYN-P5", "synthetic": True},
                "Proof operator",
            )
            window.attach_session(session)
            window.navigate("ground")
            ground = window.pages["ground"].workflow
            ground.demo_button.click()
            settle()
            ground.save_model()
            settle()
            assert ground.model_record and not ground.model_record.payload["findings"]
            ground.tabs.setCurrentIndex(2)
            for state, who in [
                ("submitted", "Author"),
                ("checked", "Checker"),
                ("approved", "Approver"),
            ]:
                ground.review_target.setCurrentText(state)
                ground.reviewer.setText(who)
                ground.review_reason.setText(
                    "SYNTHETIC local workflow only; not engineering acceptance"
                )
                ground.review()
                settle()
            assert ground.model_record.review == "approved"
            ground.tabs.setCurrentIndex(1)
            ground.save_water()
            settle()
            ground.review_entity.setCurrentIndex(1)
            for state, who in [
                ("submitted", "Author"),
                ("checked", "Checker"),
                ("approved", "Approver"),
            ]:
                ground.review_target.setCurrentText(state)
                ground.reviewer.setText(who)
                ground.review()
                settle()
            assert ground.water_record.review == "approved"
            ground.tabs.setCurrentIndex(0)
            window.resize(1440, 900)
            capture("ground-model-1440.png")
            window.navigate("investigation")
            investigation = window.pages["investigation"].workflow
            investigation.example_config()
            investigation.run_spt()
            settle()
            spt = next(
                a for a in session.activities() if a.activity_id == investigation.last_activity
            )
            result = spt.snapshot.payload["details"]["result"]
            assert result["rows"][-1]["raw_n"] is None
            assert abs(result["rows"][0]["n60"] - 40) < 1e-9
            evidence["spt_refusal"] = "retained; no invented N"
            investigation.run_stress()
            settle()
            activity = next(
                a for a in session.activities() if a.activity_id == investigation.last_activity
            )
            result = activity.snapshot.payload["details"]["result"]
            assert result["status"] == "succeeded"
            assert abs(result["rows"][-1]["effective_kPa"] - 61) < 1e-8
            evidence["stress_at_5m_kPa"] = result["rows"][-1]
            for fmt in ("pdf", "csv", "xlsx", "png", "svg"):
                investigation.reports.format.setCurrentText(fmt)
                investigation.reports.generate.click()
                settle()
                report = investigation.reports.report
                assert report.manifest.format == fmt
                session.export_report(report, output / ("stress-summary." + fmt))
                evidence["phase"] = "preview " + fmt
                (output / "progress.json").write_text(json.dumps(evidence), encoding="utf-8")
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
                    doc = QPdfDocument()
                    doc.load(str(report.preview_path))
                    assert doc.pageCount() > 0
                    rendered = doc.render(0, doc.pagePointSize(0).toSize() * 2)
                    image = QImage(rendered.size(), QImage.Format.Format_RGB32)
                    image.fill(QColor("white"))
                    painter = QPainter(image)
                    painter.drawImage(0, 0, rendered)
                    painter.end()
                    assert image.save(str(output / "pdf-page.png"))
                    evidence["pdf_pages"] = doc.pageCount()
                    doc.close()
            investigation.tabs.setCurrentIndex(1)
            for width, height in ((1440, 900), (1280, 720)):
                window.resize(width, height)
                capture(f"investigation-{width}.png")
            investigation.capture_log()
            settle()
            log = session.generate_activity_report(investigation.last_activity, format="svg")
            session.export_report(log, output / "borehole-log.svg")
            archive = session.backup(output / f"workflow-{uuid4().hex[:8]}.ngfpack")
            restored = gateway.restore(
                archive, output / f"Restored-{uuid4().hex[:8]}.ngfproj", "Proof"
            )
            copy = gateway.open(restored, "Proof")
            try:
                assert copy.read_record(ground.model_record.key).review == "approved"
                assert len(copy.list_reports()) >= 6
            finally:
                copy.close()
            evidence["backup_restore"] = "passed"
            model_key = ground.model_record.key
            session.close()
            window.session = None
            session = gateway.open(root, "Proof")
            window.attach_session(session)
            assert session.read_record(model_key).review == "approved"
            evidence["reopen"] = "passed"
            evidence["project"] = str(root)
            evidence["status"] = "passed"
        except Exception as exc:
            evidence.update(
                status="failed",
                error=f"{type(exc).__name__}: {exc}",
                desktop_status=window.statusBar().currentMessage(),
            )
        finally:
            if session:
                session.close()
            window.session = None
            window.dirty = False
            window.close()
            (output / "investigation-test.json").write_text(
                json.dumps(evidence, indent=2), encoding="utf-8"
            )
            app.quit()

    window.show()
    QTimer.singleShot(200, exercise)
    app.exec()
    return 0 if evidence["status"] == "passed" else 1
