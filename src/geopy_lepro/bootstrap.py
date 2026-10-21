"""Composition root. Imports remain light so spawned children do not create Qt."""

import argparse
import json
import multiprocessing
import platform
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from geopy_lepro import PRODUCT_NAME, __version__
from geopy_lepro.engineering.diagnostics import run_numerical_probe


def diagnostic_values() -> dict[str, str]:
    probe = run_numerical_probe()
    return {
        "Product": f"{PRODUCT_NAME} {__version__}",
        "Platform": platform.platform(),
        "Python": platform.python_version(),
        "Frozen executable": str(bool(getattr(sys, "frozen", False))),
        **{
            key: value.replace("\u2014", "-")
            if isinstance(value, str)
            else json.dumps(value, ensure_ascii=False)
            for key, value in probe.items()
        },
    }


def run_self_test(output: Path) -> int:
    """Development-host deployment evidence; never substitutes for a clean VM test."""
    output.mkdir(parents=True, exist_ok=True)
    evidence = {
        "product": PRODUCT_NAME,
        "version": __version__,
        "platform": platform.platform(),
        "python": platform.python_version(),
        "frozen": bool(getattr(sys, "frozen", False)),
        "clean_machine_test": "NOT PERFORMED",
    }
    try:
        # Happens before importing Qt; only a serializable synthetic probe crosses spawn.
        with ProcessPoolExecutor(
            max_workers=1, mp_context=multiprocessing.get_context("spawn")
        ) as executor:
            evidence["spawn_probe"] = executor.submit(run_numerical_probe).result(timeout=60)

        from PySide6.QtCore import QTimer, qVersion
        from PySide6.QtGui import QColor, QImage, QPainter
        from PySide6.QtPdf import QPdfDocument

        from geopy_lepro.infrastructure.reporting import create_report_service
        from geopy_lepro.presentation.desktop.app import BootstrapWindow, create_application

        app = create_application([PRODUCT_NAME])
        evidence["qt_version"] = qVersion()
        service = create_report_service()
        root = output / "reports"
        report = service.generate_bootstrap_report(root, diagnostic_values())
        exported = service.export_report(report, output / "bootstrap-diagnostic.pdf")
        document = QPdfDocument()
        error = document.load(str(exported))
        if error != QPdfDocument.Error.None_ or document.pageCount() < 1:
            raise RuntimeError(f"Packaged PDF preview failed: {error}")
        image = document.render(0, document.pagePointSize(0).toSize() * 2)
        page_image = QImage(image.size(), QImage.Format.Format_RGB32)
        page_image.fill(QColor("white"))
        painter = QPainter(page_image)
        painter.drawImage(0, 0, image)
        painter.end()
        if image.isNull() or not page_image.save(str(output / "pdf-preview.png")):
            raise RuntimeError("PDF first-page rendering failed")
        evidence["pdf_pages"] = document.pageCount()
        evidence["report_sha256"] = report.manifest.artifact_sha256
        evidence["registered_reports"] = len(service.list_reports(root))
        window = BootstrapWindow(
            service,
            root,
            lambda cancelled: service.generate_bootstrap_report(
                root, diagnostic_values(), cancelled=cancelled
            ),
        )
        window.show()

        def capture_and_quit():
            if not window.grab().save(str(output / "desktop.png")):
                evidence["screenshot_error"] = "Could not save desktop screenshot"
            app.quit()

        QTimer.singleShot(250, capture_and_quit)
        evidence["qt_event_loop_exit"] = app.exec()
        window.close()
        document.close()
        if evidence["qt_event_loop_exit"] != 0 or "screenshot_error" in evidence:
            raise RuntimeError("Qt event loop or window capture failed")
        evidence["status"] = "passed"
        result = 0
    except Exception as exc:
        evidence["status"] = "failed"
        evidence["error"] = f"{type(exc).__name__}: {exc}"
        result = 1
    (output / "self-test.json").write_text(
        json.dumps(evidence, indent=2, ensure_ascii=True), encoding="utf-8"
    )
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=f"{PRODUCT_NAME} bootstrap desktop")
    parser.add_argument("--self-test", type=Path, metavar="OUTPUT_DIRECTORY")
    parser.add_argument("--monitoring-test", type=Path, metavar="OUTPUT_DIRECTORY")
    parser.add_argument("--shell-test", type=Path, metavar="OUTPUT_DIRECTORY")
    parser.add_argument("--storage-test", type=Path, metavar="OUTPUT_DIRECTORY")
    parser.add_argument("--import-test", type=Path, metavar="OUTPUT_DIRECTORY")
    parser.add_argument("--investigation-test", type=Path, metavar="OUTPUT_DIRECTORY")
    parser.add_argument("--quality-test", type=Path, metavar="OUTPUT_DIRECTORY")
    parser.add_argument("--static-test", type=Path, metavar="OUTPUT_DIRECTORY")
    parser.add_argument("--construction-test", type=Path, metavar="OUTPUT_DIRECTORY")
    parser.add_argument("--pile-test", type=Path, metavar="OUTPUT_DIRECTORY")
    parser.add_argument("--validation-test", type=Path, metavar="OUTPUT_DIRECTORY")
    parser.add_argument("--pit-test", type=Path, metavar="OUTPUT_DIRECTORY")
    parser.add_argument("--group-test", type=Path, metavar="OUTPUT_DIRECTORY")
    parser.add_argument("--structural-test", type=Path, metavar="OUTPUT_DIRECTORY")
    parser.add_argument("--settlement-test", type=Path, metavar="OUTPUT_DIRECTORY")
    parser.add_argument("--release-test", type=Path, metavar="OUTPUT_DIRECTORY")
    args = parser.parse_args()
    if args.monitoring_test:
        from geopy_lepro.monitoring_proof import run

        return run(args.monitoring_test.resolve())
    if args.validation_test:
        from geopy_lepro.validation_proof import run

        return run(args.validation_test.resolve())
    if args.pit_test:
        from geopy_lepro.pit_proof import run

        return run(args.pit_test.resolve())
    if args.structural_test:
        from geopy_lepro.structural_proof import run

        return run(args.structural_test.resolve())
    if args.group_test:
        from geopy_lepro.group_proof import run

        return run(args.group_test.resolve())
    if args.settlement_test:
        from geopy_lepro.settlement_proof import run

        return run(args.settlement_test.resolve())
    if args.release_test:
        from geopy_lepro.release_proof import run

        return run(args.release_test.resolve())
    if args.quality_test:
        from geopy_lepro.quality_proof import run

        return run(args.quality_test.resolve())
    if args.static_test:
        from geopy_lepro.static_test_proof import run

        return run(args.static_test.resolve())
    if args.construction_test:
        from geopy_lepro.construction_proof import run

        return run(args.construction_test.resolve())
    if args.pile_test:
        from geopy_lepro.pile_proof import run

        return run(args.pile_test.resolve())
    if args.investigation_test:
        from geopy_lepro.investigation_proof import run

        return run(args.investigation_test.resolve())
    if args.import_test:
        return run_import_test(args.import_test.resolve())
    if args.storage_test:
        return run_storage_test(args.storage_test.resolve())
    if args.shell_test:
        return run_shell_test(args.shell_test.resolve())
    if args.self_test:
        return run_self_test(args.self_test.resolve())

    from PySide6.QtCore import QStandardPaths

    from geopy_lepro.infrastructure.persistence.projects import LocalProjectGateway
    from geopy_lepro.infrastructure.reporting import create_report_service
    from geopy_lepro.presentation.desktop.app import create_application
    from geopy_lepro.presentation.desktop.durable_shell import DurableShellWindow

    app = create_application([PRODUCT_NAME])
    root = Path(QStandardPaths.writableLocation(QStandardPaths.AppLocalDataLocation))
    root /= "bootstrap_reports"
    service = create_report_service()
    window = DurableShellWindow(
        service,
        root,
        lambda cancelled: service.generate_bootstrap_report(
            root, diagnostic_values(), cancelled=cancelled
        ),
        LocalProjectGateway(root.parent / "settings", service),
    )
    window.show()
    return app.exec()


