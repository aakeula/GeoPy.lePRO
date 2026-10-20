"""Native investigation/ground-model widgets. All validation/calculation/storage uses ports."""

import json
from pathlib import Path
from threading import Event
from uuid import uuid4

from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices, QPixmap
from PySide6.QtSvgWidgets import QSvgWidget
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from geopy_lepro.application.investigation.demo import (
    synthetic_model,
    synthetic_spt_configuration,
    synthetic_water,
)
from geopy_lepro.engineering.registry import correlation_registry, investigation_methods

from .app import ReportPreview
from .components.fields import wrapped
from .import_wizard import TablePreview


def preview_artifact(report, session, parent):
    format = report.manifest.format
    if format == "pdf":
        ReportPreview(report.preview_path, parent).exec()
    elif format in {"csv", "xlsx", "zip"}:
        TablePreview(session.imports().preview_export(report), parent).exec()
    else:
        dialog = QDialog(parent)
        dialog.setWindowTitle("Registered figure preview · " + format.upper())
        dialog.resize(920, 800)
        layout = QVBoxLayout(dialog)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        if format == "svg":
            widget = QSvgWidget(str(report.artifact_path))
            widget.setMinimumSize(900, 950)
        else:
            widget = QLabel()
            widget.setPixmap(QPixmap(str(report.artifact_path)))
        scroll.setWidget(widget)
        layout.addWidget(scroll)
        dialog.exec()


class ActivityTools(QWidget):
    def __init__(self, session, task, activity_provider, changed, parent=None):
        super().__init__(parent)
        self.session, self.task, self.activity_provider, self.changed = (
            session,
            task,
            activity_provider,
            changed,
        )
        self.cancelled = Event()
        self.report = None
        self.saved = None
        layout = QVBoxLayout(self)
        row = QHBoxLayout()
        self.format = QComboBox()
        self.format.addItems(["pdf", "csv", "xlsx", "png", "svg", "zip"])
        self.generate = QPushButton("Generate report / figure")
        self.cancel = QPushButton("Cancel generation")
        self.cancel.clicked.connect(self.cancelled.set)
        self.preview = QPushButton("Preview")
        self.save = QPushButton("Save As...")
        self.open = QPushButton("Open saved file")
        self.folder = QPushButton("Show save folder")
        self.generate.clicked.connect(self.generate_report)
        self.preview.clicked.connect(
            lambda: preview_artifact(self.report, self.session, self) if self.report else None
        )
        self.save.clicked.connect(self.save_report)
        self.open.clicked.connect(
            lambda: (
                QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.saved)))
                if self.saved
                else None
            )
        )
        self.folder.clicked.connect(
            lambda: (
                QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.saved.parent)))
                if self.saved
                else None
            )
        )
        for item in (self.format, self.generate, self.cancel, self.preview, self.save):
            row.addWidget(item)
        layout.addLayout(row)
        second = QHBoxLayout()
        second.addWidget(self.open)
        second.addWidget(self.folder)
        layout.addLayout(second)
        self.status = wrapped(
            "Select a saved activity. Figures require meaningful stored plot data."
        )
        layout.addWidget(self.status)
        self.preview.setEnabled(False)
        self.save.setEnabled(False)
        self.open.setEnabled(False)
        self.folder.setEnabled(False)

    def generate_report(self):
        activity = self.activity_provider()
        if not activity:
            self.status.setText(
                "Save a record, review or run an operation first. No activity exists."
            )
            return
        format = self.format.currentText()
        self.cancelled.clear()
        self.task(
            lambda: self.session.generate_activity_report(activity, self.cancelled.is_set, format),
            self.generated,
        )

    def generated(self, report):
        self.report = report
        self.preview.setEnabled(True)
        self.save.setEnabled(True)
        self.status.setText(
            f"Registered {report.manifest.format.upper()} · "
            f"{report.manifest.activity.review_status} / "
            f"{report.manifest.activity.freshness_status}. "
            "Issued artifact is immutable; compare current status before use."
        )
        self.changed()

    def save_report(self):
        if not self.report:
            return
        report = self.report
        destination, _ = QFileDialog.getSaveFileName(
            self,
            "Save registered activity artifact",
            report.manifest.artifact_name,
            f"{report.manifest.format.upper()} (*.{report.manifest.format})",
        )
        if destination:
            self.task(
                lambda: self.session.export_report(report, Path(destination)), self.saved_copy
            )

    def saved_copy(self, path):
        self.saved = path
        self.open.setEnabled(True)
        self.folder.setEnabled(True)
        self.status.setText(f"Verified copy saved: {path}")


