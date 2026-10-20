"""Session-only table with frozen identifiers, filtering, undo and paste preview."""

from PySide6.QtCore import QAbstractTableModel, QSortFilterProxyModel, Qt, Signal
from PySide6.QtGui import QKeySequence, QShortcut, QUndoCommand, QUndoStack
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableView,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)


class CellEdit(QUndoCommand):
    def __init__(self, model, updates):
        super().__init__("Edit synthetic session values")
        self.model = model
        self.updates = [(r, c, model.rows[r][c], value) for r, c, value in updates]

    def redo(self):
        self._apply(3)

    def undo(self):
        self._apply(2)

    def _apply(self, position):
        for change in self.updates:
            row, column = change[:2]
            self.model.rows[row][column] = change[position]
            index = self.model.index(row, column)
            self.model.dataChanged.emit(index, index)
        self.model.edited.emit()


class SessionTableModel(QAbstractTableModel):
    edited = Signal()

    def __init__(self, headers, rows, parent=None):
        super().__init__(parent)
        self.headers = headers
        self.rows = [list(row) for row in rows]
        self.undo_stack = QUndoStack(self)

    def rowCount(self, parent=None):
        return 0 if parent is not None and parent.isValid() else len(self.rows)

    def columnCount(self, parent=None):
        return 0 if parent is not None and parent.isValid() else len(self.headers)

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if index.isValid() and role in (Qt.ItemDataRole.DisplayRole, Qt.ItemDataRole.EditRole):
            return self.rows[index.row()][index.column()]
        return None

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if role == Qt.ItemDataRole.DisplayRole:
            return (
                self.headers[section] if orientation == Qt.Orientation.Horizontal else section + 1
            )
        return None

    def flags(self, index):
        flags = super().flags(index)
        return flags | Qt.ItemFlag.ItemIsEditable if index.column() > 0 else flags

    def setData(self, index, value, role=Qt.ItemDataRole.EditRole):
        if not index.isValid() or index.column() == 0 or role != Qt.ItemDataRole.EditRole:
            return False
        value = str(value)
        if self.rows[index.row()][index.column()] == value:
            return False
        self.undo_stack.push(CellEdit(self, [(index.row(), index.column(), value)]))
        return True


