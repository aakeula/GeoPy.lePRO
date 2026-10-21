"""Interface journeys through real Qt widgets; engineering capabilities stay unavailable."""

import time

import pytest
from PySide6.QtCore import QCoreApplication, QEvent, QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialog, QMessageBox

from geopy_lepro.application.demo import ROUTES
from geopy_lepro.infrastructure.reporting import create_report_service
from geopy_lepro.presentation.desktop.app import create_application
from geopy_lepro.presentation.desktop.components.data_table import CellEdit
from geopy_lepro.presentation.desktop.components.fields import QuantityField
from geopy_lepro.presentation.desktop.shell import ShellWindow


@pytest.fixture
def shell(tmp_path):
    app = create_application([])
    service = create_report_service()
    root = tmp_path / "reports"
    widget = ShellWindow(
        service,
        root,
        lambda cancelled: service.generate_bootstrap_report(
            root, {"Source": "SYNTHETIC shell diagnostic"}, cancelled=cancelled
        ),
    )
    widget.show()
    app.processEvents()
    yield widget
    if widget.reports_page.worker:
        widget.reports_page.cancel_generation()
        widget.reports_page.worker.wait(10000)
        app.processEvents()
    widget.dirty = False
    widget.close()
    widget.deleteLater()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    app.processEvents()


def test_start_screen_is_honest_and_opens_only_synthetic_workspace(shell):
    assert shell.root_stack.currentWidget() is shell.start
    assert not shell.start.new_button.isEnabled()
    assert not shell.start.open_button.isEnabled()
    assert not shell.start.restore_button.isEnabled()
    QTest.mouseClick(shell.start.demo_button, Qt.MouseButton.LeftButton)
    assert shell.root_stack.currentWidget() is shell.workspace
    assert shell.active_route == "overview"
    assert "SYN-001" in shell.breadcrumb.text()


def test_sidebar_reaches_every_page_with_breadcrumb_and_unavailable_actions(shell):
    shell.open_demo()
    for row, (route, title) in enumerate(ROUTES):
        shell.navigation.setCurrentRow(row)
        assert shell.page_stack.currentWidget() is shell.pages[route], route
        assert shell.page_title.text() == title
        assert title in shell.breadcrumb.text()
        if hasattr(shell.pages[route], "records"):
            from geopy_lepro.presentation.desktop.components.report_actions import ReportActions

            controls = shell.pages[route].findChild(ReportActions)
            assert all(not button.isEnabled() for button in controls.buttons)


def test_navigation_preserves_draft_filter_selection_and_tab(shell):
    shell.open_route("investigation")
    page = shell.pages["investigation"]
    table = page.records
    table.filter.setText("BH-S02")
    table.table.setCurrentIndex(table.proxy.index(0, 1))
    source = table.proxy.mapToSource(table.proxy.index(0, 1))
    table.model.setData(source, "26.5")
    page.notes.setFocus()
    QTest.keyClicks(page.notes, "Synthetic draft note")
    page.tabs.setCurrentIndex(2)
    shell.navigate("quality")
    shell.navigate("investigation")
    assert table.filter.text() == "BH-S02"
    assert table.table.currentIndex().row() == 0
    assert table.model.data(source) == "26.5"
    assert page.notes.text() == "Synthetic draft note"
    assert page.tabs.currentIndex() == 2
    assert shell.dirty
    assert "Unsaved" in shell.save_state.text()
    table.model.undo_stack.undo()
    assert table.model.data(source) == "24.0"


def test_search_and_linked_pile_navigation(shell):
    shell.open_demo()
    shell.search.setText("BH-S03")
    QTest.keyClick(shell.search, Qt.Key.Key_Return)
    assert shell.active_route == "investigation"
    assert shell.pages["investigation"].records.proxy.rowCount() == 1
    shell.go_to_entity("P-S02")
    assert shell.active_route == "design"
    assert shell.pages["design"].records.filter.text() == "P-S02"


def test_keyboard_navigation_inspector_and_focus(shell):
    shell.open_demo()
    shell.activateWindow()
    QApplication.processEvents()
    shell.navigation.setFocus()
    QTest.keyClick(shell.navigation, Qt.Key.Key_Down)
    assert shell.active_route == "project"
    QTest.keyClick(shell, Qt.Key.Key_5, Qt.KeyboardModifier.AltModifier)
    QApplication.processEvents()
    assert shell.active_route == "design"
    # A scaled desktop may start below1200 logical pixels with the dock collapsed.
    initial_hidden = shell.inspector.isHidden()
    QTest.keyClick(shell, Qt.Key.Key_I, Qt.KeyboardModifier.AltModifier)
    QApplication.processEvents()
    assert shell.inspector.isHidden() is not initial_hidden
    QTest.keyClick(shell, Qt.Key.Key_I, Qt.KeyboardModifier.AltModifier)
    QApplication.processEvents()
    assert shell.inspector.isHidden() is initial_hidden
    QTest.keyClick(shell, Qt.Key.Key_K, Qt.KeyboardModifier.ControlModifier)
    QApplication.processEvents()
    assert shell.search.hasFocus()
    QTest.keyClick(shell.search, Qt.Key.Key_Tab)
    assert QApplication.focusWidget() is not shell.search


