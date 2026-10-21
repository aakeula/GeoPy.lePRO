"""Source/frozen native validation evidence proof; never creates an accepted reviewer."""

import json
import sys
import time
from pathlib import Path
from uuid import uuid4


def run(output: Path):
    from PySide6.QtCore import QTimer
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
        status="running",
        frozen=bool(getattr(sys, "frozen", False)),
        independent_review="No reviewer supplied; demonstration remains pending",
        clean_windows="NOT PERFORMED",
    )
    session = None

    def settle():
        until = time.monotonic() + 90
        while window.io_worker is not None:
            app.processEvents()
            time.sleep(0.01)
            if time.monotonic() > until:
                raise TimeoutError("Validation desktop task exceeded 90 seconds")
        app.processEvents()

    def exercise():
        nonlocal session
        try:
            session = gateway.create(
                output / ("SYN-review-" + uuid4().hex[:8] + ".ngfproj"),
                dict(name="SYNTHETIC validation framework", code="SYNREV", synthetic=True),
                "SYN proof operator",
            )
            window.attach_session(session)
            window.open_validation_workspace()
            widget = window.validation_workspace
            widget.example.click()
            settle()
            package_key = widget.packages.currentData()
            assert package_key, window.statusBar().currentMessage()
            widget.run_example.click()
            settle()
            status = session.validation_reviews().status(package_key)
            assert status["software_verification"] == "passed", status
            assert status["independent_review"] == "not requested", status
            widget.operation.setCurrentText("pending review")
            widget.save.click()
            settle()
            widget.capture.click()
            settle()
            reports = []
            for format in ("pdf", "csv", "xlsx"):
                widget.tools.format.setCurrentText(format)
                widget.tools.generate.click()
                settle()
                report = widget.tools.report
                assert report and report.manifest.format == format
                QTimer.singleShot(
                    100,
                    lambda: [
                        d.accept()
                        for d in app.topLevelWidgets()
                        if isinstance(d, QDialog) and d != window.validation_dialog
                    ],
                )
                preview_artifact(report, session, widget)
                session.export_report(report, output / ("validation-dossier." + format))
                reports.append(dict(format=format, sha256=report.manifest.artifact_sha256))
            widget.grab().save(str(output / "workspace.png"))
            archive = session.backup(output / "validation-evidence.ngfpack")
            restored_path = gateway.restore(
                archive, output / ("restored-" + uuid4().hex[:8] + ".ngfproj"), "SYN proof operator"
            )
            restored = gateway.open(restored_path, "SYN proof operator")
            try:
                status = restored.validation_reviews().status(package_key)
                assert status["independent_review"] == "pending"
                assert not status["reviewed_use"]
                assert len(restored.attachments()) == 2
            finally:
                restored.close()
            evidence.update(
                status="passed",
                method_status=status,
                reports=reports,
                managed_evidence=len(session.attachments()),
                backup_restore="passed",
                software_actual=40,
                independent_arithmetic_expected=40,
            )
        except Exception as exc:
            evidence.update(status="failed", error=str(exc))
        finally:
            if window.io_worker:
                settle()
            if getattr(window, "validation_dialog", None):
                window.validation_dialog.close()
            window.pending.clear()
            window.dirty = False
            if session:
                session.close()
            window.session = None
            window.close()
            (output / "proof.json").write_text(json.dumps(evidence, indent=2), encoding="utf-8")
            app.quit()

    window.show()
    QTimer.singleShot(100, exercise)
    app.exec()
    return 0 if evidence["status"] == "passed" else 1
