"""Development-host source/frozen monitoring UI qualification; synthetic only."""

import json
import sys
import time
from pathlib import Path
from uuid import uuid4


def run(output: Path):
    from PySide6.QtCore import QTimer
    from PySide6.QtPdf import QPdfDocument
    from PySide6.QtWidgets import QDialog, QFileDialog

    from geopy_lepro import __version__
    from geopy_lepro.infrastructure.persistence.projects import LocalProjectGateway
    from geopy_lepro.infrastructure.reporting import create_report_service
    from geopy_lepro.presentation.desktop.app import create_application
    from geopy_lepro.presentation.desktop.durable_shell import DurableShellWindow
    from geopy_lepro.presentation.desktop.investigation_widgets import preview_artifact
    from geopy_lepro.presentation.desktop.monitoring_widgets import MonitoringImportWizard

    output.mkdir(parents=True, exist_ok=True)
    app = create_application([])
    reporting = create_report_service()
    gateway = LocalProjectGateway(output / "settings", reporting)
    window = DurableShellWindow(reporting, output / "diagnostics", lambda _: None, gateway)
    original_task = window._task
    window._task = lambda fn, success=None, quiet=False: original_task(fn, success, quiet=True)
    evidence = dict(
        version=__version__,
        frozen=bool(getattr(sys, "frozen", False)),
        engineering_acceptance="PENDING; SYNTHETIC numerical behaviour only",
        clean_windows="NOT PERFORMED",
        status="running",
    )
    session = None

    def settle():
        until = time.monotonic() + 120
        while window.io_worker is not None:
            app.processEvents()
            time.sleep(0.01)
            if time.monotonic() > until:
                raise TimeoutError("Monitoring desktop task exceeded120seconds")
        app.processEvents()

    def exercise():
        nonlocal session
        try:
            session = gateway.create(
                output / ("SYN-monitoring-" + uuid4().hex[:8] + ".ngfproj"),
                dict(name="SYNTHETIC monitoring demonstration", code="SYN11E", synthetic=True),
                "SYN proof operator",
            )
            window.attach_session(session)
            window.navigate("monitoring")
            widget = window.pages["monitoring"].workflow
            widget.seed()
            settle()
            widget.evaluate()
            settle()
            assert widget.record and widget.record.kind == "monitor:run", (
                window.statusBar().currentMessage()
            )
            p = next(p for p in widget.api.records("point") if p.payload["point_id"] == "SYN-A")
            widget.point.setCurrentIndex(widget.point.findData(p.key))
            for field, value in dict(
                timestamp="2026-10-07T00:00:00Z", reading="112", source="SYN manual source"
            ).items():
                widget.inputs[field].setText(value)
            widget.save_observation()
            settle()
            p = next(p for p in widget.api.records("point") if p.payload["point_id"] == "SYN-B")
            source = output / "SYN-import.csv"
            widget.api.files.template(source)
            with source.open("a", newline="", encoding="utf-8") as stream:
                import csv

                csv.writer(stream).writerow(
                    [
                        "SYN-B",
                        p.payload["series_id"],
                        "2026-10-07T00:00:00Z",
                        "25",
                        "mm",
                        "SYN observer",
                        "SYNTHETIC import",
                        "good",
                        "SYN ONLY",
                        p.payload["datum"],
                        "",
                    ]
                )
            wizard = MonitoringImportWizard(widget)
            wizard.show()
            wizard.load_file(source)
            settle()
            wizard.map_sheet()
            wizard.confirm.setChecked(True)
            wizard.validate()
            settle()
            assert wizard.commit_button.isEnabled(), str(wizard.record.payload)
            wizard.grab().save(str(output / "import-preview.png"))
            wizard.commit()
            settle()
            assert len(widget.api.records("observation")) == 8
            widget.as_of.setText("2026-10-07T12:00:00Z")
            widget.evaluate()
            settle()
            r = widget.record
            assert r.kind == "monitor:run", window.statusBar().currentMessage()
            assert r.payload["result"]["differences"][-1]["value"] == 0.007
            widget.tabs.setCurrentIndex(3)
            window.pages["monitoring"].tabs.widget(0).ensureWidgetVisible(widget.chart)
            app.processEvents()
            window.grab().save(str(output / "monitoring-workspace.png"))
            formats = []
            for format in ("pdf", "csv", "xlsx", "png", "svg"):
                widget.tools.format.setCurrentText(format)
                widget.tools.generate_report()
                settle()
                report = widget.tools.report
                assert report.manifest.format == format, window.statusBar().currentMessage()
                session.export_report(report, output / ("SYN-monitoring." + format))
                formats.append(format)
                if format == "pdf":
                    doc = QPdfDocument()
                    doc.load(str(report.artifact_path))
                    assert doc.pageCount() > 0
                    evidence["pdf_pages"] = doc.pageCount()
                    doc.close()

                    def close_preview():
                        for item in app.topLevelWidgets():
                            if isinstance(item, QDialog) and item.isVisible():
                                item.accept()

                    QTimer.singleShot(150, close_preview)
                    preview_artifact(report, session, window)
            chooser = QFileDialog.getSaveFileName
            try:
                QFileDialog.getSaveFileName = lambda *a, **k: (str(output / "native-save.svg"), "")
                widget.tools.save_report()
                settle()
                assert (output / "native-save.svg").is_file()
                QFileDialog.getSaveFileName = lambda *a, **k: ("", "")
                widget.tools.save_report()
            finally:
                QFileDialog.getSaveFileName = chooser
            event = widget.api.get(widget.event.currentData(), "event")
            widget.response.setPlainText(
                '{"reason":"SYN acknowledged", "disposition":"", '
                '"author":"SYN proof operator", "attachment_ids":[]}'
            )
            widget.respond()
            settle()
            assert widget.api.get(event.key, "event").payload["status"] == "acknowledged"
            widget.timer.stop()
            archive = output / "SYN-monitoring.ngfpack"
            session.backup(archive)
            restored = gateway.open(
                gateway.restore(
                    archive, output / ("restored-" + uuid4().hex[:8] + ".ngfproj"), "SYN proof"
                ),
                "SYN proof",
            )
            assert restored.monitoring().get(r.key, "run").payload == r.payload
            assert restored.monitoring().get(event.key, "event").payload["status"] == "acknowledged"
            restored.close()
            root = session.root
            session.close()
            session = None
            reopened = gateway.open(root, "SYN proof")
            assert reopened.monitoring().get(r.key, "run").payload == r.payload
            reopened.close()
            evidence.update(
                status="passed",
                original_readings=8,
                import_confirmed=True,
                difference_m=0.007,
                acknowledgement_not_closure=True,
                report_formats=formats,
                native_save_as_action=True,
                chooser_automated=True,
                pdf_preview=True,
                restart=True,
                backup_restore=True,
            )
        except Exception as error:
            evidence.update(status="failed", error=type(error).__name__ + ": " + str(error))
        finally:
            if session:
                session.close()
            window.pending.clear()
            window.dirty = False
            window.session = None
            window.close()
            (output / "monitoring-proof.json").write_text(
                json.dumps(evidence, indent=2), encoding="utf-8"
            )
            app.quit()

    window.show()
    QTimer.singleShot(0, exercise)
    app.exec()
    return 0 if evidence["status"] == "passed" else 1
