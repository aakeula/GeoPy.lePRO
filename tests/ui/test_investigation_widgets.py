"""Native synthetic workflow: form entry, local review, calculations and issued previews."""

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QDialog, QFileDialog

from geopy_lepro.infrastructure.persistence.projects import LocalProjectGateway
from geopy_lepro.infrastructure.reporting import create_report_service
from geopy_lepro.presentation.desktop.app import create_application
from geopy_lepro.presentation.desktop.investigation_widgets import (
    GroundModelWorkspace,
    InvestigationWorkspace,
    preview_artifact,
)


def test_native_investigation_workflow(tmp_path, monkeypatch):
    app = create_application([])
    gateway = LocalProjectGateway(tmp_path / "settings", create_report_service())
    session = gateway.create(
        tmp_path / "UI.ngfproj", {"name": "SYNTHETIC UI", "code": "S5", "synthetic": True}, "Tester"
    )

    def task(fn, success=None):
        result = fn()
        if success:
            success(result)

    ground = GroundModelWorkspace(session, "Author", task, lambda: None)
    investigation = None
    try:
        ground.show()
        ground.demo_button.click()
        app.processEvents()
        ground.save_model()
        assert ground.model_record and not ground.model_record.payload["findings"]
        for target, who in [
            ("submitted", "Author"),
            ("checked", "Checker"),
            ("approved", "Approver"),
        ]:
            ground.review_target.setCurrentText(target)
            ground.reviewer.setText(who)
            ground.review_reason.setText("SYNTHETIC workflow verification only")
            ground.review()
        assert ground.model_record.review == "approved"
        ground.save_water()
        ground.review_entity.setCurrentIndex(1)
        for target, who in [
            ("submitted", "Author"),
            ("checked", "Checker"),
            ("approved", "Approver"),
        ]:
            ground.review_target.setCurrentText(target)
            ground.reviewer.setText(who)
            ground.review()
        assert ground.water_record.review == "approved"
        investigation = InvestigationWorkspace(session, "Tester", task, lambda: None)
        investigation.show()
        app.processEvents()
        investigation.run_stress()
        assert investigation.last_activity
        assert "succeeded" in investigation.result.toPlainText()
        tools = investigation.reports
        for fmt in ("pdf", "csv", "xlsx", "png", "svg"):
            tools.format.setCurrentText(fmt)
            tools.generate.click()
            assert tools.report.manifest.format == fmt
            destination = tmp_path / ("native." + fmt)
            monkeypatch.setattr(
                QFileDialog, "getSaveFileName", lambda *a, p=destination, **k: (str(p), "")
            )
            tools.save.click()
            assert destination.exists()
            QTimer.singleShot(
                100, lambda: [w.accept() for w in app.topLevelWidgets() if isinstance(w, QDialog)]
            )
            preview_artifact(tools.report, session, investigation)
        investigation.example_config()
        investigation.run_spt()
        assert "incomplete" in investigation.result.toPlainText()  # refusal is retained
        investigation.capture_log()
        assert "borehole" in investigation.result.toPlainText()
    finally:
        ground.close()
        if investigation:
            investigation.close()
        session.close()
        app.processEvents()
