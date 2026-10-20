"""Real monitoring widgets, original imports and report Save As actions."""

import csv

from PySide6.QtWidgets import QFileDialog

from geopy_lepro.domain.monitoring import FIELDS
from geopy_lepro.infrastructure.persistence.projects import LocalProjectGateway
from geopy_lepro.infrastructure.reporting import create_report_service
from geopy_lepro.presentation.desktop.app import create_application
from geopy_lepro.presentation.desktop.monitoring_widgets import (
    MonitoringImportWizard,
    MonitoringWorkspace,
)


def test_monitoring_cycle(tmp_path, monkeypatch):
    app = create_application([])
    session = LocalProjectGateway(tmp_path / "settings", create_report_service()).create(
        tmp_path / "SYN.ngfproj",
        dict(name="SYNTHETIC monitoring UI", code="SYN11E", synthetic=True),
        "SYN operator",
    )

    def task(fn, success=None):
        result = fn()
        if success:
            success(result)

    widget = MonitoringWorkspace(session, "SYN operator", task, lambda: None)
    try:
        widget.seed()
        widget.evaluate()
        assert len(widget.api.records("run")) == 1
        p = next(p for p in widget.api.records("point") if p.payload["point_id"] == "SYN-A")
        widget.point.setCurrentIndex(widget.point.findData(p.key))
        for field, value in dict(
            timestamp="2026-10-07T00:00:00Z", reading="112", source="SYN manual source"
        ).items():
            widget.inputs[field].setText(value)
        widget.save_observation()
        assert len(widget.api.records("observation")) == 7
        p = next(p for p in widget.api.records("point") if p.payload["point_id"] == "SYN-B")
        source = tmp_path / "SYN-import.csv"
        with source.open("w", newline="", encoding="utf-8") as stream:
            w = csv.writer(stream)
            w.writerow(FIELDS)
            w.writerow(
                [
                    "SYN-B",
                    p.payload["series_id"],
                    "2026-10-07T00:00:00Z",
                    "25",
                    "mm",
                    "SYN observer",
                    "SYNTHETIC UI import",
                    "good",
                    "SYN ONLY",
                    p.payload["datum"],
                    "",
                ]
            )
        wizard = MonitoringImportWizard(widget)
        wizard.load_file(source)
        wizard.map_sheet()
        wizard.confirm.setChecked(True)
        wizard.validate()
        assert wizard.commit_button.isEnabled()
        wizard.commit()
        assert len(widget.api.records("observation")) == 8
        widget.point_filter.setText("SYN-A")
        widget.structure_filter.setText(session.project_id)
        widget.date_from.setText("2026-10-07")
        widget.date_to.setText("2026-10-07")
        widget.quality_filter.setCurrentText("good")
        assert len(widget.visible) == 1
        assert widget.visible[0].payload["reading"] == "112"
        for field in (
            widget.point_filter,
            widget.structure_filter,
            widget.date_from,
            widget.date_to,
        ):
            field.clear()
        widget.quality_filter.setCurrentText("all")
        widget.as_of.setText("2026-10-07T12:00:00Z")
        widget.evaluate()
        latest = widget.record
        assert latest.payload["result"]["differences"][-1]["value"] == 0.007
        event = widget.api.get(widget.event.currentData(), "event")
        widget.response.setPlainText(
            '{"reason":"SYN acknowledged", "disposition":"", '
            '"author":"SYN operator", "attachment_ids":[]}'
        )
        widget.respond()
        assert widget.api.get(event.key, "event").payload["status"] == "acknowledged"
        widget.last_activity = next(
            a.activity_id for a in session.activities() if latest.record_id in a.entity_ids
        )
        for format in ("pdf", "csv", "xlsx", "png", "svg"):
            widget.tools.format.setCurrentText(format)
            widget.tools.generate.click()
            assert widget.tools.report.manifest.format == format
        path = tmp_path / "saved.svg"
        monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a, **k: (str(path), ""))
        widget.tools.save.click()
        assert path.is_file()
        monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a, **k: ("", ""))
        widget.tools.save.click()
        assert len(session.list_reports()) == 5
        app.processEvents()
    finally:
        widget.timer.stop()
        widget.close()
        session.close()
