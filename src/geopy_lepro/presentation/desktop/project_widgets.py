"Storage-facing forms and lists. No SQL or concrete storage implementation imports."

from pathlib import Path

from PySide6.QtCore import QThread, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from .components.fields import wrapped
from .components.report_actions import ReportActions


class StorageTask(QThread):
    completed = Signal(object)
    failed = Signal(object)

    def __init__(self, function, parent):
        super().__init__(parent)
        self.function = function

    def run(self):
        try:
            self.completed.emit(self.function())
        except Exception as exc:
            self.failed.emit(exc)


class NewProjectDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("New project · Draft storage")
        self.resize(620, 570)
        layout = QVBoxLayout(self)
        layout.addWidget(
            wrapped(
                "Create a local .ngfproj directory. Synthetic defaults demonstrate storage only. "
                "Incomplete design-basis fields remain unresolved; "
                "no engineering checks are enabled."
            )
        )
        self.fields = {}
        form = QFormLayout()
        defaults = {
            "name": "Synthetic storage demonstration",
            "code": "SYN-003",
            "site": "Synthetic site",
            "state": "Not established",
            "author": "Local operator (unverified)",
            "coordinate_reference": "Unresolved",
            "vertical_datum": "Unresolved",
            "authority": "Not established",
            "folder": str(Path.home() / "Documents" / "GeoPy.lePRO Projects" / "SYN-003.ngfproj"),
        }
        for key, value in defaults.items():
            edit = QLineEdit(value)
            edit.setAccessibleName(key.replace("_", " "))
            self.fields[key] = edit
            label = QLabel(key.replace("_", " ").title())
            label.setBuddy(edit)
            form.addRow(label, edit)
        layout.addLayout(form)
        choose = QPushButton("Choose project directory location...")
        choose.clicked.connect(self.choose_location)
        layout.addWidget(choose)
        self.synthetic = QCheckBox("Synthetic project / demonstration data")
        self.synthetic.setChecked(True)
        layout.addWidget(self.synthetic)
        layout.addWidget(
            wrapped(
                "Units: SI · Timezone: Africa/Lagos · Review: Draft · "
                "Engineering execution: Not run. "
                "Use local storage, outside live network/cloud-sync folders.",
                "muted",
            )
        )
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText("Create project")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def choose_location(self):
        folder = QFileDialog.getExistingDirectory(
            self, "Choose the parent folder for a new project"
        )
        if folder:
            code = self.fields["code"].text().strip()
            safe = "".join(c for c in code if c.isalnum() or c in "-_ ") or "Project"
            self.fields["folder"].setText(str(Path(folder) / f"{safe}.ngfproj"))

    def values(self):
        metadata = {
            key: value.text().strip()
            for key, value in self.fields.items()
            if key not in {"folder", "author"}
        }
        metadata.update(synthetic=self.synthetic.isChecked(), units="SI", timezone="Africa/Lagos")
        return Path(self.fields["folder"].text()), metadata, self.fields["author"].text().strip()

    def accept(self):
        if any(not self.fields[key].text().strip() for key in ("name", "code", "author", "folder")):
            QMessageBox.warning(
                self, "Required fields", "Name, code, author and directory are required."
            )
            return
        super().accept()


