"""Development-host synthetic desktop/frozen proof, never engineering acceptance."""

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
    from geopy_lepro.application.investigation.demo import synthetic_model, synthetic_water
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
        until = time.monotonic() + 90
        while window.io_worker is not None:
            app.processEvents()
            time.sleep(0.01)
            if time.monotonic() > until:
                raise TimeoutError("Desktop task exceeded 90 seconds")
        app.processEvents()

    def exercise():
        nonlocal session
        try:
            session = gateway.create(
                output / ("SYN-11A-" + uuid4().hex[:8] + ".ngfproj"),
                dict(
                    name="SYNTHETIC axial load-transfer demonstration",
                    code="SYN11A",
                    synthetic=True,
                ),
                "Synthetic proof operator",
            )
            sources = session.seed_investigation_demo("Synthetic proof operator")
            api = session.investigation()

            def approve(record):
                for state, who in (
                    ("submitted", "SYN Author"),
                    ("checked", "SYN Checker"),
                    ("approved", "SYN Approver"),
                ):
                    record = api.review(
                        record.key,
                        record.revision,
                        state,
                        who,
                        "Simulated local review for SYNTHETIC numerical demonstration; "
                        "not engineering acceptance",
                    )
                return record

            model = approve(
                api.save_model(None, synthetic_model(sources["model_evidence"]), 0, "SYN Author")
            )
            approve(
                api.save_water(
                    None, synthetic_water(model.key, sources["water_evidence"]), 0, "SYN Author"
                )
            )
            window.attach_session(session)
            window.navigate("design")
            page = window.pages["design"]
            page.tabs.setCurrentIndex(1)
            widget = page.settlement_workflow
            widget.demo()
            widget.save()
            settle()
            if not widget.record:
                raise RuntimeError(window.statusBar().currentMessage())
            value = widget.record.payload
            widget.sensitivity.setPlainText(
                json.dumps(
                    [["Half mesh", dict(value["settings"], mesh_m=0.125), value["loads_kN"]]]
                )
            )
            widget.run()
            settle()
            activity = next(
                a for a in session.activities() if a.activity_id == widget.last_activity
            )
            if activity.execution_status.value != "succeeded":
                raise RuntimeError(str(activity.snapshot.payload))
            if widget.plots.count() != 6:
                raise RuntimeError("Missing response plots")
            window.grab().save(str(output / "desktop-axial.png"))
            evidence["result"] = activity.snapshot.payload["details"]["result"]
            evidence["artifacts"] = []
            pdf = None
            for fmt in ("pdf", "csv", "xlsx", "png", "svg", "zip"):
                report = session.generate_activity_report(activity.activity_id, format=fmt)
                path = session.export_report(report, output / ("SYN-axial." + fmt))
                evidence["artifacts"].append(
                    dict(format=fmt, path=str(path), sha256=report.manifest.artifact_sha256)
                )
                if fmt == "pdf":
                    pdf = report
            document = QPdfDocument()
            error = document.load(str(pdf.artifact_path))
            if error != QPdfDocument.Error.None_:
                raise RuntimeError("PDF preview load failed")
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
            backup = session.backup(output / "SYN-axial.ngfpack")
            restored_path = gateway.restore(
                backup, output / ("Restored-" + uuid4().hex[:8] + ".ngfproj"), "SYN proof"
            )
            restored = gateway.open(restored_path, "SYN proof")
            assert restored.read_record(widget.record.key).payload == widget.record.payload
            restored.close()
            root = session.root
            key = widget.record.key
            session.close()
            session = None
            reopened = gateway.open(root, "SYN proof")
            assert reopened.read_record(key)
            reopened.close()
            evidence.update(
                status="passed",
                native_editor=True,
                native_charts=6,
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
            (output / "settlement-proof.json").write_text(
                json.dumps(evidence, indent=2), encoding="utf-8"
            )
            app.quit()

    window.show()
    QTimer.singleShot(0, exercise)
    app.exec()
    return 0 if evidence["status"] == "passed" else 1
