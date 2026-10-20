"Import journey and record inspection. Parsing/validation/writes stay behind ports."

import json
from pathlib import Path
from threading import Event

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from geopy_lepro.application.imports.schema import DATASETS, TEMPLATE_VERSION

from .app import ReportPreview
from .components.fields import wrapped
from .project_widgets import StorageTask


def table_view(headers, rows, parent=None):
    table = QTableWidget(parent)
    table.setColumnCount(len(headers))
    table.setHorizontalHeaderLabels(headers)
    table.setRowCount(len(rows))
    table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
    table.setAlternatingRowColors(True)
    for i, row in enumerate(rows):
        for j, value in enumerate(row):
            item = QTableWidgetItem(str(value) if value is not None else "<blank>")
            item.setToolTip(item.text())
            table.setItem(i, j, item)
    table.resizeColumnsToContents()
    for j in range(len(headers)):
        table.setColumnWidth(j, min(380, max(110, table.columnWidth(j))))
    return table


class TablePreview(QDialog):
    def __init__(self, rows, parent=None, title="Table preview"):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.resize(1000, 650)
        layout = QVBoxLayout(self)
        columns = max((len(row) for row in rows), default=1)
        layout.addWidget(table_view([str(i + 1) for i in range(columns)], rows), 1)
        close = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        close.rejected.connect(self.reject)
        layout.addWidget(close)