class ProjectDetailsPage(QScrollArea):
    changed = Signal(str, object)
    backup_settings_requested = Signal(object)
    backup_requested = Signal()
    export_requested = Signal()
    auto_backup_requested = Signal()

    def __init__(self, metadata, basis, config, parent=None):
        super().__init__(parent)
        self.setWidgetResizable(True)
        self.loading = True
        body = QWidget()
        self.setWidget(body)
        layout = QVBoxLayout(body)
        layout.addWidget(
            wrapped(
                "Durable draft records · Metadata and basis are saved "
                "as separate versioned records. "
                "Typing or autosaving never approves a basis or runs an engineering method.",
                "caution",
            )
        )
        self.metadata_fields = self._form(
            layout, "Project metadata", metadata, ("name", "code", "site", "state"), "project"
        )
        self.basis_fields = self._form(
            layout,
            "Design basis (draft)",
            basis,
            ("coordinate_reference", "vertical_datum", "authority", "units", "timezone", "notes"),
            "design_basis",
        )
        self.standards = QPlainTextEdit("\n".join(basis.get("standards", [])))
        self.standards.setPlaceholderText(
            "One exact adopted reference/edition per line; blank = not adopted"
        )
        self.standards.setAccessibleName("Draft standards references; not approved")
        self.standards.setMaximumHeight(100)
        layout.addWidget(QLabel("Standards references / editions (draft; no factors supplied)"))
        layout.addWidget(self.standards)
        self.standards.textChanged.connect(lambda: self._changed("design_basis"))
        self.report_actions = ReportActions("Project draft")
        layout.addWidget(self.report_actions)
        group = QGroupBox("Automatic backups · same-disk copies are not disaster recovery")
        form = QFormLayout(group)
        self.backup_enabled = QCheckBox("Enabled")
        self.backup_enabled.setChecked(config["enabled"])
        self.backup_interval = QSpinBox()
        self.backup_interval.setRange(1, 1440)
        self.backup_interval.setSuffix(" minutes")
        self.backup_interval.setValue(int(config["interval_minutes"]))
        self.backup_retention = QSpinBox()
        self.backup_retention.setRange(1, 100)
        self.backup_retention.setValue(int(config["retain"]))
        self.backup_folder = QLineEdit(config["folder"])
        form.addRow("Schedule", self.backup_enabled)
        form.addRow("Interval", self.backup_interval)
        form.addRow("Automatic copies retained", self.backup_retention)
        form.addRow("Backup directory (outside project)", self.backup_folder)
        for text, callback in (
            ("Apply backup settings", self.apply_backup_settings),
            ("Create manual backup...", self.backup_requested.emit),
            ("Export .ngfpack...", self.export_requested.emit),
            ("Run automatic backup now", self.auto_backup_requested.emit),
        ):
            button = QPushButton(text)
            button.clicked.connect(callback)
            form.addRow(button)
        layout.addWidget(group)
        layout.addStretch()
        self.loading = False

    def _form(self, layout, title, values, keys, scope):
        group = QGroupBox(title)
        form = QFormLayout(group)
        fields = {}
        for key in keys:
            field = QLineEdit(str(values.get(key, "")))
            field.setAccessibleName(f"{title}: {key.replace('_', ' ')}")
            fields[key] = field
            label = QLabel(key.replace("_", " ").title())
            label.setBuddy(field)
            form.addRow(label, field)
            field.textEdited.connect(lambda _text, name=scope: self._changed(name))
        layout.addWidget(group)
        return fields

    def payload(self, key):
        fields = self.metadata_fields if key == "project" else self.basis_fields
        values = {name: field.text() for name, field in fields.items()}
        if key == "design_basis":
            values["standards"] = [
                line.strip() for line in self.standards.toPlainText().splitlines() if line.strip()
            ]
        return values

    def _changed(self, key):
        if not self.loading:
            self.changed.emit(key, self.payload(key))

    def apply_backup_settings(self):
        self.backup_settings_requested.emit(
            {
                "enabled": self.backup_enabled.isChecked(),
                "interval_minutes": self.backup_interval.value(),
                "retain": self.backup_retention.value(),
                "folder": self.backup_folder.text(),
            }
        )


class AttachmentsPage(QWidget):
    add_requested = Signal()
    copy_requested = Signal(object)

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.addWidget(
            wrapped(
                "Immutable original bytes · SHA-256 verified · "
                "New attachments receive persistent UUIDs. "
                "The external source file is never modified. Raw files are not executed or parsed."
            )
        )
        self.items = QListWidget()
        self.items.setAccessibleName("Project attachment originals")
        layout.addWidget(self.items, 1)
        row = QHBoxLayout()
        self.add_button = QPushButton("Add attachment...")
        self.copy_button = QPushButton("Save verified attachment copy...")
        self.add_button.clicked.connect(self.add_requested)
        self.copy_button.clicked.connect(self.copy_selected)
        row.addWidget(self.add_button)
        row.addWidget(self.copy_button)
        layout.addLayout(row)
        layout.addWidget(
            wrapped(
                "See Reports for attachment and recovery activity summaries. "
                "Pending operation journals are recovered when the project opens.",
                "muted",
            )
        )
        self.attachments = []

    def populate(self, entries):
        self.attachments = list(entries)
        self.items.clear()
        for entry in entries:
            self.items.addItem(
                f"{entry['name']} · {entry['size']} bytes\n"
                f"UUID {entry['attachment_id']}\nSHA-256 {entry['sha256']}"
            )
        if entries:
            self.items.setCurrentRow(0)
        self.copy_button.setEnabled(bool(entries))

    def copy_selected(self):
        row = self.items.currentRow()
        if 0 <= row < len(self.attachments):
            self.copy_requested.emit(self.attachments[row])


