"""Durable project journeys through real widgets and asynchronous application ports."""

import time

import pytest
from PySide6.QtCore import QCoreApplication, QEvent
from PySide6.QtWidgets import QDialog, QFileDialog, QMessageBox

from geopy_lepro.infrastructure.persistence.projects import LocalProjectGateway
from geopy_lepro.infrastructure.reporting import create_report_service
from geopy_lepro.presentation.desktop.app import ReportPreview, create_application
from geopy_lepro.presentation.desktop.durable_shell import DurableShellWindow
from geopy_lepro.presentation.desktop.project_widgets import NewProjectDialog


def settle(window, predicate=None, timeout=20):
    end = time.monotonic() + timeout
    app = create_application([])
    while time.monotonic() < end:
        app.processEvents()
        if window.io_worker is None and (predicate is None or predicate()):
            app.processEvents()
            return
        time.sleep(0.01)
    raise AssertionError("Storage UI operation did not complete")


@pytest.mark.parametrize("backup_fails", [False, True])
def test_save_as_queued_behind_automatic_backup(desktop, tmp_path, monkeypatch, backup_fails):
    from threading import Event

    create_through_ui(desktop, tmp_path, monkeypatch)
    session = desktop.session
    report = session.generate_activity_report(session.activities()[0].activity_id)
    release = Event()

    def blocked_backup(force=False):
        assert release.wait(10), "Test did not release backup worker"
        if backup_fails:
            raise OSError("SYN automatic backup failed")
        return None

    monkeypatch.setattr(session, "automatic_backup", blocked_backup)
    destination = tmp_path / "queued-save.pdf"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a, **k: (str(destination), ""))
    desktop.automatic_backup(force=True)
    desktop.save_report(report)
    assert desktop._after_backup_task is not None and not destination.exists()
    release.set()
    settle(desktop)
    assert desktop._after_backup_task is None and not desktop._automatic_backup_running
    assert destination.read_bytes() == report.artifact_path.read_bytes()


@pytest.fixture
def desktop(tmp_path):
    app = create_application([])
    service = create_report_service()
    gateway = LocalProjectGateway(tmp_path / "settings", service)
    window = DurableShellWindow(
        service,
        tmp_path / "diagnostic",
        lambda cancelled: service.generate_bootstrap_report(
            tmp_path / "diagnostic", {}, cancelled=cancelled
        ),
        gateway,
    )
    window.show()
    app.processEvents()
    yield window
    settle(window)
    window.autosave_timer.stop()
    window.pending.clear()
    window.dirty = False
    if window.session:
        window.session.close()
        window.session = None
    window.close()
    window.deleteLater()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    app.processEvents()


def create_through_ui(desktop, tmp_path, monkeypatch):
    root = tmp_path / "Synthetic UI Δ.ngfproj"
    monkeypatch.setattr(NewProjectDialog, "exec", lambda _: QDialog.DialogCode.Accepted)
    monkeypatch.setattr(
        NewProjectDialog,
        "values",
        lambda _: (
            root,
            {
                "name": "Synthetic UI project",
                "code": "SYN-UI",
                "synthetic": True,
                "coordinate_reference": "Unresolved",
                "units": "SI",
            },
            "UI fixture author",
        ),
    )
    desktop.start.new_button.click()
    settle(desktop, lambda: desktop.session is not None)
    return root


def test_new_edit_autosave_close_open_recent(desktop, tmp_path, monkeypatch):
    root = create_through_ui(desktop, tmp_path, monkeypatch)
    assert (root / "project.sqlite").is_file()
    desktop.project_page.metadata_fields["site"].setText("Synthetic saved site")
    desktop.project_page._changed("project")
    desktop.navigate("investigation")
    page = desktop.pages["investigation"]
    page.quantity.edit.setText("624.25")
    page.notes.setText("Synthetic durable note")
    desktop.mark_dirty()
    settle(desktop, lambda: not desktop.pending)
    record = desktop.session.read_record("draft:investigation")
    assert record.payload["quantity"] == "624.25"
    assert "Draft saved" in desktop.save_state.text()
    desktop.close_project()
    settle(desktop, lambda: desktop.session is None)
    desktop.recent_list.setCurrentRow(0)
    desktop.open_recent(None)
    settle(desktop, lambda: desktop.session is not None)
    desktop.navigate("investigation")
    assert desktop.pages["investigation"].notes.text() == "Synthetic durable note"
    assert desktop.pages["investigation"].quantity.edit.text() == "624.25"
    assert desktop.session.read_record("draft:investigation").record_id == record.record_id
    assert desktop.records["project"].payload["site"] == "Synthetic saved site"


