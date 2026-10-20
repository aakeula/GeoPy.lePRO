"""Native structural setup, charts, report preview and native Save As integration."""

import json
import time

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QDialog, QFileDialog

from geopy_lepro.infrastructure.persistence.projects import LocalProjectGateway
from geopy_lepro.infrastructure.reporting import create_report_service
from geopy_lepro.presentation.desktop.app import create_application
from geopy_lepro.presentation.desktop.durable_shell import DurableShellWindow
from geopy_lepro.presentation.desktop.investigation_widgets import preview_artifact


def settle(window):
    app = QApplication.instance()
    until = time.monotonic() + 120
    while window.io_worker is not None:
        app.processEvents()
        time.sleep(0.01)
        assert time.monotonic() < until
    app.processEvents()


def test_native_structural_workflow(tmp_path, monkeypatch):
    app = create_application([])
    reporting = create_report_service()
    gateway = LocalProjectGateway(tmp_path / "settings", reporting)
    session = gateway.create(
        tmp_path / "UI.ngfproj",
        dict(name="SYNTHETIC structural UI", code="SYN11D", synthetic=True),
        "Tester",
    )
    window = DurableShellWindow(reporting, tmp_path / "diagnostics", lambda _: None, gateway)
    task = window._task
    window._task = lambda fn, success=None, quiet=False: task(fn, success, quiet=True)
    window.attach_session(session)
    window.show()
    try:
        window.navigate("design")
        page = window.pages["design"]
        page.tabs.setCurrentIndex(3)
        widget = page.structural_workflow
        widget.demo()
        settle(window)
        value = json.loads(widget.editor.toPlainText())
        assert len(value["bars"]) == 4
        widget.fill_bars()
        assert widget.bars.rowCount() == 4
        widget.save()
        settle(window)
        assert widget.record, window.statusBar().currentMessage()
        widget.run()
        settle(window)
        assert "succeeded" in widget.status.text(), window.statusBar().currentMessage()
        assert widget.plots.count() == 4
        assert "residual_N_kN" in widget.details.toPlainText()
        for fmt in ("pdf", "csv", "xlsx", "png", "svg"):
            widget.tools.format.setCurrentText(fmt)
            widget.tools.generate.click()
            settle(window)
            assert widget.tools.report, window.statusBar().currentMessage()
            destination = tmp_path / ("native-structural." + fmt)
            monkeypatch.setattr(
                QFileDialog, "getSaveFileName", lambda *a, p=destination, **kw: (str(p), "")
            )
            widget.tools.save.click()
            settle(window)
            assert destination.exists()

        def close_preview():
            for top in app.topLevelWidgets():
                if isinstance(top, QDialog):
                    top.accept()

        QTimer.singleShot(100, close_preview)
        preview_artifact(session.generate_activity_report(widget.last_activity), session, widget)
        widget.notes.setPlainText("SYNTHETIC pending independent review")
        widget.review()
        settle(window)
        assert (
            "pending"
            in session.read_record(
                next(r.key for r in session.list_records() if r.kind == "structural:comparison")
            ).payload["review_decision"]
        )
    finally:
        if window.io_worker:
            settle(window)
        window.pending.clear()
        window.dirty = False
        session.close()
        window.session = None
        window.close()
        window.deleteLater()
        app.processEvents()