def run_shell_test(output: Path) -> int:
    """Capture the actual shell at multiple logical sizes; no project writes."""
    from PySide6.QtCore import QTimer

    from geopy_lepro.infrastructure.reporting import create_report_service
    from geopy_lepro.presentation.desktop.app import create_application
    from geopy_lepro.presentation.desktop.shell import ShellWindow

    output.mkdir(parents=True, exist_ok=True)
    app = create_application([PRODUCT_NAME])
    service = create_report_service()
    root = output / "diagnostics"
    window = ShellWindow(
        service,
        root,
        lambda cancelled: service.generate_bootstrap_report(
            root, diagnostic_values(), cancelled=cancelled
        ),
    )
    window.show()
    evidence = {"status": "running", "captures": [], "clean_machine_test": "NOT PERFORMED"}

    def capture():
        try:
            for width, height in ((1440, 900), (1280, 720), (1000, 650)):
                window.resize(width, height)
                window.show_start()
                app.processEvents()
                name = f"start-{width}x{height}.png"
                if not window.grab().save(str(output / name)):
                    raise OSError(f"Could not save {name}")
                window.open_demo()
                for route in window.pages:
                    window.navigate(route)
                    app.processEvents()
                    if window.page_stack.currentWidget() is not window.pages[route]:
                        raise AssertionError(f"Navigation failed: {route}")
                    name = f"{route}-{width}x{height}.png"
                    if not window.grab().save(str(output / name)):
                        raise OSError(f"Could not save {name}")
                    evidence["captures"].append(
                        {
                            "file": name,
                            "requested_size": [width, height],
                            "actual_size": [window.width(), window.height()],
                            "device_pixel_ratio": window.devicePixelRatioF(),
                        }
                    )
            evidence["status"] = "passed"
        except Exception as exc:
            evidence["status"] = "failed"
            evidence["error"] = f"{type(exc).__name__}: {exc}"
        finally:
            (output / "shell-test.json").write_text(
                json.dumps(evidence, indent=2), encoding="utf-8"
            )
            window.close()
            app.quit()

    QTimer.singleShot(200, capture)
    app.exec()
    return 0 if evidence["status"] == "passed" else 1