def test_unsaved_cancel_and_save_before_close(desktop, tmp_path, monkeypatch):
    create_through_ui(desktop, tmp_path, monkeypatch)
    desktop.autosave.setChecked(False)
    desktop.navigate("design")
    desktop.pages["design"].quantity.edit.setText("901")
    monkeypatch.setattr(QMessageBox, "question", lambda *args: QMessageBox.StandardButton.Cancel)
    desktop.close_project()
    assert desktop.session is not None and desktop.pending
    monkeypatch.setattr(QMessageBox, "question", lambda *args: QMessageBox.StandardButton.Save)
    root = desktop.session.root
    desktop.close_project()
    settle(desktop, lambda: desktop.session is None)
    reopened = desktop.gateway.open(root, "Verifier")
    try:
        assert reopened.read_record("draft:design").payload["quantity"] == "901"
    finally:
        reopened.close()


def test_stale_form_and_disk_failure_retain_edits(desktop, tmp_path, monkeypatch):
    create_through_ui(desktop, tmp_path, monkeypatch)
    desktop.autosave.setChecked(False)
    desktop.project_page.metadata_fields["site"].setText("Pending stale form")
    desktop.project_page._changed("project")
    old = desktop.records["project"]
    desktop.session.save_record(
        "project", old.kind, {**old.payload, "site": "Newer version"}, old.revision, "Other editor"
    )
    desktop.save_drafts()
    settle(desktop)
    assert "SAVE FAILED" in desktop.save_state.text()
    assert desktop.pending["project"]["payload"]["site"] == "Pending stale form"
    assert desktop.session.read_record("project").payload["site"] == "Newer version"
    desktop.records["project"] = desktop.session.read_record("project")
    desktop.pending["project"]["expected_revision"] = desktop.records["project"].revision

    def fail(*args):
        raise OSError("Synthetic disk-full fault")

    monkeypatch.setattr(desktop.session, "save_many", fail)
    desktop.save_drafts()
    settle(desktop)
    assert desktop.pending and "SAVE FAILED" in desktop.save_state.text()


def test_attachment_backup_restore_through_dialogs(desktop, tmp_path, monkeypatch):
    create_through_ui(desktop, tmp_path, monkeypatch)
    original = tmp_path / "Original synthetic evidence.txt"
    original.write_bytes(b"SYNTHETIC original immutable bytes")
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *args: (str(original), ""))
    desktop.files_page.add_button.click()
    settle(desktop)
    assert desktop.files_page.items.count() == 1
    package = tmp_path / "Backup.ngfpack"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *args: (str(package), ""))
    desktop.manual_backup()
    settle(desktop)
    assert package.is_file()
    target = tmp_path / "Restored.ngfproj"
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *args: (str(package), ""))
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *args: (str(target), ""))
    desktop.restore_project()
    settle(desktop, lambda: desktop.session is not None and desktop.session.root == target)
    attachment = desktop.session.attachments()[0]
    assert (
        desktop.session.attachment_path(attachment["attachment_id"]).read_bytes()
        == original.read_bytes()
    )


def test_activity_report_preview_save_cancel_and_failure(desktop, tmp_path, monkeypatch):
    create_through_ui(desktop, tmp_path, monkeypatch)
    desktop.project_page.report_actions.buttons[0].click()
    settle(desktop)
    assert desktop.last_report is not None
    report = desktop.last_report
    preview = ReportPreview(report.preview_path, desktop)
    assert preview.document.pageCount() >= 1
    preview.document.close()
    preview.close()
    monkeypatch.setattr(ReportPreview, "exec", lambda _: QDialog.DialogCode.Accepted)
    desktop.project_page.report_actions.buttons[1].click()
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *args: ("", ""))
    desktop.save_report(report)
    assert desktop.saved_copy is None
    exported = tmp_path / "Activity.pdf"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *args: (str(exported), ""))
    desktop.save_report(report)
    settle(desktop)
    assert exported.read_bytes() == report.artifact_path.read_bytes()
    errors = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *args: errors.append(args))

    def fail(*args):
        raise PermissionError("Synthetic denied destination")

    monkeypatch.setattr(desktop.session, "export_report", fail)
    desktop.save_report(report)
    settle(desktop)
    assert errors and exported.read_bytes() == report.artifact_path.read_bytes()


def test_automatic_backup_configuration_and_actual_copy(desktop, tmp_path, monkeypatch):
    create_through_ui(desktop, tmp_path, monkeypatch)
    page = desktop.project_page
    page.backup_folder.setText(str(tmp_path / "Automatic backups"))
    page.backup_interval.setValue(1)
    page.backup_retention.setValue(2)
    page.apply_backup_settings()
    settle(desktop)
    desktop.automatic_backup(force=True)
    settle(desktop)
    assert len(list((tmp_path / "Automatic backups").glob("*.ngfpack"))) == 1
    assert desktop.session.backup_settings()["interval_minutes"] == 1