class ImportWizard(QDialog):
    progress_changed = Signal(int, int)
    changed = Signal()

    def __init__(self, session, author, dataset="boreholes", parent=None):
        super().__init__(parent)
        self.session = session
        self.service = session.imports()
        self.author = author
        self.attempt = None
        self.validation = None
        self.decisions = {}
        self.mapping_boxes = {}
        self.mapping_profile_info = "Manual mapping"
        self.worker = None
        self.cancel_event = Event()
        self.report = None
        self.committed = False
        self.setWindowTitle("GeoPy.lePRO · Import recorded data")
        self.resize(1050, 720)
        layout = QVBoxLayout(self)
        self.heading = wrapped("1. Choose file", "sectionTitle")
        layout.addWidget(self.heading)
        layout.addWidget(
            wrapped(
                "Original evidence is preserved. Data validation does not approve "
                "engineering values."
            )
        )
        self.stack = QStackedWidget()
        layout.addWidget(self.stack, 1)
        self._file_page()
        self._dataset_page(dataset)
        self._mapping_page()
        self._settings_page()
        for _ in range(2):
            page = QWidget()
            page.setLayout(QVBoxLayout())
            self.stack.addWidget(page)
        self._confirmation_page()
        self.status = wrapped("Choose a UTF-8 comma-delimited CSV or a macro-free XLSX.")
        layout.addWidget(self.status)
        self.progress = QProgressBar()
        self.progress.hide()
        self.progress_changed.connect(self._progress)
        layout.addWidget(self.progress)
        row = QHBoxLayout()
        self.back_button = QPushButton("Back")
        self.next_button = QPushButton("Next")
        self.cancel_button = QPushButton("Cancel import")
        self.back_button.clicked.connect(self.back)
        self.next_button.clicked.connect(self.advance)
        self.cancel_button.clicked.connect(self.reject)
        for button in (self.back_button, self.next_button, self.cancel_button):
            row.addWidget(button)
        layout.addLayout(row)
        self._show(0)

    def _page(self):
        page = QWidget()
        page.setLayout(QVBoxLayout())
        self.stack.addWidget(page)
        return page.layout()

    def _file_page(self):
        body = self._page()
        self.file_path = QLineEdit()
        self.file_path.setAccessibleName("Import source file")
        body.addWidget(QLabel("Source CSV/XLSX file"))
        body.addWidget(self.file_path)
        browse = QPushButton("Choose file...")
        browse.clicked.connect(self.choose_file)
        body.addWidget(browse)
        body.addWidget(
            wrapped(
                "Limits: 32 MiB source, 20,000 rows/sheet, 100 columns. CSV uses UTF-8 "
                "and commas; quote comma-decimal values. Blank rows are validated, "
                "never silently dropped."
            )
        )
        body.addStretch()

    def choose_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Choose import evidence", "", "Data (*.csv *.xlsx)"
        )
        if path:
            self.file_path.setText(path)

    def _dataset_page(self, dataset):
        body = self._page()
        self.dataset = QComboBox()
        for key, schema in DATASETS.items():
            self.dataset.addItem(schema.title, key)
        self.dataset.setCurrentIndex(self.dataset.findData(dataset))
        self.sheet = QComboBox()
        form = QFormLayout()
        form.addRow("Dataset", self.dataset)
        form.addRow("Source sheet", self.sheet)
        body.addLayout(form)
        self.examples_confirmed = QCheckBox(
            "I am intentionally importing clearly labelled SYNTHETIC example data"
        )
        body.addWidget(self.examples_confirmed)
        body.addWidget(
            wrapped(
                "Import one dataset/sheet at a time. Import boreholes before samples, "
                "samples before laboratory results, design piles before surveyed "
                "piles. No example rows are inserted automatically."
            )
        )
        row = QHBoxLayout()
        for label, suffix in (("Save CSV template...", ".csv"), ("Save XLSX template...", ".xlsx")):
            button = QPushButton(label)
            button.clicked.connect(lambda _=False, ext=suffix: self.save_template(ext))
            row.addWidget(button)
        definition = QPushButton("Field definitions and synthetic examples")
        definition.clicked.connect(self.show_definitions)
        row.addWidget(definition)
        body.addLayout(row)
        body.addStretch()

    def save_template(self, suffix):
        key = self.dataset.currentData()
        destination, _ = QFileDialog.getSaveFileName(
            self,
            "Save versioned template",
            f"{key}_{TEMPLATE_VERSION}{suffix}",
            f"Template (*{suffix})",
        )
        if destination:
            self._task(
                lambda: self.service.template(key, Path(destination)),
                lambda path: self.status.setText(f"Template saved: {path}"),
            )

    def show_definitions(self):
        schema = DATASETS[self.dataset.currentData()]
        rows = [
            [f.name, f.kind, "Required" if f.required else "Optional", f.description, example]
            for f, example in zip(schema.fields, schema.example, strict=True)
        ]
        TablePreview(
            [
                [TEMPLATE_VERSION, "SYNTHETIC examples only"],
                ["Field", "Type", "Requirement", "Definition / units", "Synthetic example"],
                *rows,
            ],
            self,
            "Field definitions · " + schema.title,
        ).exec()

    def _mapping_page(self):
        body = self._page()
        row = QHBoxLayout()
        self.profile = QComboBox()
        self.profile.addItem("Select saved mapping profile")
        self.profile.addItems(list(self.service.profiles()))
        load = QPushButton("Load profile")
        load.clicked.connect(self.load_profile)
        self.profile_name = QLineEdit()
        self.profile_name.setPlaceholderText("Mapping profile name")
        save = QPushButton("Save profile")
        save.clicked.connect(self.save_profile)
        for item in (self.profile, load, self.profile_name, save):
            row.addWidget(item)
        body.addLayout(row)
        self.mapping = QTableWidget()
        self.mapping.setColumnCount(3)
        self.mapping.setHorizontalHeaderLabels(
            ["Target field", "Requirement / type", "Source column"]
        )
        self.mapping.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        body.addWidget(self.mapping)

    def build_mapping(self):
        schema = DATASETS[self.dataset.currentData()]
        headers = self.attempt["tables"][self.sheet.currentText()]["headers"]
        self.mapping.setRowCount(len(schema.fields))
        self.mapping_boxes = {}
        self.decisions.clear()
        for i, field in enumerate(schema.fields):
            self.mapping.setItem(i, 0, QTableWidgetItem(field.name))
            self.mapping.setItem(
                i,
                1,
                QTableWidgetItem(
                    ("Required" if field.required else "Optional") + " · " + field.kind
                ),
            )
            box = QComboBox()
            box.addItem("Unmapped", "")
            for header in headers:
                box.addItem(header, header)
            if field.name in headers:
                box.setCurrentIndex(box.findData(field.name))
            self.mapping.setCellWidget(i, 2, box)
            self.mapping_boxes[field.name] = box
        self.mapping.resizeColumnsToContents()

    def _settings_page(self):
        body = self._page()
        form = QFormLayout()
        self.options = {}
        for key, label, choices in (
            (
                "length_unit",
                "Batch length unit (row units override explicitly)",
                ["Confirm...", "m", "mm", "ft"],
            ),
            ("decimal", "Decimal separator (no thousands separators)", ["Confirm...", ".", ","]),
            ("date_order", "Date interpretation", ["Confirm...", "ISO", "DMY", "MDY"]),
        ):
            box = QComboBox()
            box.addItems(choices)
            self.options[key] = box
            form.addRow(label, box)
        basis = self.session.read_record("design_basis").payload
        for key in ("coordinate_reference", "vertical_datum"):
            edit = QLineEdit(basis.get(key, ""))
            self.options[key] = edit
            form.addRow(key.replace("_", " ").title(), edit)
        self.template_version = QLineEdit("external/unidentified")
        form.addRow("Source template/mapping version", self.template_version)
        body.addLayout(form)
        self.reference_confirmed = QCheckBox(
            "I confirm these units and reference systems describe the source; no "
            "coordinate transformation will be applied"
        )
        body.addWidget(self.reference_confirmed)
        body.addWidget(
            wrapped(
                "Length values normalize to metres. Laboratory result units remain "
                "exactly as confirmed. Blank, zero, not_tested and refusal are "
                "different records. Coordinates are recorded only; no deviations or "
                "engineering checks run."
            )
        )
        body.addStretch()

    def config(self):
        values = {
            key: widget.currentText() if isinstance(widget, QComboBox) else widget.text()
            for key, widget in self.options.items()
        }
        return dict(
            values,
            mapping={name: box.currentData() for name, box in self.mapping_boxes.items()},
            decisions=self.decisions,
            template_version=self.template_version.text(),
            references_confirmed=self.reference_confirmed.isChecked(),
            synthetic_examples_confirmed=self.examples_confirmed.isChecked(),
            mapping_profile=self.mapping_profile_info,
        )

    def load_profile(self):
        profile = self.service.profiles().get(self.profile.currentText())
        if not profile or profile["dataset"] != self.dataset.currentData():
            self.status.setText("Choose a mapping profile for this dataset")
            return
        config = profile["config"]
        for name, box in self.mapping_boxes.items():
            box.setCurrentIndex(max(0, box.findData(config.get("mapping", {}).get(name, ""))))
        for key, box in self.options.items():
            if isinstance(box, QComboBox):
                box.setCurrentText(config.get(key, "Confirm..."))
            else:
                box.setText(config.get(key, ""))
        self.template_version.setText(config.get("template_version", "external/unidentified"))
        self.mapping_profile_info = (
            f"{self.profile.currentText()} / revision {profile['profile_revision']}"
        )
        self.reference_confirmed.setChecked(False)

    def save_profile(self):
        name, dataset, config = self.profile_name.text(), self.dataset.currentData(), self.config()
        self._task(
            lambda: self.service.save_profile(name, dataset, config, self.author),
            lambda _: self.status.setText(
                "Mapping profile saved. References must be reconfirmed for each import."
            ),
        )

    def _confirmation_page(self):
        body = self._page()
        self.summary = QPlainTextEdit()
        self.summary.setReadOnly(True)
        body.addWidget(self.summary, 1)
        self.confirm_commit = QCheckBox(
            "I confirm all included rows and intentional exclusions. Existing "
            "records marked Revise receive new revisions."
        )
        body.addWidget(self.confirm_commit)
        self.report_format = QComboBox()
        self.report_format.addItems(["pdf", "csv", "xlsx"])
        body.addWidget(self.report_format)
        row = QHBoxLayout()
        self.generate_button = QPushButton("Generate summary / findings")
        self.preview_button = QPushButton("Preview")
        self.save_button = QPushButton("Save As...")
        self.generate_button.clicked.connect(self.generate_report)
        self.preview_button.clicked.connect(self.preview_report)
        self.save_button.clicked.connect(self.save_report)
        for button in (self.generate_button, self.preview_button, self.save_button):
            row.addWidget(button)
        body.addLayout(row)
        self.preview_button.setEnabled(False)
        self.save_button.setEnabled(False)

    def _progress(self, done, total):
        self.progress.setRange(0, total)
        self.progress.setValue(done)

    def _task(self, function, completed):
        if self.worker:
            return
        self.cancel_event.clear()
        self.progress.show()
        self.next_button.setEnabled(False)
        self.back_button.setEnabled(False)
        self.stack.setEnabled(False)
        worker = StorageTask(function, self)
        self.worker = worker

        def done(value):
            self.worker = None
            self.progress.hide()
            self.stack.setEnabled(True)
            self.next_button.setEnabled(True)
            self.back_button.setEnabled(self.stack.currentIndex() > 0)
            completed(value)

        def failed(error):
            self.worker = None
            self.progress.hide()
            self.stack.setEnabled(True)
            self.next_button.setEnabled(True)
            self.back_button.setEnabled(True)
            self.status.setText(f"Operation failed: {error}. Previous committed records preserved.")

        worker.completed.connect(done)
        worker.failed.connect(failed)
        worker.finished.connect(worker.deleteLater)
        worker.start()

    def _show(self, index):
        self.stack.setCurrentIndex(index)
        names = [
            "Choose file",
            "Select dataset / sheet",
            "Map columns",
            "Confirm units and references",
            "Preview original and normalized values",
            "Validate and resolve issues",
            "Confirm import / activity reports",
        ]
        self.heading.setText(f"{index + 1}. {names[index]}")
        self.back_button.setEnabled(index > 0 and not self.committed)
        self.next_button.setText(
            "Confirm import" if index == 6 else "Validate" if index == 4 else "Next"
        )
        self.next_button.setEnabled(not self.committed)

    def back(self):
        if not self.worker:
            self._show(max(0, self.stack.currentIndex() - 1))

    def advance(self):
        if self.committed:
            return
        index = self.stack.currentIndex()
        if index == 0:
            path = Path(self.file_path.text())
            self._task(
                lambda: self.service.start(
                    path,
                    self.author,
                    self.cancel_event.is_set,
                    self.progress_changed.emit,
                ),
                self.loaded,
            )
        elif index == 1:
            if not self.attempt or self.sheet.currentText() not in self.attempt.get("tables", {}):
                return
            if "Synthetic" in self.sheet.currentText() and not self.examples_confirmed.isChecked():
                self.status.setText(
                    "Confirm intentional synthetic-example import before continuing"
                )
                return
            self.build_mapping()
            self._show(2)
        elif index == 2:
            self._show(3)
        elif index in {3, 4}:
            if not self.reference_confirmed.isChecked():
                self.status.setText("Confirm the source units/reference interpretation explicitly")
                return
            self.run_validation(4 if index == 3 else 5)
        elif index == 5:
            if not self.validation or not self.validation.get("ready"):
                self.status.setText(
                    "Resolve findings and revalidate. Invalid rows are never silently omitted."
                )
                return
            self.confirm_commit.setChecked(False)
            self.summary.setPlainText(
                json.dumps(
                    {
                        k: self.validation.get(k)
                        for k in (
                            "dataset",
                            "filename",
                            "source_sha256",
                            "batch_id",
                            "sheet",
                            "row_count",
                            "included_count",
                            "excluded_count",
                            "rejected_count",
                            "warnings",
                        )
                    },
                    indent=2,
                )
            )
            self._show(6)
        elif index == 6:
            if not self.confirm_commit.isChecked():
                self.status.setText("Confirm the batch and exclusions before committing")
                return
            self._task(
                lambda: self.service.commit(
                    self.validation,
                    self.author,
                    self.cancel_event.is_set,
                    self.progress_changed.emit,
                ),
                self.committed_result,
            )

    def loaded(self, attempt):
        self.attempt = attempt
        self.sheet.clear()
        self.sheet.addItems(list(attempt.get("tables", {})))
        self.changed.emit()
        if attempt.get("tables"):
            self._show(1)
            self.status.setText(f"Original preserved · SHA-256 {attempt['source_sha256']}")
        else:
            self.validation = attempt
            activities = self.session.activities()
            self.validation["activity_id"] = str(
                next(a.activity_id for a in activities if a.entity_ids == (attempt["batch_id"],))
            )
            self.summary.setPlainText(json.dumps(attempt, indent=2))
            self._show(6)
            self.next_button.setEnabled(False)
            self.status.setText(
                "Failed/cancelled attempt recorded. Generate a diagnostic summary or "
                "findings export."
            )

    def run_validation(self, target=5):
        config = self.config()
        dataset, sheet = self.dataset.currentData(), self.sheet.currentText()
        self._task(
            lambda: self.service.validate(
                self.attempt,
                dataset,
                sheet,
                config,
                self.author,
                self.cancel_event.is_set,
                self.progress_changed.emit,
            ),
            lambda value: self.validated(value, target),
        )

    def validated(self, value, target):
        self.validation = value
        self.report = None
        self.changed.emit()
        self._show(target)
        body = self.stack.widget(target).layout()
        while body.count():
            item = body.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self.preview_table = table_view(
            ["Source row", "Disposition / findings", "Original values", "Normalized values"],
            [
                [
                    r["row"],
                    "EXCLUDED: " + r["reason"]
                    if r["excluded"]
                    else "; ".join(r["errors"]) or "Included",
                    json.dumps(r["raw"], ensure_ascii=False),
                    json.dumps(r["normalized"], ensure_ascii=False),
                ]
                for r in value.get("rows", [])
            ],
        )
        body.addWidget(self.preview_table, 1)
        self.value_details = table_view(["Field (source column)", "Original", "Normalized"], [])
        self.value_details.setMaximumHeight(180)
        body.addWidget(self.value_details)

        def show_values(index, _column=0):
            if index < 0 or index >= len(value.get("rows", [])):
                return
            row = value["rows"][index]
            fields = DATASETS[self.dataset.currentData()].fields
            self.value_details.setRowCount(len(fields))
            for i, field in enumerate(fields):
                source = self.config()["mapping"].get(field.name, "")
                cells = [
                    f"{field.name} ({source or 'unmapped'})",
                    row["raw"].get(source, "<blank>"),
                    row["normalized"].get(field.name),
                ]
                for j, cell in enumerate(cells):
                    self.value_details.setItem(
                        i, j, QTableWidgetItem("<blank>" if cell is None else str(cell))
                    )
            self.value_details.setColumnWidth(0, 280)
            self.value_details.setColumnWidth(1, 310)
            self.value_details.setColumnWidth(2, 310)

        self.preview_table.cellClicked.connect(show_values)
        if value.get("rows"):
            show_values(0)
        if target == 5:
            self.preview_table.cellDoubleClicked.connect(self.resolve_row)
            instructions = wrapped(
                "Double-click a row to correct values, explicitly revise an existing "
                "ID, or exclude with a reason. Revalidate after resolving. Export all "
                "findings, including excluded/rejected rows, at any time."
            )
            body.addWidget(instructions)
            revalidate = QPushButton("Revalidate resolutions")
            revalidate.clicked.connect(lambda: self.run_validation())
            body.addWidget(revalidate)
            report = QPushButton("Validation summary / export findings")
            report.clicked.connect(self.validation_reports)
            body.addWidget(report)
        self.status.setText(
            f"Rows: {value.get('row_count', 0)} · Included: {value.get('included_count', 0)} · "
            f"Excluded: {value.get('excluded_count', 0)} · "
            f"Rejected: {value.get('rejected_count', 0)}\n" + "; ".join(value.get("errors", []))
        )

    def resolve_row(self, index, _column=0):
        row = self.validation["rows"][index]
        dialog = QDialog(self)
        dialog.setWindowTitle(f"Resolve source row {row['row']}")
        dialog.resize(650, 600)
        layout = QVBoxLayout(dialog)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content = QWidget()
        form = QFormLayout(content)
        original = self.decisions.get(str(row["row"]), {})
        editors = {}
        for field in DATASETS[self.dataset.currentData()].fields:
            raw = row["raw"].get(self.config()["mapping"].get(field.name), "")
            edit = QLineEdit(str(original.get("edits", {}).get(field.name, raw)))
            editors[field.name] = edit
            form.addRow(field.name, edit)
        scroll.setWidget(content)
        layout.addWidget(scroll, 1)
        action = QComboBox()
        action.addItems(["Include as new", "Revise existing record", "Exclude row"])
        reason = QLineEdit(original.get("reason", ""))
        reason.setPlaceholderText("Required reason for corrections/exclusions")
        layout.addWidget(action)
        layout.addWidget(reason)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            edits = {
                key: edit.text()
                for key, edit in editors.items()
                if edit.text() != str(row["raw"].get(self.config()["mapping"].get(key), ""))
            }
            self.decisions[str(row["row"])] = {
                "exclude": action.currentIndex() == 2,
                "action": "revise" if action.currentIndex() == 1 else "new",
                "reason": reason.text(),
                "edits": edits,
            }
            self.validation["ready"] = False
            self.status.setText("Resolution staged. Revalidate before confirming import.")

    def validation_reports(self):
        self.summary.setPlainText(
            "Validation attempt: "
            + self.validation["completion_status"]
            + "\nNo records committed. Use Back to continue resolving issues."
        )
        self._show(6)
        self.next_button.setEnabled(False)

    def committed_result(self, activity):
        self.committed = True
        self.validation["activity_id"] = str(activity.activity_id)
        self.report = None
        self.summary.setPlainText(
            "IMPORT COMMITTED · Draft / unreviewed\n"
            + json.dumps(activity.snapshot.payload["details"]["committed_records"], indent=2)
        )
        self.status.setText(
            "Confirmed records committed transactionally. Generate the completion "
            "PDF / CSV / XLSX. No engineering calculation ran."
        )
        self.next_button.setEnabled(False)
        self.back_button.setEnabled(False)
        self.cancel_button.setText("Close")
        self.changed.emit()

    def generate_report(self):
        if self.validation and self.validation.get("activity_id"):
            activity_id = self.validation["activity_id"]
            format = self.report_format.currentText()
            self._task(
                lambda: self.session.generate_activity_report(
                    activity_id, self.cancel_event.is_set, format
                ),
                self.generated,
            )

    def generated(self, report):
        self.report = report
        self.preview_button.setEnabled(True)
        self.save_button.setEnabled(True)
        self.changed.emit()
        self.next_button.setEnabled(False if self.committed else self.confirm_commit.isChecked())
        self.status.setText(
            "Registered immutable " + report.manifest.format.upper() + " activity artifact"
        )

    def preview_report(self):
        if self.report:
            if self.report.manifest.format == "pdf":
                ReportPreview(self.report.preview_path, self).exec()
            else:
                TablePreview(self.service.preview_export(self.report), self).exec()

    def save_report(self):
        if not self.report:
            return
        format = self.report.manifest.format
        destination, _ = QFileDialog.getSaveFileName(
            self,
            "Save activity artifact",
            self.report.manifest.artifact_name,
            f"{format.upper()} (*.{format})",
        )
        if destination:
            self._task(
                lambda: self.session.export_report(self.report, Path(destination)),
                lambda path: self.status.setText(f"Saved verified copy: {path}"),
            )

    def reject(self):
        if self.worker:
            self.cancel_event.set()
            self.status.setText(
                "Cancellation requested. Waiting for the worker; committed work is preserved."
            )
            return
        if self.attempt and not self.committed:
            self.service.cancel(self.validation or self.attempt, self.author)
            self.changed.emit()
        super().reject()
