"""Native static-test capture and interactive charts; no formulas or SQL."""

import json
from pathlib import Path
from queue import Empty, SimpleQueue
from threading import Event
from uuid import uuid4

from PySide6.QtCharts import QChart, QChartView, QLineSeries, QScatterSeries
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QCursor, QPainter
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLineEdit,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QToolTip,
    QVBoxLayout,
    QWidget,
)

from geopy_lepro.application.construction import demo as construction_demo
from geopy_lepro.application.projects.contracts import ProjectError
from geopy_lepro.application.static_tests import demo
from geopy_lepro.application.static_tests.service import BASE_FIELDS
from geopy_lepro.engineering.piletest_py.static.interpretation import method_registry

from .components.fields import wrapped
from .investigation_widgets import ActivityTools

INSTRUMENT_FIELDS = (
    "id",
    "kind",
    "unit",
    "positive",
    "calibration_status",
    "calibration_attachment_id",
    "valid_from",
    "valid_until",
)
SCHEDULE_FIELDS = (
    "id",
    "event",
    "target_load",
    "load_unit",
    "load_tolerance",
    "minimum_hold_seconds",
    "source",
)
SETUP_FIELDS = (
    "test_id",
    "test_date",
    "pile_age_days",
    "procedure",
    "procedure_edition",
    "reaction_system",
    "reference_frame",
    "reference_id",
    "diameter",
    "length",
    "geometry_unit",
    "reference_level",
    "pile_head_level",
    "pile_toe_level",
    "datum",
    "geometry_source",
)


def fill_table(table, fields, rows):
    table.setColumnCount(len(fields))
    table.setHorizontalHeaderLabels(fields)
    table.setRowCount(len(rows))
    for row, values in enumerate(rows):
        for col, name in enumerate(fields):
            table.setItem(row, col, QTableWidgetItem(str(values.get(name, ""))))


def table_rows(table, fields):
    return [
        {
            name: table.item(row, col).text() if table.item(row, col) else ""
            for col, name in enumerate(fields)
        }
        for row in range(table.rowCount())
    ]