class ProjectReportsPage(QWidget):
    generate_requested = Signal(object)
    preview_requested = Signal(object)
    save_requested = Signal(object)
    csv_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.addWidget(
            wrapped(
                "Project storage activities · Draft PDF summaries use recorded snapshots, "
                "never current forms or future engineering calculations. "
                "Old reports remain immutable."
            )
        )
        layout.addWidget(QLabel("Completed activities · newest first"))
        self.activities_list = QListWidget()
        self.activities_list.setMinimumHeight(85)
        self.activities_list.setAccessibleName("Completed project activities")
        layout.addWidget(self.activities_list, 1)
        self.generate_button = QPushButton("Generate report")
        self.format = QComboBox()
        self.format.addItems(["pdf", "csv", "xlsx", "png", "svg", "zip"])
        self.format.setToolTip("PDF summaries; supported CSV/XLSX tables and PNG/SVG figures")
        layout.addWidget(self.format)
        self.generate_button.clicked.connect(self.generate_selected)
        layout.addWidget(self.generate_button)
        self.cancel_button = QPushButton("Cancel report generation")
        self.cancel_button.setEnabled(False)
        layout.addWidget(self.cancel_button)
        layout.addWidget(QLabel("Registered artifacts · historical issue status retained"))
        self.report_list = QListWidget()
        self.report_list.setMinimumHeight(85)
        self.report_list.setAccessibleName("Registered project activity artifacts")
        layout.addWidget(self.report_list, 1)
        row = QHBoxLayout()
        self.preview_button = QPushButton("Preview")
        self.save_button = QPushButton("Save As...")
        self.csv_button = QPushButton("Save activity register (CSV)...")
        self.open_button = QPushButton("Open last saved copy")
        self.open_button.setEnabled(False)
        self.folder_button = QPushButton("Show saved folder")
        self.folder_button.setEnabled(False)
        self.preview_button.clicked.connect(lambda: self._selected_report(self.preview_requested))
        self.save_button.clicked.connect(lambda: self._selected_report(self.save_requested))
        self.csv_button.clicked.connect(self.csv_requested)
        for button in (self.preview_button, self.save_button, self.csv_button):
            row.addWidget(button)
        layout.addLayout(row)
        layout.addWidget(self.open_button)
        layout.addWidget(self.folder_button)
        self.activities = []
        self.reports = []
        self.report_list.currentRowChanged.connect(self.update_buttons)
        self.activities_list.currentRowChanged.connect(self.update_buttons)
        self.update_buttons()

    def populate(self, activities, reports):
        self.activities = list(activities)
        self.reports = list(reports)
        self.activities_list.clear()
        self.report_list.clear()
        current_states = {str(item.activity_id): item.freshness_status.value for item in activities}
        for item in activities:
            details = item.snapshot.payload.get("details", {})
            self.activities_list.addItem(
                f"{details.get('dataset', item.module)} · {item.activity_type} · "
                f"{details.get('filename', '')} · Revision {item.result_revision} · "
                f"{item.completed_at:%Y-%m-%d %H:%M} UTC\n"
                f"{item.activity_id} · {item.author} · {item.execution_status} / "
                f"{item.review_status} / {item.freshness_status}"
            )
        for report in reports:
            item = report.manifest.activity
            self.report_list.addItem(
                f"{item.activity_type} · {report.manifest.format.upper()} · "
                f"{report.manifest.report_id}\n"
                f"Issued: {item.review_status}/{item.freshness_status} · "
                "Relative to current inputs: "
                f"{current_states.get(str(item.activity_id), 'unknown')}"
            )
        if activities:
            self.activities_list.setCurrentRow(0)
        if reports:
            self.report_list.setCurrentRow(0)
        self.update_buttons()

    def update_buttons(self, *_):
        from geopy_lepro.application.reports.contracts import available_formats

        index = self.activities_list.currentRow()
        if 0 <= index < len(self.activities):
            previous = self.format.currentText()
            self.format.clear()
            formats = available_formats(self.activities[index])
            self.format.addItems(formats)
            self.format.setCurrentText(previous if previous in formats else "pdf")
        self.generate_button.setEnabled(self.activities_list.currentRow() >= 0)
        selected = self.report_list.currentRow() >= 0
        self.preview_button.setEnabled(selected)
        self.save_button.setEnabled(selected)

    def generate_selected(self):
        row = self.activities_list.currentRow()
        if row >= 0:
            self.generate_requested.emit(self.activities[row].activity_id)

    def _selected_report(self, signal):
        row = self.report_list.currentRow()
        if row >= 0:
            signal.emit(self.reports[row])
