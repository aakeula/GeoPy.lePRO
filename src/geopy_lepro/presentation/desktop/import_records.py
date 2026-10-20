"""Read-only imported record tables and original-evidence inspection."""

import json

from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QHBoxLayout,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from geopy_lepro.application.imports.schema import DATASETS

from .components.fields import wrapped
from .import_wizard import ImportWizard, table_view


class ImportedRecordsPanel(QWidget):
    def __init__(self, session, author, route, refresh, parent=None):
        super().__init__(parent)
        self.session = session
        self.author = author
        self.refresh_shell = refresh
        layout = QVBoxLayout(self)
        layout.addWidget(
            wrapped(
                "Imported observations · Draft / unreviewed · Recorded values only. "
                "Double-click a record for source, units, references, findings and "
                "revision history. Corrections use an explicitly confirmed import "
                "revision."
            )
        )
        row = QHBoxLayout()
        self.dataset = QComboBox()
        for key, schema in DATASETS.items():
            if schema.route == route:
                self.dataset.addItem(schema.title, key)
        self.import_button = QPushButton("Import / correct records...")
        self.template_button = QPushButton("Templates and field definitions...")
        self.import_button.clicked.connect(self.open_import)
        self.template_button.clicked.connect(lambda: self.open_import(templates=True))
        row.addWidget(self.dataset)
        row.addWidget(self.import_button)
        row.addWidget(self.template_button)
        layout.addLayout(row)
        self.table = None
        self.dataset.currentIndexChanged.connect(self.populate)
        self.populate()

    def populate(self, *_):
        if self.table:
            self.layout().removeWidget(self.table)
            self.table.deleteLater()
        key = self.dataset.currentData()
        self.records = self.session.list_imported(key)
        fields = DATASETS[key].fields
        self.table = table_view(
            [f.name for f in fields] + ["UUID", "Revision", "Status"],
            [
                [record.payload["values"].get(f.name) for f in fields]
                + [record.record_id, record.revision, "Draft / unreviewed"]
                for record in self.records
            ],
        )
        self.table.setAccessibleName(DATASETS[key].title + " imported records")
        self.table.cellDoubleClicked.connect(self.inspect_record)
        self.layout().addWidget(self.table, 1)

    def inspect_record(self, row, _column=0):
        record = self.records[row]
        dialog = QDialog(self)
        dialog.setWindowTitle("Source and revisions · " + record.payload["values"]["record_id"])
        dialog.resize(850, 650)
        layout = QVBoxLayout(dialog)
        text = QPlainTextEdit()
        text.setReadOnly(True)
        text.setPlainText(
            json.dumps(
                {
                    "current": record.__dict__,
                    "history": self.session.import_record_history(record.record_id),
                },
                indent=2,
                ensure_ascii=False,
            )
        )
        layout.addWidget(text)
        dialog.exec()

    def open_import(self, _checked=False, templates=False):
        dialog = ImportWizard(self.session, self.author, self.dataset.currentData(), self)
        dialog.changed.connect(self.refresh_shell)
        if templates:
            dialog._show(1)
        dialog.exec()
        self.populate()
        self.refresh_shell()
