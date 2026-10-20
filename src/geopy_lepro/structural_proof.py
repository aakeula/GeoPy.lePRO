"""Development-host synthetic GUI/frozen qualification, never engineering acceptance."""

import json
import sys
import time
from pathlib import Path
from uuid import uuid4


def run(output: Path):
    from PySide6.QtCore import QTimer
    from PySide6.QtPdf import QPdfDocument
    from PySide6.QtWidgets import QDialog

    from geopy_lepro import __version__
    from geopy_lepro.infrastructure.persistence.projects import LocalProjectGateway
    from geopy_lepro.infrastructure.reporting import create_report_service
    from geopy_lepro.presentation.desktop.app import create_application
    from geopy_lepro.presentation.desktop.durable_shell import DurableShellWindow
    from geopy_lepro.presentation.desktop.investigation_widgets import preview_artifact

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
        engineering_acceptance="PENDING",
        clean_machine="NOT PERFORMED",
        status="running",
    )
    session = None

    def settle():
        until = time.monotonic() + 120
        while window.io_worker is not None:
            app.processEvents()
            time.sleep(0.01)
            if time.monotonic() > until:
                raise TimeoutError("Desktop task exceeded120seconds")
        app.processEvents()

    def exercise():
        nonlocal session
        try:
            session = gateway.create(
                output / ("SYN-structural-" + uuid4().hex[:8] + ".ngfproj"),
                dict(name="SYNTHETIC generic section demonstration", code="SYN11D", synthetic=True),
                "Synthetic proof operator",
            )
            window.attach_session(session)
            window.navigate("design")
            page = window.pages["design"]
            page.tabs.setCurrentIndex(3)
            widget = page.structural_workflow
            widget.demo()
            settle()
            assert len(json.loads(widget.editor.toPlainText())["bars"]) == 4
            widget.save_basis()
            settle()
            widget.verify()
            settle()
            status = json.loads(widget.details.toPlainText())
            assert status["status"]["software_verification"] == "passed", (
                window.statusBar().currentMessage()
            )
            assert status["status"]["independent_review"] == "pending"
            assert not status["status"]["reviewed_use"]
            evidence["numerical_validation"] = status
            widget.save()
            settle()
            assert widget.record, window.statusBar().currentMessage()
            value = widget.record.payload
            variant = json.loads(json.dumps(value))
            variant["settings"]["edge_subdivisions"] *= 2
            variant["name"] = "SYNTHETIC refined boundary sampling"
            widget.sensitivity.setPlainText(
                json.dumps([dict(label="Refined boundary", model=variant)])
            )
            widget.run()
            settle()
            activity = next(
                a for a in session.activities() if a.activity_id == widget.last_activity
            )
            assert activity.execution_status.value == "succeeded", activity.snapshot.payload
            assert widget.plots.count() == 4
            window.grab().save(str(output / "desktop-structural.png"))
            widget.plots.grab().save(str(output / "desktop-structural-plots.png"))
            evidence["result"] = activity.snapshot.payload["details"]["result"]
            evidence["artifacts"] = []
            pdf = None
            for fmt in ("pdf", "csv", "xlsx", "png", "svg", "zip"):
                report = session.generate_activity_report(activity.activity_id, format=fmt)
                path = session.export_report(report, output / ("SYN-structural." + fmt))
                evidence["artifacts"].append(
                    dict(format=fmt, path=str(path), sha256=report.manifest.artifact_sha256)
                )
                if fmt == "pdf":
                    pdf = report
            document = QPdfDocument()
            assert document.load(str(pdf.artifact_path)) == QPdfDocument.Error.None_
            evidence["pdf_pages"] = document.pageCount()
            document.render(0, document.pagePointSize(0).toSize() * 2).save(
                str(output / "pdf-first-page.png")
            )
            document.close()

            def close_preview():
                for top in app.topLevelWidgets():
                    if isinstance(top, QDialog):
                        top.accept()

            QTimer.singleShot(150, close_preview)
            preview_artifact(pdf, session, window)
            widget.notes.setPlainText(
                "SYNTHETIC review submission; genuine reviewer/evidence pending"
            )
            widget.review()
            settle()
            review = next(r for r in session.list_records() if r.kind == "structural:comparison")
            evidence["review_submission"] = review.key
            dossier = session.validation_reviews().dossier("Synthetic proof operator")
            validation_activity = next(
                a for a in session.activities() if dossier.record_id in a.entity_ids
            )
            session.generate_activity_report(validation_activity.activity_id)
            backup = session.backup(output / "SYN-structural.ngfpack")
            restored_path = gateway.restore(
                backup, output / ("Restored-" + uuid4().hex[:8] + ".ngfproj"), "SYN proof"
            )
            restored = gateway.open(restored_path, "SYN proof")
            try:
                assert restored.read_record(widget.record.key).payload == widget.record.payload
                assert restored.read_record(review.key).payload == review.payload
                assert (
                    restored.validation_reviews().status(status["package_key"])[
                        "independent_review"
                    ]
                    == "pending"
                )
            finally:
                restored.close()
            root, key = session.root, widget.record.key
            session.close()
            session = None
            reopened = gateway.open(root, "SYN proof")
            assert reopened.read_record(key)
            reopened.close()
            evidence.update(
                status="passed",
                native_editor=True,
                native_charts=3,
                section_drawing=True,
                pdf_preview=True,
                backup_restore=True,
                reopen=True,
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
            (output / "structural-proof.json").write_text(
                json.dumps(evidence, indent=2), encoding="utf-8"
            )
            app.quit()

    window.show()
    QTimer.singleShot(0, exercise)
    app.exec()
    return 0 if evidence["status"] == "passed" else 1
