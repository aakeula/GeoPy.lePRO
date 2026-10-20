"""Native evidence, pending review, dossier preview and Save As; no invented approvals."""

import json
from pathlib import Path

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QDialog, QFileDialog

from geopy_lepro.infrastructure.persistence.projects import LocalProjectGateway
from geopy_lepro.infrastructure.reporting import create_report_service
from geopy_lepro.presentation.desktop.app import create_application
from geopy_lepro.presentation.desktop.validation_widgets import ValidationWorkspace


def test_workspace_pending_review_and_reports(tmp_path, monkeypatch):
    app = create_application([])
    session = LocalProjectGateway(tmp_path / "settings", create_report_service()).create(
        tmp_path / "UI.ngfproj",
        dict(name="SYNTHETIC REVIEW UI", code="SYN", synthetic=True),
        "Tester",
    )

    def task(fn, success=None):
        result = fn()
        if success:
            success(result)

    widget = ValidationWorkspace(session, "Tester", task, lambda: None)
    widget.resize(1200, 850)
    widget.show()
    try:
        fixture = (
            Path(__file__).resolve().parents[2] / "examples/validation/synthetic_spt_benchmark.json"
        )
        monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *a, **k: (str(fixture), ""))
        widget.attach.click()
        evidence = session.attachments()[-1]["attachment_id"]
        data = json.loads(fixture.read_text(encoding="utf-8"))
        data["evidence_ids"] = [evidence]
        data["benchmarks"][0]["source_evidence_id"] = evidence
        widget.editor.setPlainText(json.dumps(data))
        widget.save.click()
        assert widget.packages.currentData()
        widget.operation.setCurrentText("pending review")
        widget.save.click()
        assert session.validation_reviews().records("review")[-1].payload["reviewer_name"] is None
        widget.capture.click()
        for format in ("pdf", "csv", "xlsx"):
            widget.tools.format.setCurrentText(format)
            widget.tools.generate.click()
            assert widget.tools.report.manifest.format == format
            QTimer.singleShot(
                80, lambda: [w.accept() for w in app.topLevelWidgets() if isinstance(w, QDialog)]
            )
            widget.tools.preview.click()
            target = tmp_path / ("register." + format)
            monkeypatch.setattr(
                QFileDialog, "getSaveFileName", lambda *a, target=target, **k: (str(target), "")
            )
            widget.tools.save.click()
            assert target.exists()
        monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a, **k: ("", ""))
        widget.tools.save.click()
        assert "pending" in widget.details.toPlainText()
        app.processEvents()
    finally:
        widget.close()
        widget.deleteLater()
        app.processEvents()
        session.close()