def run_import_test(output: Path) -> int:
    """Record early startup failure rather than leave a windowed crash dialog."""
    try:
        return _run_import_test(output)
    except Exception as exc:
        evidence = dict(
            version=__version__,
            frozen=bool(getattr(sys, "frozen", False)),
            status="failed",
            error=f"{type(exc).__name__}: {exc}",
        )
        try:
            output.mkdir(parents=True, exist_ok=True)
            (output / "import-test.json").write_text(json.dumps(evidence, indent=2), "utf-8")
        except OSError:
            pass  # Unwritable diagnostic destinations still produce a failed exit.
        return 1


def _run_import_test(output: Path) -> int:
    """Source/frozen development-host proof through the actual import wizard."""
    from uuid import uuid4

    from PySide6.QtCore import QTimer
    from PySide6.QtPdf import QPdfDocument

    from geopy_lepro.infrastructure.persistence.projects import LocalProjectGateway
    from geopy_lepro.infrastructure.reporting import create_report_service
    from geopy_lepro.presentation.desktop.app import create_application
    from geopy_lepro.presentation.desktop.import_records import ImportedRecordsPanel
    from geopy_lepro.presentation.desktop.import_wizard import ImportWizard

    output.mkdir(parents=True, exist_ok=True)
    app = create_application([PRODUCT_NAME])
    gateway = LocalProjectGateway(output / "settings", create_report_service())
    session = gateway.create(
        output / f"Synthetic imports {uuid4().hex[:6]}.ngfproj",
        {"name": "SYNTHETIC import qualification", "code": "SYN-004", "synthetic": True},
        "Synthetic proof operator (unverified)",
    )
    source = session.imports().template("boreholes", output / "Synthetic boreholes.xlsx")
    wizard = ImportWizard(session, "Synthetic proof operator (unverified)")
    wizard.file_path.setText(str(source))
    wizard.show()
    evidence = {
        "version": __version__,
        "status": "running",
        "frozen": bool(getattr(sys, "frozen", False)),
        "clean_machine_test": "NOT PERFORMED",
        "captures": [],
        "artifacts": [],
    }
    phase = 0
    polls = 0

    def capture(name):
        app.processEvents()
        if not wizard.grab().save(str(output / (name + ".png"))):
            raise OSError("Could not capture import wizard")
        evidence["captures"].append(name + ".png")

    def tick():
        nonlocal phase, polls
        try:
            polls += 1
            if polls > 1800:
                raise TimeoutError("Import proof exceeded three minutes")
            if wizard.worker:
                QTimer.singleShot(100, tick)
                return
            if phase == 0:
                capture("01-choose-file")
                wizard.advance()
            elif phase == 1:
                assert wizard.stack.currentIndex() == 1, wizard.status.text()
                wizard.sheet.setCurrentText("Synthetic examples")
                wizard.examples_confirmed.setChecked(True)
                capture("02-dataset-sheet")
                wizard.advance()
            elif phase == 2:
                capture("03-mapping")
                wizard.advance()
                for key, value in {"length_unit": "m", "decimal": ".", "date_order": "ISO"}.items():
                    wizard.options[key].setCurrentText(value)
                wizard.options["coordinate_reference"].setText("Synthetic local grid")
                wizard.options["vertical_datum"].setText("Synthetic benchmark")
                wizard.template_version.setText("geopy-import-1")
                wizard.reference_confirmed.setChecked(True)
                capture("04-units-references")
                wizard.advance()
            elif phase == 3:
                assert wizard.stack.currentIndex() == 4, wizard.status.text()
                capture("05-preview")
                wizard.advance()
            elif phase == 4:
                assert wizard.validation["ready"], wizard.validation
                capture("06-validation")
                wizard.advance()
                wizard.confirm_commit.setChecked(True)
                capture("07-confirm")
                wizard.advance()
            elif phase == 5:
                assert wizard.committed, wizard.status.text()
                capture("08-committed")
                wizard.report_format.setCurrentText("pdf")
                wizard.generate_report()
            elif phase in {6, 7, 8}:
                report = wizard.report
                expected = {6: "pdf", 7: "csv", 8: "xlsx"}[phase]
                assert report.manifest.format == expected
                destination = session.export_report(
                    report, output / ("import-completion." + expected)
                )
                evidence["artifacts"].append(
                    {
                        "format": expected,
                        "sha256": report.manifest.artifact_sha256,
                        "report_id": str(report.manifest.report_id),
                    }
                )
                if expected == "pdf":
                    document = QPdfDocument()
                    assert document.load(str(destination)) == QPdfDocument.Error.None_
                    evidence["pdf_pages"] = document.pageCount()
                    document.close()
                else:
                    assert session.imports().preview_export(report)
                if phase < 8:
                    wizard.report_format.setCurrentText("csv" if phase == 6 else "xlsx")
                    wizard.generate_report()
                else:
                    panel = ImportedRecordsPanel(
                        session, "Proof operator", "investigation", lambda: None
                    )
                    panel.resize(1280, 720)
                    panel.show()
                    app.processEvents()
                    assert panel.table.rowCount() == 1
                    panel.grab().save(str(output / "09-imported-records.png"))
                    panel.close()
                    root = session.root
                    record_id = session.list_imported()[0].record_id
                    archive = session.backup(output / "import.ngfpack")
                    restored = gateway.restore(
                        archive, output / f"Restored {uuid4().hex[:6]}.ngfproj", "Verifier"
                    )
                    copy = gateway.open(restored, "Verifier")
                    try:
                        assert copy.list_imported()[0].record_id == record_id
                        assert len(copy.list_reports()) == 3
                    finally:
                        copy.close()
                    session.close()
                    reopened = gateway.open(root, "Verifier")
                    try:
                        assert reopened.list_imported()[0].record_id == record_id
                    finally:
                        reopened.close()
                    evidence.update(status="passed", reopen="passed", backup_restore="passed")
                    finish()
                    return
            phase += 1
            QTimer.singleShot(100, tick)
        except Exception as exc:
            evidence.update(status="failed", error=f"{type(exc).__name__}: {exc}")
            finish()

    def finish():
        wizard.committed = True  # Proof cleanup must not create a cancelled-import activity.
        wizard.reject()
        session.close()
        (output / "import-test.json").write_text(json.dumps(evidence, indent=2), encoding="utf-8")
        app.quit()

    QTimer.singleShot(200, tick)
    app.exec()
    return 0 if evidence["status"] == "passed" else 1