def test_quantity_decimal_validation_and_explicit_unit():
    app = create_application([])
    field = QuantityField("Depth", "m", "6.0")
    field.edit.setText("1,5")
    assert not field.edit.hasAcceptableInput()
    assert "Input incomplete" in field.message.text()
    field.edit.setText("1.5")
    assert field.edit.hasAcceptableInput()
    assert "No engineering validation" in field.message.text()
    field.deleteLater()
    app.processEvents()


def test_small_layout_scrolls_inputs_and_collapses_inspector(shell):
    shell.resize(1280, 720)
    shell.open_route("design")
    QApplication.processEvents()
    assert (shell.width(), shell.height()) == (1280, 720)
    page = shell.pages["design"]
    scroll = page.tabs.widget(0)
    scroll.ensureWidgetVisible(page.quantity)
    QApplication.processEvents()
    assert scroll.viewport().rect().contains(page.quantity.mapTo(scroll.viewport(), QPoint(0, 0)))
    assert shell.inspector.width() >= 240
    shell.resize(1000, 650)
    QApplication.processEvents()
    assert shell.inspector.isHidden()


def test_paste_preview_cancel_accept_and_undo_are_atomic(shell, monkeypatch):
    shell.open_route("investigation")
    table = shell.pages["investigation"].records
    table.table.setCurrentIndex(table.proxy.index(0, 1))
    QApplication.clipboard().setText("21.0\tFirst synthetic note\n22.0\tSecond note")
    original = [row[:] for row in table.model.rows]
    monkeypatch.setattr(QDialog, "exec", lambda self: QDialog.DialogCode.Rejected)
    table.preview_paste()
    assert table.model.rows == original
    monkeypatch.setattr(QDialog, "exec", lambda self: QDialog.DialogCode.Accepted)
    table.preview_paste()
    assert table.model.rows[0][1:3] == ["21.0", "First synthetic note"]
    assert table.model.rows[1][1:3] == ["22.0", "Second note"]
    table.model.undo_stack.undo()
    assert table.model.rows == original
    with pytest.raises(ValueError, match="same number"):
        table.paste_updates("a\tb\nc")
    assert table.model.rows == original
    assert not table.model.setData(table.model.index(0, 0), "Changed ID")


def test_paste_tracks_sorted_source_rows_and_frozen_id(shell):
    shell.open_route("investigation")
    table = shell.pages["investigation"].records
    table.proxy.sort(0, Qt.SortOrder.DescendingOrder)
    table.table.setCurrentIndex(table.proxy.index(0, 1))
    _, updates = table.paste_updates("30.0")
    table.model.undo_stack.push(CellEdit(table.model, updates))
    assert table.model.rows[2][1] == "30.0"
    assert table.table.isColumnHidden(0)
    assert not table.frozen.isColumnHidden(0)
    assert table.frozen.selectionModel() is table.table.selectionModel()


def test_close_warns_before_discard_and_start_keeps_session(shell, monkeypatch):
    shell.open_route("design")
    shell.pages["design"].records.model.setData(
        shell.pages["design"].records.model.index(0, 1), "650"
    )
    shell.show_start()
    shell.open_demo()
    assert shell.pages["design"].records.model.rows[0][1] == "650"
    monkeypatch.setattr(QMessageBox, "question", lambda *a: QMessageBox.StandardButton.Cancel)
    assert not shell.close()
    assert shell.isVisible()
    monkeypatch.setattr(QMessageBox, "question", lambda *a: QMessageBox.StandardButton.Discard)
    assert shell.close()


def test_shell_reports_route_runs_only_real_diagnostic_workflow(shell):
    shell.open_route("reports")
    reports = shell.reports_page
    reports.generate_button.click()
    deadline = time.monotonic() + 15
    while not reports.generate_button.isEnabled() and time.monotonic() < deadline:
        QApplication.processEvents()
        QTest.qWait(10)
    assert reports.register.count() == 1
    report = reports.selected_report()
    assert report.manifest.activity.module == "bootstrap"
    assert report.manifest.activity.snapshot.payload["synthetic"] is True
    assert reports.preview_button.isEnabled()
    assert reports.save_button.isEnabled()
    reports.report_filter.setText("no matching report")
    assert not reports.preview_button.isEnabled()
    assert not reports.save_button.isEnabled()
    reports.report_filter.setText(str(report.manifest.report_id))
    assert reports.preview_button.isEnabled()