class StaticImportWizard(QDialog):
    def __init__(self, workspace):
        super().__init__(workspace)
        self.workspace = workspace
        self.api = workspace.api
        self.attempt = None
        self.mapping = {}
        self.cancelled = Event()
        self.setWindowTitle("Static readings import · source evidence preserved")
        self.resize(1100, 780)
        layout = QVBoxLayout(self)
        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)
        first = QWidget()
        form = QFormLayout(first)
        self.path = QLineEdit()
        self.sheet = QComboBox()
        choose = QPushButton("Choose CSV/XLSX file…")
        choose.clicked.connect(self.choose)
        form.addRow("Choose source", self.path)
        form.addRow(choose)
        form.addRow("Dataset", wrapped("Top-down static compression readings"))
        form.addRow("Select sheet", self.sheet)
        self.map_button = QPushButton("Select sheet → map columns")
        self.map_button.clicked.connect(self.map_columns)
        form.addRow(self.map_button)
        template = QPushButton("Save blank CSV/XLSX template…")
        template.clicked.connect(workspace.template)
        form.addRow(template)
        self.tabs.addTab(first, "1 File / sheet")
        self.map_widget = QWidget()
        self.map_layout = QFormLayout(self.map_widget)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(self.map_widget)
        self.tabs.addTab(scroll, "2 Mapping / references")
        third = QWidget()
        box = QVBoxLayout(third)
        self.preview = QTableWidget()
        box.addWidget(self.preview)
        self.validate_button = QPushButton("Validate / revalidate explicit row decisions")
        self.validate_button.clicked.connect(self.validate)
        box.addWidget(self.validate_button)
        self.commit_button = QPushButton("Confirm transactional import of included rows")
        self.commit_button.setEnabled(False)
        self.commit_button.clicked.connect(self.commit)
        box.addWidget(self.commit_button)
        self.tabs.addTab(third, "3 Preview / issues / confirm")
        self.status = wrapped(
            "Choose file → dataset/sheet → mapping → "
            "units/references → preview → validate → resolve → "
            "confirm."
        )
        layout.addWidget(self.status)
        self.findings = QPlainTextEdit()
        self.findings.setReadOnly(True)
        self.findings.setMaximumHeight(100)
        layout.addWidget(self.findings)
        cancel = QPushButton("Cancel import")
        cancel.clicked.connect(self.reject)
        layout.addWidget(cancel)
        self.tabs.setTabEnabled(1, False)
        self.tabs.setTabEnabled(2, False)

    def choose(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Choose static-test readings", "", "CSV/XLSX (*.csv *.xlsx)"
        )
        if path:
            self.load_file(Path(path))

    def load_file(self, path):
        self.path.setText(str(path))
        self.status.setText("Preserving source and reading file…")
        self.workspace.task(
            lambda: self.api.start_import(
                self.workspace.setup_record.key, path, self.workspace.author, self.cancelled.is_set
            ),
            self.loaded,
        )

    def loaded(self, attempt):
        self.attempt = attempt
        data = attempt.payload
        self.sheet.clear()
        self.sheet.addItems(data.get("tables", {}))
        self.status.setText("Source state: " + data["state"])
        self.findings.setPlainText(json.dumps(data.get("findings", []), indent=2))
        self.workspace.set_activity(attempt)

    def map_columns(self):
        if not self.attempt or not self.sheet.currentText():
            return
        while self.map_layout.count():
            item = self.map_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        fields = list(BASE_FIELDS) + ["gauge:" + g for g in self.workspace.gauges()]
        self.mapping = {}
        headers = self.attempt.payload["tables"][self.sheet.currentText()].get("headers", [])
        for name in fields:
            combo = QComboBox()
            combo.addItems(["<unmapped>"] + headers)
            if name in headers:
                combo.setCurrentText(name)
            combo.currentIndexChanged.connect(lambda *_: self.commit_button.setEnabled(False))
            self.mapping[name] = combo
            self.map_layout.addRow(name, combo)
        self.decimal = QComboBox()
        self.decimal.addItems(["Choose decimal convention", "dot", "comma"])
        self.map_layout.addRow("Decimal convention (never thousands inference)", self.decimal)
        self.units = QCheckBox(
            "I confirm original load/gauge units and sign "
            "conventions match saved instrument definitions"
        )
        self.references = QCheckBox(
            "I confirm timestamp offsets and measurement references; ISO timestamps only"
        )
        self.synthetic = QCheckBox(
            "I intentionally selected clearly labelled synthetic examples in this synthetic project"
        )
        for w in (self.units, self.references, self.synthetic):
            self.map_layout.addRow(w)
            w.stateChanged.connect(lambda *_: self.commit_button.setEnabled(False))
        self.decimal.currentIndexChanged.connect(lambda *_: self.commit_button.setEnabled(False))
        button = QPushButton("Preview and validate original / normalized values")
        button.clicked.connect(self.validate)
        self.map_layout.addRow(button)
        self.tabs.setTabEnabled(1, True)
        self.tabs.setCurrentIndex(1)

    def config(self):
        decisions = {}
        for row in range(self.preview.rowCount()):
            combo = self.preview.cellWidget(row, 3)
            reason = self.preview.cellWidget(row, 4)
            if combo and combo.currentText() == "exclude":
                decisions[self.preview.item(row, 0).text()] = dict(
                    action="exclude", reason=reason.text()
                )
        return dict(
            mapping={
                k: c.currentText()
                for k, c in self.mapping.items()
                if c.currentText() != "<unmapped>"
            },
            decimal=self.decimal.currentText(),
            units_confirmed=self.units.isChecked(),
            references_confirmed=self.references.isChecked(),
            synthetic_examples_confirmed=self.synthetic.isChecked(),
            decisions=decisions,
        )

    def validate(self):
        try:
            config = self.config()
            sheet = self.sheet.currentText()
            self.workspace.task(
                lambda: self.api.validate_import(
                    self.attempt.key, sheet, config, self.workspace.author
                ),
                self.validated,
            )
        except (ValueError, ProjectError) as error:
            self.status.setText(str(error))

    def validated(self, record):
        self.attempt = record
        data = record.payload
        self.validated_config = data["configuration"]
        self.preview.setColumnCount(5)
        self.preview.setHorizontalHeaderLabels(
            ["Original row", "Original cells", "Normalized values", "Decision", "Exclusion reason"]
        )
        rows = data["source_rows"]
        self.preview.setRowCount(len(rows))
        included = iter(data["normalized_preview"])
        for index, row in enumerate(rows):
            normalized = None if row["excluded"] else next(included, None)
            for col, value in enumerate(
                (row["row"], json.dumps(row["original"]), json.dumps(normalized))
            ):
                self.preview.setItem(index, col, QTableWidgetItem(str(value)))
            choice = QComboBox()
            choice.addItems(["include", "exclude"])
            choice.setCurrentText("exclude" if row["excluded"] else "include")
            reason = QLineEdit(row.get("reason", ""))
            choice.currentIndexChanged.connect(lambda *_: self.commit_button.setEnabled(False))
            reason.textChanged.connect(lambda *_: self.commit_button.setEnabled(False))
            self.preview.setCellWidget(index, 3, choice)
            self.preview.setCellWidget(index, 4, reason)
        self.findings.setPlainText(json.dumps(data["findings"], indent=2))
        self.status.setText(
            "Validation ready: "
            + str(data["ready"])
            + "; invalid included rows block confirmation. No silent row exclusion."
        )
        self.commit_button.setEnabled(data["ready"])
        self.tabs.setTabEnabled(2, True)
        self.tabs.setCurrentIndex(2)
        self.workspace.set_activity(record)

    def commit(self):
        if self.config() != self.validated_config:
            self.status.setText("Mapping/decisions changed; revalidate first")
            return
        self.workspace.task(
            lambda: self.api.commit(self.attempt.key, self.workspace.author, self.cancelled.is_set),
            self.committed,
        )

    def committed(self, record):
        self.attempt = self.api.repository.read_record(self.attempt.key)
        self.workspace.refresh_raw()
        self.workspace.set_activity(record)
        self.accept()

    def reject(self):
        self.cancelled.set()
        if self.attempt and self.attempt.payload.get("state") not in {"committed", "cancelled"}:
            data = self.attempt.payload
            data.update(state="cancelled", ready=False)
            self.api.repository.static_save(
                self.attempt.key, "import", data, self.attempt.revision, self.workspace.author
            )
        super().reject()