def editable_table(headers):
    table = QTableWidget(0, len(headers))
    table.setHorizontalHeaderLabels(headers)
    table.setAlternatingRowColors(True)
    return table


def set_rows(table, rows):
    table.setRowCount(len(rows))
    for i, row in enumerate(rows):
        for j, value in enumerate(row):
            table.setItem(i, j, QTableWidgetItem(str(value) if value is not None else ""))
    table.resizeColumnsToContents()
    for j in range(table.columnCount()):
        table.setColumnWidth(j, min(280, max(100, table.columnWidth(j))))


def values(table):
    return [
        [table.item(i, j).text() if table.item(i, j) else "" for j in range(table.columnCount())]
        for i in range(table.rowCount())
    ]


def field_form(definitions):
    form = QFormLayout()
    fields = {}
    for key, label in definitions:
        edit = QLineEdit()
        edit.setAccessibleName(label)
        fields[key] = edit
        form.addRow(label, edit)
    return form, fields


class GroundModelWorkspace(QWidget):
    def __init__(self, session, author, task, changed, parent=None):
        super().__init__(parent)
        self.session, self.author, self.task, self.changed = session, author, task, changed
        self.service = session.investigation()
        self.model_record = None
        self.water_record = None
        self.last_activity = None
        layout = QVBoxLayout(self)
        layout.addWidget(
            wrapped(
                "Ground-model scenarios · Local review is attributed but "
                "unauthenticated. Calculation method engineering acceptance "
                "remains pending. Cross-sections are unavailable."
            )
        )
        row = QHBoxLayout()
        self.models = QComboBox()
        self.load_model_button = QPushButton("Load selected ground scenario")
        self.new_model_button = QPushButton("New ground scenario")
        self.demo_button = QPushButton("Load SYNTHETIC workflow inputs")
        self.demo_button.setEnabled(bool(session.read_record("project").payload.get("synthetic")))
        self.load_model_button.clicked.connect(self.load_model)
        self.new_model_button.clicked.connect(self.new_model)
        self.demo_button.clicked.connect(self.load_demo)
        for item in (self.models, self.load_model_button, self.new_model_button, self.demo_button):
            row.addWidget(item)
        layout.addLayout(row)
        self.tabs = QTabWidget()
        layout.addWidget(self.tabs, 1)
        self._model_form()
        self._water_form()
        self._review_form()
        self.status = wrapped(
            "No model selected. Draft records may remain incomplete; "
            "submission is blocked by findings."
        )
        layout.addWidget(self.status)
        self.reports = ActivityTools(session, task, self.activity_id, changed)
        layout.addWidget(self.reports)
        self.refresh()

    def _model_form(self):
        body = QWidget()
        form_layout = QVBoxLayout(body)
        form, self.model_fields = field_form(
            [
                ("name", "Ground scenario name"),
                ("ground_elevation", "Ground elevation"),
                ("length_unit", "Length unit: m / mm / ft"),
                ("vertical_datum", "Vertical datum"),
                ("notes", "Interpretation notes"),
            ]
        )
        form_layout.addLayout(form)
        form_layout.addWidget(
            wrapped(
                "Layers: order is explicit. Enter evidence record keys separated "
                "by commas. Values are never inferred from location or "
                "description."
            )
        )
        self.layers = editable_table(
            [
                "Layer ID",
                "Top depth",
                "Bottom depth",
                "Boundary: observed/interpreted/interpolated",
                "Boundary notes",
                "Evidence record keys",
            ]
        )
        form_layout.addWidget(self.layers)
        buttons = QHBoxLayout()
        for label, callback in (
            ("Add layer", self.add_layer),
            ("Remove layer", self.remove_layer),
            ("Move up", lambda: self.move_layer(-1)),
            ("Move down", lambda: self.move_layer(1)),
        ):
            button = QPushButton(label)
            button.clicked.connect(callback)
            buttons.addWidget(button)
        form_layout.addLayout(buttons)
        form_layout.addWidget(
            wrapped(
                "Separate parameter records: category, source, uncertainty and "
                "notes are required. Select gamma_moist/gamma_sat only for the "
                "chosen total unit weights. Correlated parameters remain labelled "
                "estimates."
            )
        )
        self.parameters = editable_table(
            [
                "Parameter UUID",
                "Layer ID",
                "Name",
                "Category",
                "Value",
                "Unit",
                "Source",
                "Uncertainty",
                "Interpretation notes",
                "Stress role",
                "Evidence keys",
                "Estimate: yes/no",
            ]
        )
        form_layout.addWidget(self.parameters)
        row = QHBoxLayout()
        self.add_parameter_button = QPushButton("Add parameter")
        self.add_parameter_button.clicked.connect(self.add_parameter)
        self.save_model_button = QPushButton("Save draft ground scenario")
        self.save_model_button.clicked.connect(self.save_model)
        row.addWidget(self.add_parameter_button)
        row.addWidget(self.save_model_button)
        form_layout.addLayout(row)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(body)
        self.tabs.addTab(scroll, "Layers and parameters")

    def _water_form(self):
        body = QWidget()
        layout = QVBoxLayout(body)
        self.waters = QComboBox()
        layout.addWidget(self.waters)
        row = QHBoxLayout()
        load = QPushButton("Load selected water scenario")
        load.clicked.connect(self.load_water)
        new = QPushButton("New water scenario")
        new.clicked.connect(self.new_water)
        row.addWidget(load)
        row.addWidget(new)
        layout.addLayout(row)
        form, self.water_fields = field_form(
            [
                ("name", "Water scenario name"),
                ("model", "Condition: hydrostatic/perched/artesian/nonhydrostatic"),
                ("depth", "Water depth below reference ground"),
                ("length_unit", "Depth/elevation unit"),
                ("reference_ground_elevation", "Reference ground elevation"),
                ("vertical_datum", "Vertical datum"),
                ("unit_weight", "Water unit weight"),
                ("unit_weight_unit", "Unit: kN/m3 / N/m3 / pcf"),
                ("source", "Water unit-weight source"),
                ("assumption", "Hydrostatic/model assumptions"),
                ("design_basis", "Separate design scenario rationale"),
                ("observation_links", "Dated groundwater observation record keys"),
            ]
        )
        layout.addLayout(form)
        self.save_water_button = QPushButton("Save draft water scenario for selected ground model")
        self.save_water_button.clicked.connect(self.save_water)
        layout.addWidget(self.save_water_button)
        layout.addWidget(
            wrapped(
                "Observation dates and measurement references are retained in "
                "linked evidence. Saving a design scenario never rewrites measured"
                " observations. Perched/artesian conditions may be recorded but "
                "cannot use the simple hydrostatic solver."
            )
        )
        layout.addStretch()
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(body)
        self.tabs.addTab(scroll, "Groundwater scenarios")

    def _review_form(self):
        body = QWidget()
        layout = QVBoxLayout(body)
        self.review_entity = QComboBox()
        self.review_entity.addItems(["Ground model", "Water scenario"])
        self.review_target = QComboBox()
        self.review_target.addItems(["submitted", "checked", "approved", "superseded"])
        self.reviewer = QLineEdit(self.author)
        self.review_reason = QLineEdit()
        form = QFormLayout()
        form.addRow("Review record", self.review_entity)
        form.addRow("Target state", self.review_target)
        form.addRow("Named local reviewer", self.reviewer)
        form.addRow("Decision reason", self.review_reason)
        layout.addLayout(form)
        self.review_button = QPushButton("Record local review decision")
        self.review_button.clicked.connect(self.review)
        layout.addWidget(self.review_button)
        history = QPushButton("Inspect source / parameter / revision history")
        history.clicked.connect(self.history)
        layout.addWidget(history)
        self.review_details = QPlainTextEdit()
        self.review_details.setReadOnly(True)
        layout.addWidget(self.review_details, 1)
        self.tabs.addTab(body, "Review and history")

    def refresh(self):
        selected = self.model_record.key if self.model_record else None
        self.models.clear()
        for record in self.service.records("model"):
            self.models.addItem(
                f"{record.payload['name']} · r{record.revision} · "
                f"{record.review}/{record.freshness}",
                record.key,
            )
        if selected:
            self.models.setCurrentIndex(self.models.findData(selected))
        selected_water = self.water_record.key if self.water_record else None
        self.waters.clear()
        for record in self.service.records("water"):
            self.waters.addItem(
                f"{record.payload['name']} · r{record.revision} · "
                f"{record.review}/{record.freshness}",
                record.key,
            )
        if selected_water:
            self.waters.setCurrentIndex(self.waters.findData(selected_water))
        self.changed()

    def new_model(self):
        self.model_record = None
        for field in self.model_fields.values():
            field.clear()
        set_rows(self.layers, [])
        set_rows(self.parameters, [])
        self.status.setText("New draft ground scenario. No assumed properties supplied.")

    def new_water(self):
        self.water_record = None
        for field in self.water_fields.values():
            field.clear()

    def add_layer(self):
        rows = values(self.layers)
        rows.append(["", "", "", "", "", ""])
        set_rows(self.layers, rows)

    def remove_layer(self):
        if self.layers.currentRow() >= 0:
            self.layers.removeRow(self.layers.currentRow())

    def move_layer(self, direction):
        rows = values(self.layers)
        index = self.layers.currentRow()
        target = index + direction
        if 0 <= index < len(rows) and 0 <= target < len(rows):
            rows[index], rows[target] = rows[target], rows[index]
            set_rows(self.layers, rows)
            self.layers.selectRow(target)

    def add_parameter(self):
        rows = values(self.parameters)
        rows.append([str(uuid4()), "", "", "", "", "", "", "", "", "", "", "no"])
        set_rows(self.parameters, rows)

    def show_model(self, payload):
        for key, field in self.model_fields.items():
            field.setText(str(payload.get(key, "")))
        set_rows(
            self.layers,
            [
                [
                    layer.get(k, "") if k != "links" else ",".join(layer.get("links", []))
                    for k in ("id", "top", "bottom", "boundary_kind", "boundary_notes", "links")
                ]
                for layer in payload.get("layers", [])
            ],
        )
        rows = []
        for layer in payload.get("layers", []):
            for parameter in layer.get("parameters", []):
                rows.append(
                    [
                        parameter["id"],
                        layer["id"],
                        *[
                            parameter.get(k, "")
                            for k in (
                                "name",
                                "category",
                                "value",
                                "unit",
                                "source",
                                "uncertainty",
                                "notes",
                                "stress_role",
                            )
                        ],
                        ",".join(parameter.get("links", [])),
                        "yes" if parameter.get("estimate") else "no",
                    ]
                )
        set_rows(self.parameters, rows)

    def model_payload(self):
        payload = {key: field.text() for key, field in self.model_fields.items()}
        layers = []
        for identifier, top, bottom, kind, notes, links in values(self.layers):
            layers.append(
                {
                    "id": identifier,
                    "top": top,
                    "bottom": bottom,
                    "boundary_kind": kind,
                    "boundary_notes": notes,
                    "links": [link.strip() for link in links.split(",") if link.strip()],
                    "parameters": [],
                }
            )
        for row in values(self.parameters):
            (
                identifier,
                layer_id,
                name,
                category,
                value,
                unit,
                source,
                uncertainty,
                notes,
                role,
                links,
                estimate,
            ) = row
            parameter = {
                "id": identifier,
                "name": name,
                "category": category,
                "value": value,
                "unit": unit,
                "source": source,
                "uncertainty": uncertainty,
                "notes": notes,
                "stress_role": role,
                "estimate": estimate == "yes",
                "links": [link.strip() for link in links.split(",") if link.strip()],
            }
            targets = [layer for layer in layers if layer["id"] == layer_id]
            if not targets:
                raise ValueError(
                    f"Parameter {identifier} has no matching layer; no row was discarded"
                )
            targets[0]["parameters"].append(parameter)
        return dict(payload, layers=layers)

    def save_model(self):
        try:
            payload = self.model_payload()
        except ValueError as exc:
            self.status.setText(str(exc))
            return
        old = self.model_record
        self.task(
            lambda: self.service.save_model(
                old.key if old else None, payload, old.revision if old else 0, self.author
            ),
            self.model_saved,
        )

    def model_saved(self, record):
        self.model_record = record
        self.show_model(record.payload)
        self.saved(record)

    def saved(self, record):
        self.status.setText(
            f"Saved revision {record.revision} · {record.review}/{record.freshness}\n"
            + "; ".join(record.payload.get("findings", []))
        )
        self.review_details.setPlainText(json.dumps(record.payload, indent=2, ensure_ascii=False))
        self.last_activity = next(
            (a.activity_id for a in self.session.activities() if record.record_id in a.entity_ids),
            None,
        )
        self.refresh()

    def load_model(self):
        key = self.models.currentData()
        if key:
            self.model_record = self.session.read_record(key)
            self.show_model(self.model_record.payload)
            self.saved(self.model_record)

    def show_water(self, payload):
        for key, field in self.water_fields.items():
            value = payload.get(key, "")
            field.setText(",".join(value) if isinstance(value, list) else str(value))

    def load_water(self):
        key = self.waters.currentData()
        if key:
            self.water_record = self.session.read_record(key)
            self.show_water(self.water_record.payload)
            self.saved(self.water_record)

    def save_water(self):
        if not self.model_record:
            self.status.setText("Save/select a ground model first")
            return
        payload = {key: field.text() for key, field in self.water_fields.items()}
        payload["model_key"] = self.model_record.key
        payload["observation_links"] = [
            k.strip() for k in payload["observation_links"].split(",") if k.strip()
        ]
        old = self.water_record
        self.task(
            lambda: self.service.save_water(
                old.key if old else None, payload, old.revision if old else 0, self.author
            ),
            self.water_saved,
        )

    def water_saved(self, record):
        self.water_record = record
        self.show_water(record.payload)
        self.saved(record)

    def review(self):
        record = self.model_record if self.review_entity.currentIndex() == 0 else self.water_record
        if not record:
            self.status.setText("Select a saved model/scenario first")
            return
        target, author, reason = (
            self.review_target.currentText(),
            self.reviewer.text(),
            self.review_reason.text(),
        )
        self.task(
            lambda: self.service.review(record.key, record.revision, target, author, reason),
            self.model_saved if record.kind == "ground:model" else self.water_saved,
        )

    def history(self):
        record = self.model_record if self.review_entity.currentIndex() == 0 else self.water_record
        if record:
            self.review_details.setPlainText(
                json.dumps(self.session.import_record_history(record.record_id), indent=2)
            )

    def load_demo(self):
        self.task(lambda: self.session.seed_investigation_demo(self.author), self.demo_loaded)

    def demo_loaded(self, data):
        self.new_model()
        self.show_model(synthetic_model(data["model_evidence"]))
        self.new_water()
        self.show_water(synthetic_water("", data["water_evidence"]))
        self.status.setText(
            "SYNTHETIC imports recorded. Example model/water forms are unsaved"
            " drafts. Save and review them explicitly."
        )
        self.changed()

    def activity_id(self):
        return self.last_activity


