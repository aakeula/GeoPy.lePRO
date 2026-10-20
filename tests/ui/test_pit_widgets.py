"""Native PIT import/process/review/report flow using real application ports."""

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
    until = time.monotonic() + 90
    while window.io_worker is not None:
        app.processEvents()
        time.sleep(0.01)
        assert time.monotonic() < until
    app.processEvents()


def test_native_pit_file_mapping_processing_review_and_reports(tmp_path, monkeypatch):
    app = create_application([])
    reporting = create_report_service()
    gateway = LocalProjectGateway(tmp_path / "settings", reporting)
    session = gateway.create(
        tmp_path / "UI.ngfproj",
        dict(name="SYNTHETIC PIT UI", code="SYN11B", synthetic=True),
        "Tester",
    )
    window = DurableShellWindow(reporting, tmp_path / "diagnostics", lambda _: None, gateway)
    task = window._task
    window._task = lambda function, success=None, quiet=False: task(function, success, quiet=True)
    window.attach_session(session)
    window.show()
    try:
        window.navigate("testing")
        page = window.pages["testing"]
        page.tabs.setCurrentIndex(1)
        widget = page.pit_workflow
        widget.prepare_demo()
        settle(window)
        widget.demo_setup()
        widget.save_setup()
        settle(window)
        assert widget.setup_record, window.statusBar().currentMessage()
        source = session.root / "recovery" / "SYN-PIT-signals.csv"
        monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *a, **kw: (str(source), ""))
        widget.choose_file()
        settle(window)
        widget.validate_import()
        settle(window)
        assert widget.import_record.payload["ready"], widget.import_preview.toPlainText()
        widget.commit()
        settle(window)
        widget.demo_profile()
        widget.save_profile()
        settle(window)
        widget.process()
        settle(window)
        assert widget.plots.count() == 5, window.statusBar().currentMessage()
        assert "succeeded" in widget.status.text()
        assert "filter_boundary_uncertainty" in widget.quality_details.toPlainText()
        widget.impact_view.setCurrentIndex(1)
        app.processEvents()
        assert widget.plots.count() == 4
        widget.interpretation_editor.setPlainText(
            json.dumps(
                dict(
                    notes="SYN unknown candidate",
                    recommendations="Specialist investigation",
                    limitations="Not field validation",
                    length_assessment="inconclusive",
                    evidence_keys=[widget.setup_record.payload["installation_key"]],
                )
            )
        )
        widget.save_interpretation()
        settle(window)
        for target, who in (("submitted", "SYN Author"), ("checked", "SYN Specialist")):
            widget.review_target.setCurrentText(target)
            widget.reviewer.setText(who)
            widget.role.setText("SYN role")
            widget.reason.setText("SYNTHETIC local review only")
            widget.review()
            settle(window)
        assert widget.interpretation_record.review == "checked"
        for fmt in ("pdf", "csv", "xlsx", "png", "svg"):
            widget.tools.format.setCurrentText(fmt)
            widget.tools.generate.click()
            settle(window)
            assert widget.tools.report, window.statusBar().currentMessage()
            destination = tmp_path / ("PIT-native." + fmt)
            monkeypatch.setattr(
                QFileDialog, "getSaveFileName", lambda *a, p=destination, **kw: (str(p), "")
            )
            widget.tools.save.click()
            settle(window)
            assert destination.exists()
        report = session.generate_activity_report(widget.last_activity, format="pdf")

        def close_preview():
            for top in app.topLevelWidgets():
                if isinstance(top, QDialog):
                    top.accept()

        QTimer.singleShot(100, close_preview)
        preview_artifact(report, session, widget)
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