class StaticTestWorkspace(QWidget):
    def __init__(self, session, author, task, changed, parent=None):
        super().__init__(parent)
        self.session, self.author, self.task, self.changed = session, author, task, changed
        self.api = session.static_tests()
        self.setup_record = None
        self.settings_record = None
        self.requirements_record = None
        self.last_activity = None
        self.run_record = None
        self.result_data = {}
        self.cancelled = Event()
        self.progress_queue = SimpleQueue()
        layout = QVBoxLayout(self)
        layout.addWidget(
            wrapped(
                "Top-down static compression. Procedure, "
                "interpretation and project checks are separate. "
                "SYNTHETIC numerical execution only; no automatic "
                "working load or foundation acceptance. "
                "Uplift/lateral/bidirectional/dynamic/PIT "
                "unavailable."
            )
        )
        row = QHBoxLayout()
        self.register = QComboBox()
        self.register.setMinimumWidth(180)
        self.register.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        row.addWidget(self.register, 1)
        load = QPushButton("Load test")
        load.clicked.connect(self.load_setup)
        row.addWidget(load)
        new = QPushButton("New blank test")
        new.clicked.connect(self.new)
        row.addWidget(new)
        layout.addLayout(row)
        self.demo_button = QPushButton(
            "Prepare clearly labelled SYNTHETIC test fixture (explicit save required)"
        )
        self.demo_button.clicked.connect(self.synthetic)
        layout.addWidget(self.demo_button)
        self.tabs = QTabWidget()
        self.tabs.setMinimumHeight(550)
        layout.addWidget(self.tabs, 1)
        widget = QWidget()
        form = QFormLayout(widget)
        form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
        self.installation = QComboBox()
        self.design = QComboBox()
        self.installation_revision = QLineEdit()
        self.design_revision = QLineEdit()
        form.addRow("Persistent installation UUID", self.installation)
        form.addRow("Selected installation revision", self.installation_revision)
        form.addRow("Pile design UUID", self.design)
        form.addRow("Selected design revision", self.design_revision)
        self.fields = {}
        for key in SETUP_FIELDS:
            field = QLineEdit()
            form.addRow(key.replace("_", " "), field)
            self.fields[key] = field
        self.test_type = QComboBox()
        self.test_type.addItems(
            [
                "unresolved",
                "top_down_compression",
                "uplift (unavailable)",
                "lateral (unavailable)",
                "bidirectional (unavailable)",
            ]
        )
        form.addRow("Test type", self.test_type)
        self.classification = QComboBox()
        self.classification.addItems(["unresolved", "trial_preliminary", "working"])
        form.addRow("Pile classification", self.classification)
        self.schedule_review = QComboBox()
        self.schedule_review.addItems(["unresolved", "draft", "approved"])
        form.addRow("Recorded loading schedule review", self.schedule_review)
        self.instruments = QTableWidget(0, len(INSTRUMENT_FIELDS))
        self.instruments.setHorizontalHeaderLabels(INSTRUMENT_FIELDS)
        self.instruments.setMinimumHeight(190)
        form.addRow("Instrument/calibration register (no assumed units)", self.instruments)
        add = QPushButton("Add instrument")
        add.clicked.connect(lambda: self.instruments.insertRow(self.instruments.rowCount()))
        form.addRow(add)
        self.schedule = QTableWidget(0, len(SCHEDULE_FIELDS))
        self.schedule.setHorizontalHeaderLabels(SCHEDULE_FIELDS)
        self.schedule.setMinimumHeight(190)
        form.addRow("Explicit approved project schedule", self.schedule)
        add = QPushButton("Add scheduled stage")
        add.clicked.connect(lambda: self.schedule.insertRow(self.schedule.rowCount()))
        form.addRow(add)
        attach = QPushButton("Attach original procedure/calibration evidence…")
        attach.clicked.connect(self.attach)
        form.addRow(attach)
        self.attachment_ids = QLineEdit()
        form.addRow("Original attachment UUIDs (comma separated)", self.attachment_ids)
        self.revision_reason = QLineEdit()
        form.addRow("Revision reason for corrections", self.revision_reason)
        self.save_setup_button = QPushButton("Validate and save setup revision")
        self.save_setup_button.clicked.connect(self.save_setup)
        form.addRow(self.save_setup_button)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(widget)
        self.tabs.addTab(scroll, "Setup / evidence")
        readings = QWidget()
        box = QVBoxLayout(readings)
        box.addWidget(
            wrapped(
                "Original readings are read-only. Append new "
                "observations; corrections/zeroes/exclusions belong "
                "to processing decisions."
            )
        )
        self.raw = QTableWidget()
        self.raw.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        box.addWidget(self.raw, 1)
        self.manual_table = QTableWidget()
        box.addWidget(self.manual_table, 1)
        row = QHBoxLayout()
        add = QPushButton("Add manual reading row")
        add.clicked.connect(lambda: self.manual_table.insertRow(self.manual_table.rowCount()))
        row.addWidget(add)
        self.manual_validate = QPushButton("Validate manual batch")
        self.manual_validate.clicked.connect(self.validate_manual)
        row.addWidget(self.manual_validate)
        self.manual_commit = QPushButton("Confirm validated manual batch")
        self.manual_commit.setEnabled(False)
        self.manual_commit.clicked.connect(self.commit_manual)
        row.addWidget(self.manual_commit)
        box.addLayout(row)
        row = QHBoxLayout()
        self.import_button = QPushButton("Import CSV/XLSX readings…")
        self.import_button.clicked.connect(self.open_import)
        row.addWidget(self.import_button)
        template = QPushButton("Save blank CSV/XLSX template…")
        template.clicked.connect(self.template)
        row.addWidget(template)
        box.addLayout(row)
        relink = QPushButton("Revalidate immutable originals against saved current setup")
        relink.clicked.connect(self.revalidate_originals)
        box.addWidget(relink)
        self.tabs.addTab(readings, "Original readings / import")
        fixture = QPushButton("Fill unsaved SYNTHETIC reading/settings/requirement examples")
        fixture.clicked.connect(self.fill_synthetic_readings)
        box.addWidget(fixture)
        process_widget = QWidget()
        box = QVBoxLayout(process_widget)
        box.addWidget(
            wrapped(
                "Explicit gauge method, selected channels, sourced "
                "zero decisions, missing-channel policy and project "
                "thresholds. No engineering defaults."
            )
        )
        self.settings = QPlainTextEdit()
        box.addWidget(self.settings)
        self.save_settings_button = QPushButton(
            "Save processing / interpretation settings revision"
        )
        self.save_settings_button.clicked.connect(self.save_settings)
        box.addWidget(self.save_settings_button)
        box.addWidget(
            wrapped(
                "Separate configured project requirements (sourced "
                "limits; never automatic foundation acceptance)."
            )
        )
        self.requirements = QPlainTextEdit()
        box.addWidget(self.requirements)
        save = QPushButton("Save project requirements revision")
        save.clicked.connect(self.save_requirements)
        box.addWidget(save)
        self.tabs.addTab(process_widget, "Processing / requirements")
        methods = QWidget()
        box = QVBoxLayout(methods)
        self.method = QComboBox()
        self.method.addItems([m["id"] for m in method_registry()])
        box.addWidget(self.method)
        box.addWidget(
            wrapped(
                "Each method requires its own sourced parameters and "
                "explicit reading-ID windows. Davisson offset is not "
                "automatically ultimate; Chin is extrapolated; DeBeer "
                "is fitted yield."
            )
        )
        self.method_configuration = QPlainTextEdit()
        box.addWidget(self.method_configuration)
        row = QHBoxLayout()
        ids = QPushButton("Use selected raw rows as first window")
        ids.clicked.connect(self.selected_window)
        row.addWidget(ids)
        add = QPushButton("Add / replace this method in processing settings")
        add.clicked.connect(self.apply_method)
        row.addWidget(add)
        box.addLayout(row)
        self.tabs.addTab(methods, "Interpretation methods")
        results = QWidget()
        box = QVBoxLayout(results)
        row = QHBoxLayout()
        self.stage = QComboBox()
        self.plot = QComboBox()
        row.addWidget(self.stage)
        row.addWidget(self.plot, 1)
        self.stage.currentIndexChanged.connect(self.populate_plots)
        self.plot.currentIndexChanged.connect(self.draw_plot)
        for label, callback in [
            ("Zoom +", lambda: self.chart_view.chart().zoomIn()),
            ("Zoom −", lambda: self.chart_view.chart().zoomOut()),
            ("Reset", lambda: self.chart_view.chart().zoomReset()),
        ]:
            button = QPushButton(label)
            button.clicked.connect(callback)
            row.addWidget(button)
        box.addLayout(row)
        self.chart_view = QChartView(QChart())
        self.chart_view.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.chart_view.setRubberBand(QChartView.RubberBand.RectangleRubberBand)
        self.chart_view.setMinimumHeight(330)
        box.addWidget(self.chart_view, 1)
        box.addWidget(
            wrapped(
                "Stage selection filters the view; exports render "
                "stored full-test plot specifications with the same "
                "units/sign conventions. Hover points for values; "
                "drag a rectangle to zoom."
            )
        )
        self.details = QPlainTextEdit()
        self.details.setReadOnly(True)
        self.details.setMaximumHeight(170)
        box.addWidget(self.details)
        self.tabs.addTab(results, "Plots / diagnostics / comparison")
        review = QWidget()
        form = QFormLayout(review)
        self.activities = QComboBox()
        self.activities.currentIndexChanged.connect(self.inspect_activity)
        form.addRow("Saved activity / revision", self.activities)
        self.review_target = QComboBox()
        self.review_target.addItems(["submitted", "checked", "approved", "superseded"])
        self.reviewer = QLineEdit()
        self.review_reason = QLineEdit()
        form.addRow("Local review state", self.review_target)
        form.addRow("Named local reviewer", self.reviewer)
        form.addRow("Review reason", self.review_reason)
        review_button = QPushButton("Record local review of selected result (or setup)")
        review_button.clicked.connect(self.review)
        form.addRow(review_button)
        revision = QPushButton(
            "Initiate draft design revision from current locally approved finding"
        )
        revision.clicked.connect(self.initiate_design)
        form.addRow(revision)
        self.tabs.addTab(review, "Review / history")
        row = QHBoxLayout()
        self.run_button = QPushButton("Process saved observations / selected interpretations")
        self.run_button.clicked.connect(self.run)
        row.addWidget(self.run_button)
        cancel = QPushButton("Cancel processing")
        cancel.clicked.connect(self.cancelled.set)
        row.addWidget(cancel)
        layout.addLayout(row)
        self.progress = QProgressBar()
        layout.addWidget(self.progress)
        self.timer = QTimer(self)
        self.timer.setInterval(75)
        self.timer.timeout.connect(self.poll_progress)
        self.status = wrapped("Save a linked setup, then import or append original observations.")
        layout.addWidget(self.status)
        self.reports = ActivityTools(session, task, lambda: self.last_activity, changed)
        layout.addWidget(self.reports)
        self.refresh()

    def gauges(self):
        return (
            [
                i["id"]
                for i in self.setup_record.payload.get("instruments", [])
                if i.get("kind") == "displacement"
            ]
            if self.setup_record
            else []
        )

    def refresh(self):
        for combo, records, label in [
            (
                self.register,
                self.api.records("setup"),
                lambda r: r.payload.get("test_id", r.record_id),
            ),
            (
                self.installation,
                self.session.construction().records("installation"),
                lambda r: r.payload.get("planned", {}).get("id", r.record_id),
            ),
            (
                self.design,
                [r for r in self.session.list_records() if r.kind == "design:input"],
                lambda r: r.payload.get("pile", {}).get("id", r.record_id),
            ),
        ]:
            key = combo.currentData()
            combo.clear()
            for r in records:
                combo.addItem(f"{label(r)} · r{r.revision} / {r.review} / {r.freshness}", r.key)
            combo.setCurrentIndex(max(0, combo.findData(key)))
        key = self.activities.currentData()
        self.activities.blockSignals(True)
        self.activities.clear()
        for a in self.session.activities():
            if a.module == "static_test" and (
                not self.setup_record or self.setup_record.payload["pile_uuid"] in a.entity_ids
            ):
                self.activities.addItem(
                    f"{a.completed_at.isoformat()} · {a.activity_type} · "
                    f"{a.review_status.value}/{a.freshness_status.value}",
                    str(a.activity_id),
                )
        self.activities.setCurrentIndex(max(0, self.activities.findData(key)))
        self.activities.blockSignals(False)

    def new(self):
        self.setup_record = self.settings_record = self.requirements_record = self.run_record = None
        self.last_activity = None
        self.result_data = {}
        for field in self.fields.values():
            field.clear()
        self.revision_reason.clear()
        self.settings.clear()
        self.requirements.clear()
        self.instruments.setRowCount(0)
        self.schedule.setRowCount(0)
        self.raw.setRowCount(0)
        self.manual_table.setRowCount(0)
        self.installation_revision.clear()
        self.design_revision.clear()
        self.attachment_ids.clear()
        self.test_type.setCurrentIndex(0)
        self.classification.setCurrentIndex(0)
        self.schedule_review.setCurrentIndex(0)

    def populate_setup(self, data):
        for k, f in self.fields.items():
            f.setText(str(data.get(k, "")))
        for combo, key in ((self.installation, "installation_key"), (self.design, "design_key")):
            combo.setCurrentIndex(combo.findData(data.get(key)))
        self.installation_revision.setText(str(data.get("installation_revision", "")))
        self.design_revision.setText(str(data.get("design_revision", "")))
        self.test_type.setCurrentText(data.get("test_type", "unresolved"))
        self.classification.setCurrentText(data.get("classification", "unresolved"))
        self.schedule_review.setCurrentText(data.get("schedule_review", "unresolved"))
        fill_table(self.instruments, INSTRUMENT_FIELDS, data.get("instruments", []))
        fill_table(self.schedule, SCHEDULE_FIELDS, data.get("schedule", []))
        self.attachment_ids.setText(",".join(data.get("attachment_ids", [])))

    def setup_payload(self):
        return dict(
            {k: f.text() for k, f in self.fields.items()},
            installation_key=self.installation.currentData(),
            installation_revision=int(self.installation_revision.text()),
            design_key=self.design.currentData(),
            design_revision=int(self.design_revision.text()),
            test_type=self.test_type.currentText(),
            classification=self.classification.currentText(),
            schedule_review=self.schedule_review.currentText(),
            instruments=table_rows(self.instruments, INSTRUMENT_FIELDS),
            schedule=table_rows(self.schedule, SCHEDULE_FIELDS),
            attachment_ids=[x.strip() for x in self.attachment_ids.text().split(",") if x.strip()],
            revision_reason=self.revision_reason.text(),
        )

    def load_setup(self):
        record = self.session.read_record(self.register.currentData() or "")
        if not record:
            return
        self.setup_record = record
        self.populate_setup(record.payload)
        self.setup_baseline = self.setup_payload()
        self.settings_record = self.api.related(record.key, "settings")
        self.requirements_record = self.api.related(record.key, "requirements")
        self.settings.setPlainText(
            json.dumps(self.settings_record.payload if self.settings_record else {}, indent=2)
        )
        self.requirements.setPlainText(
            json.dumps(
                self.requirements_record.payload if self.requirements_record else {}, indent=2
            )
        )
        self.refresh_raw()
        self.status.setText(
            "Loaded setup: "
            + record.review
            + "/"
            + record.freshness
            + "; findings: "
            + "; ".join(record.payload.get("findings", []))
        )

    def save_setup(self):
        try:
            record = self.api.save(
                "setup",
                self.setup_payload(),
                self.author,
                self.setup_record.key if self.setup_record else None,
                self.setup_record.revision if self.setup_record else 0,
            )
            self.setup_record = record
            self.setup_baseline = self.setup_payload()
            self.refresh()
            self.refresh_raw()
            self.set_activity(record)
            self.status.setText(
                "Saved setup draft; findings: "
                + (
                    "; ".join(record.payload["findings"])
                    or "none structurally identified; not procedure compliance"
                )
            )
        except (ValueError, ProjectError) as error:
            self.status.setText(str(error))

    def refresh_raw(self):
        if not self.setup_record:
            return
        fields = list(BASE_FIELDS) + ["gauge:" + g for g in self.gauges()]
        record = self.api.related(self.setup_record.key, "readings")
        rows = []
        for r in record.payload.get("rows", []) if record else []:
            rows.append(dict(r, **{"gauge:" + g: v for g, v in r.get("gauges", {}).items()}))
        fill_table(self.raw, fields, rows)
        if self.manual_table.columnCount() != len(fields):
            fill_table(self.manual_table, fields, [])

    def revalidate_originals(self):
        if not self.setup_record:
            return
        try:
            record = self.api.revalidate_originals(
                self.setup_record.key, self.author, self.revision_reason.text()
            )
            self.refresh_raw()
            self.set_activity(record)
            self.status.setText(
                "Original values/units preserved; setup link revalidated explicitly"
            )
        except ProjectError as error:
            self.status.setText(str(error))

    def validate_manual(self):
        if not self.setup_record:
            return
        fields = list(BASE_FIELDS) + ["gauge:" + g for g in self.gauges()]
        rows = table_rows(self.manual_table, fields)
        for r in rows:
            r["gauges"] = {g: r.pop("gauge:" + g) for g in self.gauges()}
        self.task(
            lambda: self.api.manual(self.setup_record.key, rows, self.author), self.manual_validated
        )

    def manual_validated(self, record):
        self.manual_attempt = record
        self.manual_commit.setEnabled(record.payload["ready"])
        self.manual_snapshot = table_rows(
            self.manual_table, list(BASE_FIELDS) + ["gauge:" + g for g in self.gauges()]
        )
        self.details.setPlainText(json.dumps(record.payload, indent=2))
        self.tabs.setCurrentIndex(4)
        self.set_activity(record)
        self.status.setText(
            "Manual preview ready: "
            + str(record.payload["ready"])
            + "; inspect original and normalized values before confirmation"
        )

    def commit_manual(self):
        if (
            table_rows(self.manual_table, list(BASE_FIELDS) + ["gauge:" + g for g in self.gauges()])
            != self.manual_snapshot
        ):
            self.status.setText("Manual draft changed; revalidate")
            return
        self.task(
            lambda: self.api.commit(self.manual_attempt.key, self.author), self.manual_committed
        )

    def manual_committed(self, record):
        self.manual_commit.setEnabled(False)
        self.manual_table.setRowCount(0)
        self.refresh_raw()
        self.set_activity(record)

    def open_import(self):
        if self.setup_record:
            StaticImportWizard(self).exec()
        else:
            self.status.setText("Save a test setup before import")

    def template(self):
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Save static reading template",
            "Static_Readings_v1.xlsx",
            "XLSX (*.xlsx);;CSV (*.csv)",
        )
        if path:
            self.task(
                lambda: self.api.files.template(Path(path), self.gauges() or ["G1", "G2"]),
                lambda p: self.status.setText("Blank template saved: " + str(p)),
            )

    def save_settings(self):
        self.save_configuration("settings", self.settings)

    def save_requirements(self):
        self.save_configuration("requirements", self.requirements)

    def save_configuration(self, kind, editor):
        if not self.setup_record:
            return
        try:
            data = json.loads(editor.toPlainText())
            data.update(
                setup_key=self.setup_record.key, revision_reason=self.revision_reason.text()
            )
            current = self.api.related(self.setup_record.key, kind)
            record = self.api.save(
                kind,
                data,
                self.author,
                current.key if current else None,
                current.revision if current else 0,
            )
            if kind == "settings":
                self.settings_record = record
            else:
                self.requirements_record = record
            editor.setPlainText(json.dumps(record.payload, indent=2))
            self.set_activity(record)
            self.status.setText("Saved explicit " + kind + " revision")
        except (ValueError, ProjectError) as error:
            self.status.setText(str(error))

    def selected_window(self):
        try:
            data = json.loads(self.method_configuration.toPlainText() or "{}")
        except ValueError:
            data = {}
        ids = [
            self.raw.item(row, 0).text()
            for row in sorted({i.row() for i in self.raw.selectedIndexes()})
        ]
        data.update(method=self.method.currentText(), window_ids=ids)
        self.method_configuration.setPlainText(json.dumps(data, indent=2))

    def apply_method(self):
        try:
            data = json.loads(self.method_configuration.toPlainText())
            data["method"] = self.method.currentText()
            settings = json.loads(self.settings.toPlainText() or "{}")
            settings["interpretations"] = [
                m for m in settings.get("interpretations", []) if m.get("method") != data["method"]
            ] + [data]
            self.settings.setPlainText(json.dumps(settings, indent=2))
            self.status.setText(
                "Method selections are unsaved; save processing settings explicitly"
            )
        except ValueError as error:
            self.status.setText(str(error))

    def run(self):
        if not self.setup_record:
            return
        try:
            if {k: v for k, v in self.setup_payload().items() if k != "revision_reason"} != {
                k: v for k, v in self.setup_baseline.items() if k != "revision_reason"
            }:
                raise ProjectError("Unsaved setup edits: save before processing")
            current = self.api.related(self.setup_record.key, "settings")
            if not current or json.loads(self.settings.toPlainText()) != current.payload:
                raise ProjectError("Save explicit processing/method selections before running")
            requirements = self.api.related(self.setup_record.key, "requirements")
            if json.loads(self.requirements.toPlainText() or "{}") != (
                requirements.payload if requirements else {}
            ):
                raise ProjectError("Save project requirement edits before processing")
            setup_key = self.setup_record.key
            self.cancelled.clear()
            self.timer.start()
            self.task(
                lambda: self.api.run(
                    setup_key,
                    self.author,
                    self.cancelled.is_set,
                    lambda done, total: self.progress_queue.put((done, total)),
                ),
                self.finished,
            )
        except (ValueError, ProjectError) as error:
            self.status.setText(str(error))

    def poll_progress(self):
        try:
            while True:
                done, total = self.progress_queue.get_nowait()
                self.progress.setMaximum(max(1, total))
                self.progress.setValue(done)
        except Empty:
            pass

    def finished(self, activity):
        self.timer.stop()
        self.last_activity = activity.activity_id
        self.run_record = next(
            (r for r in self.api.records("run") if r.record_id in activity.entity_ids), None
        )
        self.show_result(activity.snapshot.payload["details"].get("result", {}))
        self.tabs.setCurrentIndex(4)
        self.status.setText(
            "Execution: "
            + activity.execution_status.value
            + "; interpretation and engineering acceptance remain separate"
        )
        self.refresh()
        self.changed()

    def show_result(self, result):
        self.result_data = result
        self.details.setPlainText(json.dumps(result, indent=2))
        self.stage.blockSignals(True)
        self.stage.clear()
        self.stage.addItem("Full test", "all")
        for stage in result.get("stage_plots", {}):
            self.stage.addItem(stage, stage)
        self.stage.blockSignals(False)
        self.populate_plots()

    def populate_plots(self, *_):
        self.current_specs = (
            self.result_data.get("plots", [])
            if self.stage.currentData() == "all"
            else self.result_data.get("stage_plots", {}).get(self.stage.currentData(), [])
        )
        self.plot.blockSignals(True)
        self.plot.clear()
        self.plot.addItems([p["title"] for p in self.current_specs])
        self.plot.blockSignals(False)
        self.draw_plot()

    def draw_plot(self, *_):
        chart = QChart()
        index = self.plot.currentIndex()
        if 0 <= index < len(getattr(self, "current_specs", [])):
            spec = self.current_specs[index]
            self.current_plot_spec = spec
            chart.setTitle(spec["title"])
            for data in spec["series"]:
                series = QScatterSeries() if data.get("scatter") else QLineSeries()
                series.setName(data["label"])
                if hasattr(series, "setPointsVisible"):
                    series.setPointsVisible(True)
                for point in data["points"]:
                    series.append(float(point[0]), float(point[1]))
                series.hovered.connect(
                    lambda point, state: (
                        QToolTip.showText(QCursor.pos(), f"x={point.x():.8g}, y={point.y():.8g}")
                        if state
                        else QToolTip.hideText()
                    )
                )
                chart.addSeries(series)
            chart.createDefaultAxes()
            for axis in chart.axes(Qt.Orientation.Horizontal):
                axis.setTitleText(spec["xlabel"])
            for axis in chart.axes(Qt.Orientation.Vertical):
                axis.setTitleText(spec["ylabel"])
                axis.setReverse(bool(spec.get("positive_down")))
        old = self.chart_view.chart()
        self.chart_view.setChart(chart)
        if old:
            old.deleteLater()

    def set_activity(self, record):
        activity = next(
            (a for a in self.session.activities() if record.record_id in a.entity_ids), None
        )
        if activity:
            self.last_activity = activity.activity_id
        self.refresh()
        self.changed()

    def inspect_activity(self, *_):
        key = self.activities.currentData()
        activity = next((a for a in self.session.activities() if str(a.activity_id) == key), None)
        if not activity:
            return
        self.last_activity = activity.activity_id
        details = activity.snapshot.payload["details"]
        self.details.setPlainText(json.dumps(details, indent=2))
        self.tabs.setCurrentIndex(4)
        self.run_record = None
        if details.get("result"):
            self.show_result(details["result"])
            self.run_record = next(
                (r for r in self.api.records("run") if r.record_id in activity.entity_ids), None
            )

    def review(self):
        record = self.run_record or self.setup_record
        if not record:
            return
        try:
            updated = self.api.review(
                record.key,
                record.revision,
                self.review_target.currentText(),
                self.reviewer.text(),
                self.review_reason.text(),
            )
            if record.kind == "static:run":
                self.run_record = updated
            else:
                self.setup_record = updated
            self.set_activity(updated)
            self.status.setText(
                "Local review recorded: " + updated.review + "; no foundation certification"
            )
        except ProjectError as error:
            self.status.setText(str(error))

    def initiate_design(self):
        if not self.run_record:
            return
        try:
            record = self.api.initiate_design_revision(
                self.run_record.key, self.reviewer.text(), self.review_reason.text()
            )
            self.status.setText(
                "New draft design revision " + str(record.revision) + "; prior prediction preserved"
            )
            self.refresh()
        except (ValueError, ProjectError) as error:
            self.status.setText(str(error))

    def attach(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Attach original calibration/procedure evidence"
        )
        if path:
            self.task(
                lambda: self.session.add_attachment(Path(path), self.author),
                lambda a: self.attachment_ids.setText(
                    ",".join(filter(None, [self.attachment_ids.text(), a["attachment_id"]]))
                ),
            )

    def synthetic(self):
        if not self.session.read_record("project").payload.get("synthetic"):
            self.status.setText("Synthetic fixtures unavailable in live projects")
            return
        self.new()
        designs = [r for r in self.session.list_records() if r.kind == "design:input"]
        design = (
            designs[0]
            if designs
            else self.session.design_save(
                "design:input:" + str(uuid4()),
                dict(
                    pile=dict(
                        id="SYN-ST-P1",
                        diameter=0.6,
                        length=10,
                        head_level=10,
                        toe_level=0,
                        unit="m",
                        datum="SYN datum",
                    ),
                    dependencies={},
                    findings=["SYN test geometry fixture; no approved design calculation"],
                ),
                0,
                self.author,
            )
        )
        installed = next(
            (
                r
                for r in self.session.construction().records("installation")
                if r.payload["design_uuid"] == design.record_id
            ),
            None,
        )
        if not installed:
            data = construction_demo.installation(design)
            data["actual"]["diameter"] = design.payload["pile"]["diameter"]
            installed = self.session.construction().save("installation", data, self.author)
        self.refresh()
        self.populate_setup(demo.setup(installed, design, ""))
        self.status.setText(
            "Unsaved SYNTHETIC setup. Attach synthetic "
            "calibration evidence and supply its UUID for each "
            "instrument, then save. No site records are invented."
        )

    def fill_synthetic_readings(self):
        if not self.setup_record or not self.session.read_record("project").payload.get(
            "synthetic"
        ):
            return
        self.settings.setPlainText(json.dumps(demo.settings(self.setup_record.key), indent=2))
        self.requirements.setPlainText(
            json.dumps(demo.requirements(self.setup_record.key), indent=2)
        )
        self.method_configuration.setPlainText(
            json.dumps(demo.settings(self.setup_record.key)["interpretations"][0], indent=2)
        )
        fields = list(BASE_FIELDS) + ["gauge:" + g for g in self.gauges()]
        fill_table(
            self.manual_table,
            fields,
            [dict(r, **{"gauge:" + g: v for g, v in r["gauges"].items()}) for r in demo.readings()],
        )
