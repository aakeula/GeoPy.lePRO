"""Composition-root synthetic desktop proof, creating only its own output project."""

import json
import sys
import time
import traceback
from pathlib import Path
from uuid import uuid4

from geopy_lepro import PRODUCT_NAME, __version__


def run(output: Path):
    from PySide6.QtCore import QTimer
    from PySide6.QtGui import QColor, QImage, QPainter
    from PySide6.QtPdf import QPdfDocument
    from PySide6.QtWidgets import QDialog, QFileDialog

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
    task = window._task
    window._task = lambda fn, success=None, quiet=False: task(fn, success, quiet=True)
    evidence = dict(
        version=__version__,
        frozen=bool(getattr(sys, "frozen", False)),
        status="running",
        independent_engineering_acceptance="PENDING",
        clean_machine_test="NOT PERFORMED",
        acceptance="No automatic construction acceptance",
        artifacts=[],
        captures=[],
    )
    session = None

    def settle():
        until = time.monotonic() + 60
        while window.io_worker is not None:
            app.processEvents()
            if time.monotonic() > until:
                raise TimeoutError("Construction desktop task exceeded 60 seconds")
            time.sleep(0.01)
        app.processEvents()

    def capture(name):
        app.processEvents()
        assert window.grab().save(str(output / name))
        evidence["captures"].append(name)

    def exercise():
        nonlocal session
        try:
            root = output / f"SYN-P7-{uuid4().hex[:8]}.ngfproj"
            session = gateway.create(
                root,
                dict(name="SYNTHETIC construction and quantities", code="SYN-P7", synthetic=True),
                "Proof operator",
            )
            window.attach_session(session)
            window.navigate("construction")
            workspace = window.pages["construction"].workflow
            workspace.demo_button.click()
            workspace.save_button.click()
            settle()
            assert workspace.record and not workspace.record.payload["findings"], (
                workspace.status.text()
            )
            installation = workspace.record
            ticket_path = output / "SYN-original-ticket.txt"
            ticket_path.write_text(
                "SYNTHETIC ticket delivered10 rejected1 returned0.5 unplaced0.5; no site record",
                encoding="utf-8",
            )
            workspace.synthetic_ticket()
            original_open = QFileDialog.getOpenFileName
            QFileDialog.getOpenFileName = lambda *a, **k: (str(ticket_path), "")
            try:
                workspace.attach()
                settle()
            finally:
                QFileDialog.getOpenFileName = original_open
            workspace.save_button.click()
            settle()
            assert workspace.record and workspace.record.kind == "construction:ticket", (
                workspace.status.text()
            )
            assert workspace.records.width() >= 120, "Saved register selector collapsed"
            evidence["register_selector_width"] = workspace.records.width()
            ticket = workspace.record
            assert not ticket.payload["findings"], ticket.payload["findings"]
            window.resize(1440, 900)
            capture("construction-tickets-1440.png")
            workspace.run_button.click()
            settle()
            activity = next(
                a for a in session.activities() if a.activity_id == workspace.last_activity
            )
            result = activity.snapshot.payload["details"]["result"]
            assert result["comparison"], result
            assert abs(result["volumes"]["theoretical_m3"] - 8.053981633974483) < 1e-9
            assert result["volumes"]["placed_m3"] == 8
            assert not result["curve"]
            assert workspace.reconciliation.rowCount() > 5
            evidence["volumes"] = result["volumes"]
            evidence["comparison"] = result["comparison"]
            sha = activity.snapshot.sha256
            for fmt in ("pdf", "csv", "xlsx", "png", "svg"):
                tools = workspace.reports
                tools.format.setCurrentText(fmt)
                tools.generate.click()
                settle()
                assert tools.report and tools.report.manifest.format == fmt, tools.status.text()
                destination = output / ("construction-result." + fmt)
                original_save = QFileDialog.getSaveFileName
                QFileDialog.getSaveFileName = lambda *a, p=destination, **k: (str(p), "")
                try:
                    tools.save.click()
                    settle()
                finally:
                    QFileDialog.getSaveFileName = original_save
                assert destination.exists(), tools.status.text()
                evidence["artifacts"].append(
                    dict(
                        format=fmt,
                        report_id=str(tools.report.manifest.report_id),
                        sha256=tools.report.manifest.artifact_sha256,
                    )
                )
                closer = QTimer()
                closer.setInterval(150)
                closer.timeout.connect(
                    lambda: [w.accept() for w in app.topLevelWidgets() if isinstance(w, QDialog)]
                )
                closer.start()
                try:
                    preview_artifact(tools.report, session, window)
                finally:
                    closer.stop()
            doc = QPdfDocument()
            assert doc.load(str(output / "construction-result.pdf")) == QPdfDocument.Error.None_
            evidence["pdf_pages"] = doc.pageCount()
            for page, name in (
                (0, "construction-pdf-first.png"),
                (doc.pageCount() - 1, "construction-pdf-last.png"),
            ):
                source = doc.render(page, doc.pagePointSize(page).toSize() * 2)
                image = QImage(source.size(), QImage.Format.Format_RGB32)
                image.fill(QColor("white"))
                painter = QPainter(image)
                painter.drawImage(0, 0, source)
                painter.end()
                assert image.save(str(output / name))
            # Exercise inspection entry and its report through the form.
            workspace.new()
            workspace.kind.setCurrentText("metadata")
            workspace.fields["metadata"]["requirements_reference"].setText(
                "SYN project inspection requirements"
            )
            workspace.save_button.click()
            workspace.new()
            workspace.kind.setCurrentText("evidence")
            workspace.parent_installation.setCurrentIndex(
                workspace.parent_installation.findData(installation.key)
            )
            for key, value in dict(
                observed_date="2026-10-19",
                description="SYN base inspection evidence",
                requirements_reference="SYN project inspection requirements",
            ).items():
                workspace.fields["evidence"][key].setText(value)
            workspace.attachments.setText(",".join(ticket.payload["attachment_ids"]))
            workspace.save_button.click()
            settle()
            assert not workspace.record.payload["findings"], workspace.status.text()
            workspace.reports.format.setCurrentText("pdf")
            workspace.reports.generate.click()
            settle()
            assert workspace.reports.report
            for record in (installation, ticket):
                entry = next(
                    a
                    for a in session.activities()
                    if record.record_id in a.entity_ids and a.activity_type.endswith("_saved")
                )
                session.generate_activity_report(entry.activity_id)
            # Supported curve needs explicit readings, never ticket-derived depths.
            configuration = json.loads(workspace.configuration.toPlainText())
            configuration["synchronized"] = True
            configuration["measurements"] = [
                dict(
                    time="2026-10-19T10:00:00+01:00",
                    level=0,
                    unit="m",
                    datum="SYN datum",
                    cumulative_m3=0,
                    source="SYN paired volume/level sheet",
                    measurement_reference="SYN common datum",
                ),
                dict(
                    time="2026-10-19T11:00:00+01:00",
                    level=10,
                    unit="m",
                    datum="SYN datum",
                    cumulative_m3=8,
                    source="SYN paired volume/level sheet",
                    measurement_reference="SYN common datum",
                ),
            ]
            workspace.configuration.setPlainText(json.dumps(configuration))
            workspace.run_button.click()
            settle()
            paired = next(
                a for a in session.activities() if a.activity_id == workspace.last_activity
            )
            assert len(paired.snapshot.payload["details"]["result"]["curve"]) == 2
            plot = session.generate_activity_report(paired.activity_id, format="svg")
            session.export_report(plot, output / "synchronized-points.svg")
            evidence["paired_curve_points"] = 2
            changed = ticket.payload
            changed["returned"] = 1
            changed["allocations"][0]["quantity"] = 7.5
            changed["correction_reason"] = "SYN ticket correction"
            session.construction().save(
                "ticket", changed, "Proof operator", ticket.key, ticket.revision
            )
            old = next(a for a in session.activities() if a.activity_id == activity.activity_id)
            assert old.freshness_status.value == "stale" and old.snapshot.sha256 == sha
            evidence["staleness"] = "passed; previous immutable snapshot preserved"
            backup = session.backup(output / "construction.ngfpack")
            restored = gateway.restore(backup, output / "Restored.ngfproj", "Proof operator")
            copy = gateway.open(restored, "Proof operator")
            try:
                assert copy.construction().records("ticket")[0].revision == 2
            finally:
                copy.close()
            evidence["backup_restore"] = "passed"
            session.close()
            session = gateway.open(root, "Proof operator")
            window.attach_session(session)
            window.navigate("construction")
            assert session.construction().records("ticket")[0].revision == 2
            evidence["reopen"] = "passed"
            for width, height in ((1440, 900), (1280, 720)):
                window.resize(width, height)
                capture(f"construction-reopened-{width}.png")
            window.navigate("reports")
            capture("construction-report-register.png")
            evidence.update(
                status="passed",
                project=str(root),
                native_chooser="adapter substitution; manual interaction unperformed",
            )
        except Exception as error:
            evidence.update(
                status="failed",
                error=f"{type(error).__name__}: {error}",
                traceback=traceback.format_exc(),
                desktop_status=window.statusBar().currentMessage(),
            )
        finally:
            if session:
                session.close()
            window.session = None
            window.pending.clear()
            window.dirty = False
            window.close()
            (output / "construction-test.json").write_text(
                json.dumps(evidence, indent=2), encoding="utf-8"
            )
            app.quit()

    window.show()
    QTimer.singleShot(200, exercise)
    app.exec()
    return 0 if evidence["status"] == "passed" else 1
