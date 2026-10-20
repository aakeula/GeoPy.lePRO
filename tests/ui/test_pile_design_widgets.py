"""Complete native design journey with real asynchronous application/worker ports."""

import time

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QDialog, QFileDialog, QMessageBox

from geopy_lepro.infrastructure.persistence.projects import LocalProjectGateway
from geopy_lepro.infrastructure.reporting import create_report_service
from geopy_lepro.presentation.desktop.app import create_application
from geopy_lepro.presentation.desktop.durable_shell import DurableShellWindow
from geopy_lepro.presentation.desktop.investigation_widgets import preview_artifact


def settle(window, timeout=45):
    app = create_application([])
    until = time.monotonic() + timeout
    while window.io_worker is not None:
        app.processEvents()
        if time.monotonic() > until:
            raise AssertionError("Design UI task timed out")
        time.sleep(0.01)
    app.processEvents()


def test_native_design_inputs_jobs_results_and_report_actions(tmp_path, monkeypatch):
    app = create_application([])
    reporting = create_report_service()
    gateway = LocalProjectGateway(tmp_path / "settings", reporting)
    session = gateway.create(
        tmp_path / "UI.ngfproj",
        {"name": "SYNTHETIC UI pile", "code": "SYN-P6", "synthetic": True},
        "Tester",
    )
    window = DurableShellWindow(reporting, tmp_path / "diagnostics", lambda _: None, gateway)
    original_task = window._task
    window._task = lambda function, success=None, quiet=False: original_task(
        function, success, quiet=True
    )
    window.attach_session(session)
    window.show()
    try:
        window.navigate("design")
        design = window.pages["design"].workflow
        design.demo_button.click()
        settle(window)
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
            ground.review_reason.setText("SYNTHETIC local review only")
            ground.review()
            settle(window)
        assert ground.model_record.review == "approved"
        ground.load_water()
        ground.save_water()
        settle(window)
        for target, who in (
            ("submitted", "Author"),
            ("checked", "Checker"),
            ("approved", "Approver"),
        ):
            ground.review_entity.setCurrentIndex(1)
            ground.review_target.setCurrentText(target)
            ground.reviewer.setText(who)
            ground.review()
            settle(window)
        assert ground.water_record.review == "approved"
        window.navigate("design")
        design.demo_design_button.click()
        design.save_button.click()
        settle(window)
        assert design.record and not design.record.payload["findings"], design.status.text()
        ticks = []
        timer = QTimer()
        timer.setInterval(10)
        timer.timeout.connect(lambda: ticks.append(1) if window.io_worker is not None else None)
        timer.start()
        design.run_button.click()
        settle(window)
        timer.stop()
        assert ticks  # timer dispatched while the job was active; no minimum job duration
        assert design.results.rowCount() == 1, design.status.text()
        assert abs(float(design.results.item(0, 5).text()) - 334.800749509145) < 1e-7
        assert "INCOMPLETE" in design.summary.text()
        for fmt in ("pdf", "csv", "xlsx", "png", "svg"):
            tools = design.reports
            tools.format.setCurrentText(fmt)
            tools.generate.click()
            settle(window)
            assert tools.report and tools.report.manifest.format == fmt, (
                window.statusBar().currentMessage()
            )
            destination = tmp_path / ("native-result." + fmt)
            monkeypatch.setattr(
                QFileDialog, "getSaveFileName", lambda *a, p=destination, **kw: (str(p), "")
            )
            tools.save.click()
            settle(window)
            assert destination.exists(), (window.statusBar().currentMessage(), tools.status.text())
            closer = QTimer()
            closer.setInterval(100)
            closer.timeout.connect(
                lambda: [w.accept() for w in app.topLevelWidgets() if isinstance(w, QDialog)]
            )
            closer.start()
            try:
                preview_artifact(tools.report, session, window)
            finally:
                closer.stop()
        design.compare_button.click()
        settle(window)
        assert design.results.rowCount() == 6, design.status.text()
        previous = design.last_activity
        design.geometry["length"].setText("10")
        design.run_button.click()
        assert design.last_activity == previous and "Unsaved" in design.status.text()
        # Exercise the existing-destination decision instead of waiting on a modal dialog.
        monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.Yes)
        # Save the registered report, not the mutable form.
        design.reports.save.click()
        settle(window)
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