class SessionTable(QWidget):
    selection_changed = Signal(str)
    edited = Signal()

    def __init__(self, headers, rows, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        top = QHBoxLayout()
        label = QLabel("Filter records")
        self.filter = QLineEdit()
        self.filter.setPlaceholderText("Find an ID, description or source...")
        self.filter.setAccessibleName("Filter synthetic records")
        label.setBuddy(self.filter)
        top.addWidget(label)
        top.addWidget(self.filter, 1)
        self.undo_button = QPushButton("Undo")
        self.redo_button = QPushButton("Redo")
        top.addWidget(self.undo_button)
        top.addWidget(self.redo_button)
        self.paste_button = QPushButton("Paste preview...")
        top.addWidget(self.paste_button)
        layout.addLayout(top)
        self.model = SessionTableModel(headers, rows, self)
        self.proxy = QSortFilterProxyModel(self)
        self.proxy.setSourceModel(self.model)
        self.proxy.setFilterKeyColumn(-1)
        self.proxy.setFilterCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self.proxy.setDynamicSortFilter(False)
        views = QHBoxLayout()
        views.setSpacing(0)
        self.frozen = QTableView()
        self.table = QTableView()
        for view in (self.frozen, self.table):
            view.setModel(self.proxy)
            view.setAlternatingRowColors(True)
            view.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectItems)
            view.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
            view.verticalHeader().hide()
            view.verticalHeader().setDefaultSectionSize(36)
            view.setMinimumHeight(145)
        self.frozen.setAccessibleName("Frozen record identifiers")
        self.table.setAccessibleName("Editable synthetic session table")
        self.frozen.setFixedWidth(150)
        self.frozen.setColumnWidth(0, 148)
        self.frozen.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.frozen.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.frozen.setSelectionModel(self.table.selectionModel())
        self.frozen.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSortingEnabled(True)
        self.table.sortByColumn(0, Qt.SortOrder.AscendingOrder)
        self.table.setColumnHidden(0, True)
        for column in range(1, len(headers)):
            self.frozen.setColumnHidden(column, True)
            self.table.setColumnWidth(column, 185)
        self.table.verticalScrollBar().valueChanged.connect(
            self.frozen.verticalScrollBar().setValue
        )
        self.frozen.verticalScrollBar().valueChanged.connect(
            self.table.verticalScrollBar().setValue
        )
        views.addWidget(self.frozen)
        views.addWidget(self.table, 1)
        layout.addLayout(views, 1)
        self.summary = QLabel()
        layout.addWidget(self.summary)
        self.filter.textChanged.connect(self.apply_filter)
        self.table.selectionModel().currentChanged.connect(self._selected)
        self.model.edited.connect(self.edited)
        self.undo_button.clicked.connect(self.model.undo_stack.undo)
        self.redo_button.clicked.connect(self.model.undo_stack.redo)
        self.model.undo_stack.canUndoChanged.connect(self.undo_button.setEnabled)
        self.model.undo_stack.canRedoChanged.connect(self.redo_button.setEnabled)
        self.undo_button.setEnabled(False)
        self.redo_button.setEnabled(False)
        self.paste_button.clicked.connect(self.preview_paste)
        for keys, callback in (
            (QKeySequence.StandardKey.Undo, self.model.undo_stack.undo),
            (QKeySequence.StandardKey.Redo, self.model.undo_stack.redo),
            (QKeySequence.StandardKey.Paste, self.preview_paste),
        ):
            shortcut = QShortcut(QKeySequence(keys), self)
            shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
            shortcut.activated.connect(callback)
        self.apply_filter("")
        self.table.setCurrentIndex(self.proxy.index(0, 1))

    def apply_filter(self, text):
        self.proxy.setFilterFixedString(text)
        self.summary.setText(
            f"{self.proxy.rowCount()} of {self.model.rowCount()} synthetic records · "
            "Double-click or F2 to edit · ID is read-only · No project saving"
        )

    def _selected(self, index, _previous):
        if index.isValid():
            self.selection_changed.emit(str(self.proxy.index(index.row(), 0).data()))

    def paste_updates(self, text):
        """Validate the entire TSV shape before preview/commit; never partially paste."""
        current = self.table.currentIndex()
        if not current.isValid() or current.column() == 0:
            raise ValueError("Select an editable cell before pasting")
        rows = [row.split("\t") for row in text.rstrip("\r\n").splitlines()]
        if not text.strip() or not rows or len(rows) > 1000:
            raise ValueError("Paste 1-1000 rows of tab-separated text")
        width = len(rows[0])
        if any(len(row) != width for row in rows):
            raise ValueError("All pasted rows must contain the same number of columns")
        if current.row() + len(rows) > self.proxy.rowCount():
            raise ValueError("Paste exceeds the visible rows; no rows were changed")
        if current.column() + width > self.proxy.columnCount():
            raise ValueError("Paste exceeds the editable columns; no rows were changed")
        updates = []
        for r, row in enumerate(rows):
            for c, value in enumerate(row):
                source = self.proxy.mapToSource(
                    self.proxy.index(current.row() + r, current.column() + c)
                )
                updates.append((source.row(), source.column(), value))
        return rows, updates

    def preview_paste(self):
        try:
            rows, updates = self.paste_updates(QApplication.clipboard().text())
        except ValueError as exc:
            QMessageBox.information(self, "Paste unavailable", str(exc))
            return
        dialog = QDialog(self)
        dialog.setWindowTitle("Preview paste · Synthetic session only")
        dialog.resize(600, 350)
        layout = QVBoxLayout(dialog)
        layout.addWidget(QLabel("Review every value. No project records will be saved."))
        preview = QTableWidget(len(rows), len(rows[0]))
        preview.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        for r, row in enumerate(rows):
            for c, value in enumerate(row):
                preview.setItem(r, c, QTableWidgetItem(value))
        layout.addWidget(preview)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.model.undo_stack.push(CellEdit(self.model, updates))