def run_storage_test(output: Path) -> int:
    "Exercise source/frozen storage, real Qt forms and project PDF preview on this host."
    from uuid import uuid4

    from PySide6.QtCore import QTimer
    from PySide6.QtGui import QColor, QImage, QPainter
    from PySide6.QtPdf import QPdfDocument

    from geopy_lepro.application.projects.contracts import ProjectLocked, StaleRevision
    from geopy_lepro.infrastructure.persistence.projects import LocalProjectGateway
    from geopy_lepro.infrastructure.reporting import create_report_service
    from geopy_lepro.presentation.desktop.app import create_application
    from geopy_lepro.presentation.desktop.durable_shell import DurableShellWindow

    output.mkdir(parents=True, exist_ok=True)
    app = create_application([PRODUCT_NAME])
    service = create_report_service()
    gateway = LocalProjectGateway(output / "settings", service)
    window = DurableShellWindow(
        service,
        output / "diagnostics",
        lambda cancelled: service.generate_bootstrap_report(
            output / "diagnostics", {}, cancelled=cancelled
        ),
        gateway,
    )
    evidence = {
        "status": "running",
        "frozen": bool(getattr(sys, "frozen", False)),
        "version": __version__,
        "clean_machine_test": "NOT PERFORMED",
        "captures": [],
    }
    session = None

    def exercise():
        nonlocal session
        try:
            root = output / f"Synthetic Δ {uuid4().hex[:8]}.ngfproj"
            session = gateway.create(
                root,
                {
                    "name": "Synthetic storage proof",
                    "code": "SYN-003",
                    "synthetic": True,
                    "units": "SI",
                },
                "Deployment proof operator (unverified)",
            )
            window.attach_session(session)
            window.autosave.setChecked(False)
            window.navigate("investigation")
            page = window.pages["investigation"]
            page.quantity.edit.setText("624.25")
            page.notes.setText("SYNTHETIC saved storage proof; not engineering evidence")
            window.mark_dirty()
            records = session.save_many(list(window.pending.values()), window.author)
            record = records[0]
            window.pending.clear()
            window.dirty = False
            evidence["draft_uuid"] = record.record_id
            source = output / "synthetic-original.txt"
            source.write_bytes(b"SYNTHETIC evidence bytes; no engineering interpretation")
            attachment = session.add_attachment(source, window.author)
            evidence["attachment_sha256"] = attachment["sha256"]
            try:
                gateway.open(root, "Second writer")
                raise AssertionError("Duplicate writer was allowed")
            except ProjectLocked:
                evidence["duplicate_writer"] = "refused"
            try:
                session.save_record(record.key, record.kind, {}, 0, "Stale form")
                raise AssertionError("Stale update was allowed")
            except StaleRevision:
                evidence["stale_update"] = "refused"
            activity = next(a for a in session.activities() if record.record_id in a.entity_ids)
            report = session.generate_activity_report(activity.activity_id)
            service.export_report(report, output / "project-activity.pdf")
            evidence["report_id"] = str(report.manifest.report_id)
            document = QPdfDocument()
            error = document.load(str(report.preview_path))
            if error != QPdfDocument.Error.None_ or document.pageCount() < 1:
                raise AssertionError("Project activity PDF preview failed")
            evidence["pdf_pages"] = document.pageCount()
            image = document.render(0, document.pagePointSize(0).toSize() * 2)
            page_image = QImage(image.size(), QImage.Format.Format_RGB32)
            page_image.fill(QColor("white"))
            painter = QPainter(page_image)
            painter.drawImage(0, 0, image)
            painter.end()
            if image.isNull() or not page_image.save(str(output / "project-pdf-preview.png")):
                raise AssertionError("Project PDF preview image failed")
            document.close()
            archive = session.backup(output / "project.ngfpack")
            restored = gateway.restore(
                archive, output / f"Restored {uuid4().hex[:8]}.ngfproj", "Verifier"
            )
            copy = gateway.open(restored, "Verifier")
            try:
                assert copy.read_record(record.key).record_id == record.record_id
                assert (
                    copy.attachment_path(attachment["attachment_id"]).read_bytes()
                    == source.read_bytes()
                )
            finally:
                copy.close()
            evidence["snapshot_restore"] = "passed"
            session.close()
            window.session = None
            session = gateway.open(root, window.author)
            window.attach_session(session)
            window.navigate("investigation")
            assert window.pages["investigation"].quantity.edit.text() == "624.25"
            evidence["reopened_form_value"] = "624.25"
            for width, height in ((1440, 900), (1280, 720), (1000, 650)):
                window.resize(width, height)
                for route in ("project", "investigation", "audit", "reports"):
                    window.navigate(route)
                    app.processEvents()
                    name = f"storage-{route}-{width}x{height}.png"
                    if not window.grab().save(str(output / name)):
                        raise OSError(name)
                    evidence["captures"].append(
                        {
                            "file": name,
                            "size": [window.width(), window.height()],
                            "scale": window.devicePixelRatioF(),
                        }
                    )
            evidence["project_path"] = str(root)
            evidence["status"] = "passed"
        except Exception as exc:
            evidence["status"] = "failed"
            evidence["error"] = f"{type(exc).__name__}: {exc}"
        finally:
            if session:
                session.close()
                window.session = None
            window.dirty = False
            window.close()
            (output / "storage-test.json").write_text(
                json.dumps(evidence, indent=2), encoding="utf-8"
            )
            app.quit()

    window.show()
    QTimer.singleShot(200, exercise)
    app.exec()
    return 0 if evidence["status"] == "passed" else 1