class InvestigationWorkspace(QWidget):
    def __init__(self, session, author, task, changed, parent=None):
        super().__init__(parent)
        self.session, self.author, self.task, self.changed = session, author, task, changed
        self.service = session.investigation()
        self.last_activity = None
        layout = QVBoxLayout(self)
        self.saved_runs = QComboBox()
        self.load_run = QPushButton("Inspect saved result snapshot (no recalculation)")
        self.load_run.clicked.connect(self.inspect_run)
        layout.addWidget(self.saved_runs)
        layout.addWidget(self.load_run)
        self.result_status = wrapped(
            "No result selected. Saved runs retain their original evidence."
        )
        layout.addWidget(self.result_status)
        self.gate = wrapped(
            "SPT/stress kernels: SYNTHETIC verification only. Named "
            "independent engineering review is pending. No production method, "
            "empirical correlation, capacity or settlement solver is enabled."
        )
        layout.addWidget(self.gate)
        self.tabs = QTabWidget()
        layout.addWidget(self.tabs, 1)
        self._spt_form()
        self._stress_form()
        self._log_form()
        self.output_table = QTableWidget()
        self.output_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.output_table.setMinimumHeight(180)
        layout.addWidget(self.output_table)
        self.result = QPlainTextEdit()
        self.result.setReadOnly(True)
        self.result.setMaximumHeight(200)
        layout.addWidget(self.result)
        self.reports = ActivityTools(session, task, lambda: self.last_activity, changed)
        layout.addWidget(self.reports)
        self.refresh()

    def _spt_form(self):
        body = QWidget()
        layout = QVBoxLayout(body)
        self.boreholes = QComboBox()
        layout.addWidget(self.boreholes)
        self.drive = QCheckBox(
            "I explicitly confirm 3x150mm drive convention and this "
            "configuration across selected tests"
        )
        layout.addWidget(self.drive)
        form, self.spt_fields = field_form(
            [
                ("energy_value", "Energy ratio value"),
                ("energy_unit", "Energy unit: percent / fraction"),
                ("energy_source", "Energy source / calibration evidence"),
                ("energy_override_reason", "Reason for any change from recorded energy"),
            ]
        )
        layout.addLayout(form)
        self.test_filter = QLineEdit()
        self.test_filter.setPlaceholderText("Optional exact test ID; required for normalization")
        layout.addWidget(self.test_filter)
        self.factors = editable_table(["Factor", "Value", "Source", "Assumptions"])
        set_rows(self.factors, [[key, "", "", ""] for key in ("CB", "CR", "CS")])
        layout.addWidget(self.factors)
        self.overburden = QCheckBox(
            "Request optional sand square-root overburden normalization (explicit inputs required)"
        )
        layout.addWidget(self.overburden)
        form, self.cn_fields = field_form(
            [
                (key, label)
                for key, label in (
                    ("reference_pressure", "Reference pressure Pa"),
                    ("effective_stress", "Effective stress at test"),
                    ("pressure_unit", "Common pressure unit"),
                    ("stress_min", "Applicability minimum stress"),
                    ("stress_max", "Applicability maximum stress"),
                    ("cap", "Explicit CN cap"),
                    ("soil_type", "Applicable soil: sand"),
                    ("source", "Normalization / bounds / cap source"),
                    ("assumptions", "Applicability assumptions"),
                )
            ]
        )
        layout.addLayout(form)
        self.run_spt_button = QPushButton("Run explicit SPT correction / profile")
        self.run_spt_button.clicked.connect(self.run_spt)
        layout.addWidget(self.run_spt_button)
        self.example_config_button = QPushButton(
            "Fill SYNTHETIC B1 factor configuration (not automatic defaults)"
        )
        self.example_config_button.setEnabled(
            bool(self.session.read_record("project").payload.get("synthetic"))
        )
        self.example_config_button.clicked.connect(self.example_config)
        layout.addWidget(self.example_config_button)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(body)
        self.tabs.addTab(scroll, "Raw / corrected SPT")

    def _stress_form(self):
        body = QWidget()
        layout = QVBoxLayout(body)
        self.models = QComboBox()
        self.waters = QComboBox()
        form = QFormLayout()
        form.addRow("Approved ground scenario", self.models)
        form.addRow("Approved water scenario", self.waters)
        self.depths = QLineEdit()
        self.depths.setPlaceholderText("Explicit depths separated by commas, in model length units")
        form.addRow("Evaluation depths", self.depths)
        layout.addLayout(form)
        self.run_stress_button = QPushButton("Run self-weight hydrostatic stress profile")
        self.run_stress_button.clicked.connect(self.run_stress)
        layout.addWidget(self.run_stress_button)
        refresh = QPushButton("Refresh saved source/model/scenario revisions")
        refresh.clicked.connect(self.refresh)
        layout.addWidget(refresh)
        layout.addWidget(
            wrapped(
                "Both model and scenario must be current and locally approved. The"
                " result remains preliminary/draft. No surface loads, suction, "
                "perched/artesian or seepage model is implemented."
            )
        )
        layout.addStretch()
        self.tabs.addTab(body, "Total / effective stress")

    def _log_form(self):
        body = QWidget()
        layout = QVBoxLayout(body)
        self.log_boreholes = QComboBox()
        layout.addWidget(self.log_boreholes)
        button = QPushButton("Capture borehole log / observation schedule")
        button.clicked.connect(self.capture_log)
        layout.addWidget(button)
        self.registry = QPlainTextEdit()
        self.registry.setReadOnly(True)
        self.registry.setPlainText(
            json.dumps(
                {"methods": investigation_methods(), "correlations": correlation_registry()},
                indent=2,
            )
        )
        layout.addWidget(self.registry, 1)
        self.tabs.addTab(body, "Borehole logs / method registry")

    def refresh(self):
        for box, kind in (
            (self.boreholes, "imported:boreholes"),
            (self.log_boreholes, "imported:boreholes"),
            (self.models, "ground:model"),
            (self.waters, "ground:water"),
        ):
            key = box.currentData()
            box.clear()
            for record in self.session.list_records():
                if record.kind == kind:
                    label = record.payload.get(
                        "name", record.payload.get("values", {}).get("record_id", record.key)
                    )
                    box.addItem(
                        f"{label} · r{record.revision} · {record.review}/{record.freshness}",
                        record.key,
                    )
            if key and box.findData(key) >= 0:
                box.setCurrentIndex(box.findData(key))
        selected_run = self.saved_runs.currentData()
        self.saved_runs.clear()
        for activity in self.session.activities():
            if activity.module == "investigation":
                self.saved_runs.addItem(
                    f"{activity.activity_type} · {activity.completed_at:%Y-%m-%d %H:%M} · "
                    f"{activity.review_status}/{activity.freshness_status}",
                    activity.activity_id,
                )
        if selected_run is not None:
            self.saved_runs.setCurrentIndex(self.saved_runs.findData(selected_run))
        synthetic = bool(self.session.read_record("project").payload.get("synthetic"))
        self.run_spt_button.setEnabled(synthetic)
        self.run_stress_button.setEnabled(synthetic)

    def example_config(self):
        config = synthetic_spt_configuration()
        for key, field in self.spt_fields.items():
            field.setText(str(config.get(key, "")))
        set_rows(
            self.factors,
            [
                [
                    key,
                    config["factors"][key]["value"],
                    config["factors"][key]["source"],
                    config["factors"][key]["assumption"],
                ]
                for key in ("CB", "CR", "CS")
            ],
        )
        self.drive.setChecked(True)

    def run_spt(self):
        key = self.boreholes.currentData()
        if not key:
            self.result.setPlainText("Choose an imported borehole")
            return
        borehole = self.session.read_record(key).payload["values"]["record_id"].casefold()
        keys = [
            record.key
            for record in self.session.list_imported("spt")
            if record.payload["values"]["borehole_id"].casefold() == borehole
        ]
        if self.test_filter.text().strip():
            keys = [
                k
                for k in keys
                if self.session.read_record(k).payload["values"]["test_id"]
                == self.test_filter.text().strip()
            ]
        config = {key: field.text() for key, field in self.spt_fields.items()}
        config["drive_convention"] = "3x150mm" if self.drive.isChecked() else "unconfirmed"
        config["factors"] = {
            name: {"value": value, "source": source, "assumption": assumptions}
            for name, value, source, assumptions in values(self.factors)
        }
        if self.overburden.isChecked():
            config["overburden"] = {key: field.text() for key, field in self.cn_fields.items()}
            config["overburden"]["method"] = "spt-cn-sand-sqrt-v1"
        self.task(lambda: self.service.run_spt_profile(keys, config, self.author), self.completed)

    def run_stress(self):
        model, water = self.models.currentData(), self.waters.currentData()
        if not model or not water:
            self.result.setPlainText("Choose saved model and water scenarios")
            return
        depths = [value.strip() for value in self.depths.text().split(",") if value.strip()]
        self.task(
            lambda: self.service.run_stress(model, water, depths, self.author), self.completed
        )

    def capture_log(self):
        key = self.log_boreholes.currentData()
        if key:
            self.task(lambda: self.service.record_borehole_log(key, self.author), self.completed)

    def inspect_run(self):
        selected = self.saved_runs.currentData()
        activity = next((a for a in self.session.activities() if a.activity_id == selected), None)
        if activity:
            self.completed(activity)

    def completed(self, activity):
        self.result_status.setText(
            f"Saved result: {activity.execution_status} / {activity.review_status} / "
            f"{activity.freshness_status}. Input changes require explicit recalculation."
        )
        rows = activity.snapshot.payload["details"].get("result", {}).get("rows", [])
        columns = list(dict.fromkeys(key for row in rows for key in row))
        self.output_table.setColumnCount(len(columns))
        self.output_table.setHorizontalHeaderLabels(columns)
        set_rows(
            self.output_table,
            [["Unavailable" if row.get(c) is None else row[c] for c in columns] for row in rows],
        )
        self.output_table.resizeColumnsToContents()
        self.last_activity = activity.activity_id
        self.result.setPlainText(
            json.dumps(activity.snapshot.payload["details"], indent=2, ensure_ascii=False)
        )
        self.changed()
