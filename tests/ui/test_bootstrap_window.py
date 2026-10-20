"""Exercise the desktop activity/report path through its actual Qt controls."""

import time
from collections.abc import Callable
from threading import Event

import pytest
from PySide6.QtPdf import QPdfDocument
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox

from geopy_lepro.application.reports.contracts import ReportCancelled
from geopy_lepro.infrastructure.reporting import create_report_service
from geopy_lepro.presentation.desktop.app import (
    BootstrapWindow,
    ReportPreview,
    create_application,
)


def _wait_until(app: QApplication, predicate: Callable[[], bool], timeout: float = 15) -> None:
    """Pump real Qt signals until a worker/UI outcome, with a bounded deadline."""
    deadline = time.monotonic() + timeout
    while True:
        app.processEvents()
        if predicate():
            return
        if time.monotonic() >= deadline:
            pytest.fail("Qt workflow did not reach its expected state before the timeout")
        time.sleep(0.005)


@pytest.fixture(scope="session")
def qapp():
    return create_application(["GeoPy.lePRO UI verification"])


@pytest.fixture
def window(qapp, tmp_path):
    service = create_report_service()
    root = tmp_path / "diagnostic-register"
    widget = BootstrapWindow(
        service,
        root,
        lambda cancelled: service.generate_bootstrap_report(
            root,
            {"Fixture": "SYNTHETIC UI workflow; no engineering result"},
            cancelled=cancelled,
        ),
    )
    widget.show()
    qapp.processEvents()
    yield widget
    if widget.worker is not None and widget.worker.isRunning():
        widget.cancel_generation()
        _wait_until(qapp, lambda: not widget.worker.isRunning())
    widget.close()
    widget.deleteLater()
    qapp.processEvents()


def _generate_report(window, qapp) -> None:
    assert window.register.count() == 0
    assert not window.preview_button.isEnabled()
    assert not window.save_button.isEnabled()
    window.generate_button.click()
    assert not window.generate_button.isEnabled()
    assert window.cancel_button.isEnabled()
    _wait_until(
        qapp,
        lambda: window.generate_button.isEnabled() and window.register.count() == 1,
    )
    assert not window.cancel_button.isEnabled()
    assert window.progress.isHidden()
    assert window.preview_button.isEnabled()
    assert window.save_button.isEnabled()


def test_completed_diagnostic_can_preview_actual_pdf_and_save_as(
    window, qapp, tmp_path, monkeypatch
) -> None:
    _generate_report(window, qapp)
    report = window.selected_report()
    assert report is not None
    assert report.artifact_path.is_file()
    previewed = []

    def inspect_preview(dialog):
        # Only the modal wait is replaced; ReportPreview has already constructed
        # its actual QPdfView and loaded the registered PDF using QtPdf.
        _wait_until(qapp, lambda: dialog.document.status() == QPdfDocument.Status.Ready)
        assert dialog.document.pageCount() > 0
        assert dialog.view.document() is dialog.document
        previewed.append(dialog.document.pageCount())
        return 0

    monkeypatch.setattr(ReportPreview, "exec", inspect_preview)
    window.preview_button.click()
    assert previewed

    destination = tmp_path / "operator-selected-diagnostic.pdf"
    monkeypatch.setattr(
        QFileDialog,
        "getSaveFileName",
        lambda *_args, **_kwargs: (str(destination), "PDF (*.pdf)"),
    )
    window.save_button.click()
    assert destination.read_bytes() == report.artifact_path.read_bytes()
    assert window.last_export == destination.resolve()
    assert window.open_button.isEnabled()
    assert window.folder_button.isEnabled()
    assert "Saved diagnostic PDF" in window.statusBar().currentMessage()


def test_cancelled_native_save_dialog_creates_no_external_file(
    window, qapp, tmp_path, monkeypatch
) -> None:
    _generate_report(window, qapp)
    existing_paths = set(tmp_path.rglob("*"))
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *_args, **_kwargs: ("", ""))
    window.save_button.click()
    assert set(tmp_path.rglob("*")) == existing_paths
    assert window.last_export is None
    assert not window.open_button.isEnabled()
    assert not window.folder_button.isEnabled()
    assert "Save cancelled" in window.statusBar().currentMessage()
    assert window.register.count() == 1


def test_corrupt_prior_report_does_not_claim_preview_and_save_are_available(window, qapp):
    _generate_report(window, qapp)
    window.selected_report().artifact_path.unlink()
    window.generate_button.click()
    _wait_until(qapp, lambda: window.generate_button.isEnabled())
    assert "Report register unavailable" in window.statusBar().currentMessage()
    assert window.register.count() == 0
    assert not window.preview_button.isEnabled()
    assert not window.save_button.isEnabled()


def test_save_failure_keeps_registered_report_and_explains_failure(
    window, qapp, tmp_path, monkeypatch
) -> None:
    _generate_report(window, qapp)
    report = window.selected_report()
    original_bytes = report.artifact_path.read_bytes()
    destination = tmp_path / "existing-directory"
    destination.mkdir()
    sentinel = destination / "preserve.txt"
    sentinel.write_text("Prior content", encoding="utf-8")
    warnings = []
    monkeypatch.setattr(
        QFileDialog,
        "getSaveFileName",
        lambda *_args, **_kwargs: (str(destination), "PDF (*.pdf)"),
    )
    monkeypatch.setattr(
        QMessageBox, "warning", lambda _parent, title, message: warnings.append((title, message))
    )
    window.save_button.click()
    assert warnings and warnings[0][0] == "Save failed"
    assert "Save failed" in window.statusBar().currentMessage()
    assert report.artifact_path.read_bytes() == original_bytes
    assert sentinel.read_text(encoding="utf-8") == "Prior content"
    assert window.last_export is None
    assert not window.open_button.isEnabled()
    assert window.register.count() == 1


def test_cancel_generation_returns_controls_without_registering_success(
    window, qapp, monkeypatch
) -> None:
    entered = Event()
    observed_cancellation = Event()
    warnings = []

    def slow_generation(cancelled):
        entered.set()
        while not cancelled():
            time.sleep(0.005)
        observed_cancellation.set()
        raise ReportCancelled("Synthetic cancellation fixture")

    window.generate = slow_generation
    monkeypatch.setattr(QMessageBox, "warning", lambda *_args: warnings.append(_args))
    window.generate_button.click()
    _wait_until(qapp, entered.is_set)
    assert window.cancel_button.isEnabled()
    window.cancel_button.click()
    _wait_until(qapp, lambda: window.generate_button.isEnabled())
    assert observed_cancellation.is_set()
    assert "Generation cancelled" in window.statusBar().currentMessage()
    assert window.register.count() == 0
    assert not window.preview_button.isEnabled()
    assert not window.save_button.isEnabled()
    assert not window.cancel_button.isEnabled()
    assert window.progress.isHidden()
    assert not window.report_root.exists()
    assert not warnings


def test_application_reuse_preserves_active_widget_style(qapp):
    style = qapp.style()
    for _ in range(20):
        assert create_application([]) is qapp
        assert qapp.style() is style
