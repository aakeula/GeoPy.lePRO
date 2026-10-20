"""Synthetic source/frozen PIT desktop proof, not field or specialist validation."""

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
    task = window._task
    window._task = lambda fn, success=None, quiet=False: task(fn, success, quiet=True)
    evidence = dict(
        version=__version__,
        frozen=bool(getattr(sys, "frozen", False)),
        status="running",
        specialist_validation="PENDING",
        real_field_evidence="NOT PROVIDED",
        clean_windows="NOT PERFORMED",
    )
    session = None

    def settle():
        until = time.monotonic() + 120
        while window.io_worker is not None:
            app.processEvents()
            time.sleep(0.01)
            if time.monotonic() > until:
                raise TimeoutError("PIT desktop task exceeded 120 seconds")
        app.processEvents()

    def exercise():
        nonlocal session
        try:
            session = gateway.create(
                output / ("SYN-11B-" + uuid4().hex[:8] + ".ngfproj"),
                dict(name="SYNTHETIC pulse echo demonstration", code="SYN11B", synthetic=True),
                "SYN proof operator",
            )
            window.attach_session(session)
            window.navigate("testing")
            page = window.pages["testing"]
            page.tabs.setCurrentIndex(1)
            widget = page.pit_workflow
            widget.prepare_demo()
            settle()
            widget.demo_setup()
            widget.save_setup()
            settle()
            if not widget.setup_record:
                raise RuntimeError(window.statusBar().currentMessage())
            source = session.root / "recovery" / "SYN-PIT-signals.csv"
            window._task(
                lambda: session.pit().begin_import(widget.setup_record.key, source, "SYN proof"),
                widget.imported,
            )
            settle()
            widget.validate_import()
            settle()
            if not widget.import_record.payload["ready"]:
                raise RuntimeError(str(widget.import_record.payload["findings"]))
            widget.commit()
            settle()
            widget.demo_profile()
            widget.save_profile()
            settle()
            widget.process()
            settle()
            activity = next(
                a for a in session.activities() if a.activity_id == widget.last_activity
            )
            if activity.execution_status.value != "succeeded":
                raise RuntimeError(str(activity.snapshot.payload))
            evidence["result"] = activity.snapshot.payload["details"]["result"]
            if widget.plots.count() != 5:
                raise RuntimeError("Missing PIT plots")
            widget.tabs.setCurrentIndex(4)
            window.grab().save(str(output / "PIT-desktop.png"))
            evidence["artifacts"] = []
            pdf = None
            for fmt in ("pdf", "csv", "xlsx", "png", "svg", "zip"):
                report = session.generate_activity_report(activity.activity_id, format=fmt)
                path = session.export_report(report, output / ("SYN-PIT." + fmt))
                evidence["artifacts"].append(
                    dict(format=fmt, path=str(path), sha256=report.manifest.artifact_sha256)
                )
                if fmt == "pdf":
                    pdf = report
            document = QPdfDocument()
            error = document.load(str(pdf.artifact_path))
            if error != QPdfDocument.Error.None_:
                raise RuntimeError("PIT PDF load failed")
            evidence["pdf_pages"] = document.pageCount()
            document.close()

            def close_preview():
                for top in app.topLevelWidgets():
                    if isinstance(top, QDialog):
                        top.accept()

            QTimer.singleShot(150, close_preview)
            preview_artifact(pdf, session, window)
            widget.interpretation_editor.setPlainText(
                json.dumps(
                    dict(
                        notes="SYN unknown candidate only",
                        recommendations="Qualified specialist and field review",
                        limitations="Synthetic only; no toe/capacity/acceptance",
                        length_assessment="inconclusive",
                        evidence_keys=[widget.setup_record.payload["installation_key"]],
                    )
                )
            )
            widget.save_interpretation()
            settle()
            for target, who in (("submitted", "SYN Author"), ("checked", "SYN Specialist")):
                widget.review_target.setCurrentText(target)
                widget.reviewer.setText(who)
                widget.role.setText("SYN demonstration role; not credentials")
                widget.reason.setText("Simulated local review, not specialist validation")
                widget.review()
                settle()
            if widget.interpretation_record.review != "checked":
                raise RuntimeError("Review not recorded")
            backup = session.backup(output / "SYN-PIT.ngfpack")
            restored = gateway.open(
                gateway.restore(
                    backup, output / ("Restored-" + uuid4().hex[:8] + ".ngfproj"), "SYN proof"
                ),
                "SYN proof",
            )
            assert restored.read_record(widget.interpretation_record.key).review == "checked"
            restored.close()
            source_root = session.root
            session.close()
            session = None
            reopened = gateway.open(source_root, "SYN proof")
            assert reopened.pit().records("raw")
            reopened.close()
            evidence.update(
                status="passed",
                native_import=True,
                native_plots=5,
                pdf_preview=True,
                specialist_workflow="simulated local review only",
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
            (output / "pit-proof.json").write_text(json.dumps(evidence, indent=2), encoding="utf-8")
            app.quit()

    window.show()
    QTimer.singleShot(0, exercise)
    app.exec()
    return 0 if evidence["status"] == "passed" else 1
