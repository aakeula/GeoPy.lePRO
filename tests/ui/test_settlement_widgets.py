"""Native experimental editor, asynchronous job, charts and native report save/preview."""

import time

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QDialog, QFileDialog

from geopy_lepro.application.investigation.demo import synthetic_model, synthetic_water
from geopy_lepro.infrastructure.persistence.projects import LocalProjectGateway
from geopy_lepro.infrastructure.reporting import create_report_service
from geopy_lepro.presentation.desktop.app import create_application
from geopy_lepro.presentation.desktop.durable_shell import DurableShellWindow
from geopy_lepro.presentation.desktop.investigation_widgets import preview_artifact


def settle(window):
    app = QApplication.instance()
    until = time.monotonic() + 45
    while window.io_worker is not None:
        app.processEvents()
        time.sleep(0.01)
        assert time.monotonic() < until
    app.processEvents()


def test_native_settlement_workflow(tmp_path, monkeypatch):
    app = create_application([])
    reporting = create_report_service()
    gateway = LocalProjectGateway(tmp_path / "settings", reporting)
    session = gateway.create(
        tmp_path / "UI.ngfproj",
        dict(name="SYNTHETIC axial UI", code="SYN11", synthetic=True),
        "Tester",
    )
    evidence = session.seed_investigation_demo("Tester")
    api = session.investigation()

    def approve(record):
        for state, who in (
            ("submitted", "Author"),
            ("checked", "Checker"),
            ("approved", "Approver"),
        ):
            record = api.review(record.key, record.revision, state, who, "SYNTHETIC workflow only")
        return record

    model = approve(api.save_model(None, synthetic_model(evidence["model_evidence"]), 0, "Author"))
    approve(
        api.save_water(None, synthetic_water(model.key, evidence["water_evidence"]), 0, "Author")
    )
    window = DurableShellWindow(reporting, tmp_path / "diagnostics", lambda _: None, gateway)
    task = window._task
    window._task = lambda function, success=None, quiet=False: task(function, success, quiet=True)
    window.attach_session(session)
    window.show()
    try:
        window.navigate("design")
        page = window.pages["design"]
        page.tabs.setCurrentIndex(1)
        widget = page.settlement_workflow
        widget.demo()
        widget.save()
        settle(window)
        assert widget.record, window.statusBar().currentMessage()
        widget.run()
        settle(window)
        assert widget.plots.count() == 6, window.statusBar().currentMessage()
        assert "succeeded" in widget.status.text()
        for fmt in ("pdf", "csv", "xlsx", "png", "svg"):
            widget.tools.format.setCurrentText(fmt)
            widget.tools.generate.click()
            settle(window)
            assert widget.tools.report, window.statusBar().currentMessage()
            destination = tmp_path / ("native-axial." + fmt)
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
        preview_artifact(
            session.generate_activity_report(widget.last_activity, format="pdf"), session, widget
        )
        assert session.list_reports()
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
