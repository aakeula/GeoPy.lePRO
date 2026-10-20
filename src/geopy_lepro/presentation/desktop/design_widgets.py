"""Native bounded pile-design forms. Form state calls application ports only."""

import json
from queue import Empty, Queue
from threading import Event

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QHBoxLayout,
    QLineEdit,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QTableWidget,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from geopy_lepro.application.designs.demo import synthetic_design, synthetic_pile_model
from geopy_lepro.application.investigation.demo import synthetic_water
from geopy_lepro.engineering.registry import pile_methods

from .components.fields import wrapped
from .investigation_widgets import ActivityTools, editable_table, field_form, set_rows, values

METHOD_FIELDS = (
    "layer_id",
    "soil_type",
    "method",
    "parameter_id",
    "coefficient",
    "coefficient_min",
    "coefficient_max",
    "source",
    "assumptions",
    "limit",
    "limit_unit",
    "limit_source",
    "diameter_min",
    "diameter_max",
    "depth_min",
    "depth_max",
    "parameter_min",
    "parameter_max",
)
ACTION_FIELDS = ("id", "permanent", "variable", "other", "unit", "source", "convention")


def scroll_tab(tabs, body, label):
    scroll = QScrollArea()
    scroll.setWidgetResizable(True)
    scroll.setWidget(body)
    tabs.addTab(scroll, label)


class DesignWorkspace(QWidget):
    def __init__(self, session, author, task, changed, parent=None):
        super().__init__(parent)
        self.session, self.author, self.task, self.changed = session, author, task, changed
        self.service = session.designs()
        self.record = None
        self.last_activity = None
        self.baseline = None
        self.cancelled = Event()
        self.progress_queue = Queue()
        self.busy = False
        layout = QVBoxLayout(self)
        layout.addWidget(
            wrapped(
                "Single circular bored piles / axial compression. SYNTHETIC "
                "execution only; independent engineering acceptance pending. "
                "Settlement assessment not implemented. Overall assessment remains"
                " incomplete; no formal code verification."
            )
        )
        row = QHBoxLayout()
        self.saved_inputs = QComboBox()
        self.load_button = QPushButton("Load saved pile design")
        self.new_button = QPushButton("New pile design")
        self.refresh_button = QPushButton("Refresh sources/results")
        for item in (self.saved_inputs, self.load_button, self.new_button, self.refresh_button):
            row.addWidget(item)
        layout.addLayout(row)
        self.load_button.clicked.connect(self.load)
        self.new_button.clicked.connect(self.new)
        self.refresh_button.clicked.connect(self.refresh)
        self.demo_button = QPushButton("Prepare SYNTHETIC pile model inputs (empty project only)")
        self.demo_button.clicked.connect(self.prepare_demo)
        layout.addWidget(self.demo_button)
        self.demo_design_button = QPushButton(
            "Fill explicit SYNTHETIC B3 pile configuration for selected approved scenarios"
        )
        self.demo_design_button.clicked.connect(self.fill_demo_design)
        layout.addWidget(self.demo_design_button)
        self.tabs = QTabWidget()
        layout.addWidget(self.tabs, 1)
        self.geometry_tab()
        self.methods_tab()
        self.actions_tab()
        self.save_button = QPushButton("Validate and save design-input revision")
        self.save_button.clicked.connect(self.save)
        layout.addWidget(self.save_button)
        runrow = QHBoxLayout()
        self.run_button = QPushButton("Run saved axial calculation")
        self.cancel_button = QPushButton("Cancel calculation")
        self.run_button.clicked.connect(self.run)
        self.cancel_button.clicked.connect(self.cancelled.set)
        runrow.addWidget(self.run_button)
        runrow.addWidget(self.cancel_button)
        layout.addLayout(runrow)
        comparison_row = QHBoxLayout()
        self.diameters = QLineEdit()
        self.diameters.setPlaceholderText("Explicit diameters, comma separated, input length units")
        self.depths = QLineEdit()
        self.depths.setPlaceholderText("Toe depths below ground, input length units")
        self.compare_button = QPushButton("Run saved comparison grid")
        self.compare_button.clicked.connect(self.compare)
        for item in (self.diameters, self.depths, self.compare_button):
            comparison_row.addWidget(item)
        layout.addLayout(comparison_row)
        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        layout.addWidget(self.progress)
        self.status = wrapped(
            "Save explicit input before running. Unsaved forms are never used silently."
        )
        layout.addWidget(self.status)
        historyrow = QHBoxLayout()
        self.saved_runs = QComboBox()
        self.inspect_button = QPushButton("Inspect saved activity / result")
        self.inspect_button.clicked.connect(self.inspect)
        historyrow.addWidget(self.saved_runs)
        historyrow.addWidget(self.inspect_button)
        layout.addLayout(historyrow)
        self.results = editable_table(
            [
                "Candidate",
                "D(m)",
                "Toe depth(m)",
                "Shaft(kN)",
                "Base(kN)",
                "Total estimate(kN)",
                "Execution",
                "Overall",
            ]
        )
        self.results.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.results.setMinimumHeight(180)
        layout.addWidget(self.results)
        self.summary = wrapped("No numerical result selected. Formal code verification is blocked.")
        layout.addWidget(self.summary)
        self.details = QPlainTextEdit()
        self.details.setReadOnly(True)
        self.details.setMinimumHeight(160)
        layout.addWidget(self.details)
        self.reports = ActivityTools(session, task, lambda: self.last_activity, changed)
        layout.addWidget(self.reports)
        self.timer = QTimer(self)
        self.timer.setInterval(75)
        self.timer.timeout.connect(self.poll_progress)
        self.refresh()
        self.new()

    def geometry_tab(self):
        body = QWidget()
        layout = QVBoxLayout(body)
        form, self.geometry = field_form(
            [
                (key, label)
                for key, label in (
                    ("name", "Design scenario name"),
                    ("id", "Pile ID (unique project ID)"),
                    ("length_unit", "Input length unit: m / mm / ft"),
                    ("diameter", "Pile diameter"),
                    ("length", "Pile length"),
                    ("head_level", "Head elevation (+up)"),
                    ("toe_level", "Toe elevation (+up)"),
                    ("vertical_datum", "Pile vertical datum"),
                    ("material_name", "Pile material (structural checks unavailable)"),
                    ("material_source", "Material source"),
                    ("notes", "Interpretation and unresolved-check notes"),
                )
            ]
        )
        layout.addLayout(form)
        self.models, self.waters, self.design_piles = QComboBox(), QComboBox(), QComboBox()
        for label, box in (
            ("Selected approved ground-model revision", self.models),
            ("Selected approved/current water scenario", self.waters),
            ("Optional imported DESIGN pile source (survey remains separate)", self.design_piles),
        ):
            layout.addWidget(wrapped(label))
            layout.addWidget(box)
        self.parameters = QPlainTextEdit()
        self.parameters.setReadOnly(True)
        self.parameters.setMinimumHeight(160)
        show = QPushButton("Inspect selected model parameter UUIDs and evidence")
        show.clicked.connect(self.inspect_parameters)
        layout.addWidget(show)
        layout.addWidget(self.parameters)
        self.scope = QCheckBox(
            "I explicitly confirm single circular bored pile and axial compression only"
        )
        layout.addWidget(self.scope)
        self.conditions = {}
        for key in (
            "pile groups",
            "lateral/moment loading",
            "uplift",
            "downdrag",
            "rock socket",
            "scour or unsupported construction",
        ):
            check = QCheckBox("Present: " + key + " (calculation unavailable)")
            self.conditions[key] = check
            layout.addWidget(check)
        scroll_tab(self.tabs, body, "Geometry and sources")

    def methods_tab(self):
        body = QWidget()
        layout = QVBoxLayout(body)
        layout.addWidget(
            wrapped(
                "Select parameter UUIDs from the approved model. "
                "Coefficients/limits/sources are explicit per layer. Geometric "
                "bounds use input length units; parameter bounds use kPa "
                "(su/effective stress), or N60 for sand base."
            )
        )
        self.methods = editable_table(METHOD_FIELDS)
        self.methods.setMinimumHeight(220)
        layout.addWidget(self.methods)
        init = QPushButton("Initialize layer IDs only (engineering fields remain blank)")
        init.clicked.connect(self.initialize_layers)
        layout.addWidget(init)
        base_definitions = [
            ("method", "Base method ID"),
            ("coefficient", "Nc or sand coefficient (0.60 tsf/blow)"),
            ("coefficient_min", "Coefficient lower applicability"),
            ("coefficient_max", "Coefficient upper applicability"),
            ("source", "Coefficient source/version"),
            ("assumptions", "Method/construction assumptions"),
            ("limit", "Unit base resistance cap"),
            ("limit_unit", "Cap unit: kPa / Pa / MPa / psf / tsf"),
            ("limit_source", "Cap source"),
            ("diameter_min", "Minimum diameter (input length unit)"),
            ("diameter_max", "Maximum diameter"),
            ("depth_min", "Minimum toe depth"),
            ("depth_max", "Maximum toe depth"),
            ("parameter_min", "Minimum su(kPa) / N60"),
            ("parameter_max", "Maximum su(kPa) / N60"),
            ("zone_assumptions", "Uniform 2D bearing-zone interpretation/source"),
        ]
        form, self.base = field_form(base_definitions)
        layout.addLayout(form)
        self.uniform = QCheckBox(
            "I explicitly confirm a uniform supported bearing zone to 2D below the toe"
        )
        layout.addWidget(self.uniform)
        form, self.construction = field_form(
            [
                (key, label)
                for key, label in (
                    ("condition", "Construction: conventional_uncased_clean_base"),
                    ("source", "Construction basis/source"),
                    ("assumptions", "Construction applicability assumptions"),
                    (
                        "top_exclusion",
                        "Excluded shaft depth from ground (explicit, input length unit)",
                    ),
                    ("toe_exclusion", "Excluded shaft length above toe (explicit)"),
                    (
                        "exclusion_source",
                        "Source/justification for both exclusions, including explicit zero",
                    ),
                )
            ]
        )
        layout.addLayout(form)
        registry = QPlainTextEdit(json.dumps(pile_methods(), indent=2))
        registry.setReadOnly(True)
        layout.addWidget(registry)
        scroll_tab(self.tabs, body, "Methods and construction")

    def actions_tab(self):
        body = QWidget()
        layout = QVBoxLayout(body)
        layout.addWidget(
            wrapped(
                "Compression-positive actions require an explicit "
                "permanent/variable/other value and source. Permanent must include"
                " effective pile self-weight on the stated basis. No automatic "
                "weight, buoyancy, action classification or load factors."
            )
        )
        self.actions = editable_table(ACTION_FIELDS)
        self.actions.setMinimumHeight(180)
        layout.addWidget(self.actions)
        add = QPushButton("Add action row (no load defaults)")
        add.clicked.connect(
            lambda: set_rows(self.actions, [*values(self.actions), ["", "", "", "", "", "", ""]])
        )
        layout.addWidget(add)
        form, self.basis = field_form(
            [
                (key, label)
                for key, label in (
                    ("adoption", "Adopted / preliminary design basis"),
                    (
                        "profile_version",
                        "Standard/factor-profile version or explicit unavailable status",
                    ),
                    ("standard_edition", "Exact standard edition/generation"),
                    ("annex", "Applicable annex/application"),
                    ("clauses", "Adopted clauses"),
                    ("reviewer", "Independent reviewer"),
                    ("review_evidence", "Independent validation/authorization evidence"),
                )
            ]
        )
        layout.addLayout(form)
        layout.addWidget(
            wrapped(
                "FORMAL CODE VERIFICATION BLOCKED: no independently accepted "
                "profile is shipped. Typed metadata never enables a code rule set."
                " Eurocode generations and ASD/partial-factor methods cannot be "
                "mixed."
            )
        )
        self.factor_enabled = QCheckBox(
            "Evaluate explicitly supplied SYNTHETIC factor arithmetic (not code verification)"
        )
        layout.addWidget(self.factor_enabled)
        self.factors = QPlainTextEdit()
        self.factors.setPlaceholderText(
            "Optional explicit JSON object with independent characteristic "
            "resistances and geometry_basis, source/version, gamma_shaft/gamma_base "
            "and combinations. Framework: synthetic_partial_factor_arithmetic. "
            "No assumed values."
        )
        self.factors.setMinimumHeight(240)
        layout.addWidget(self.factors)
        layout.addWidget(
            wrapped(
                "Characteristic resistance must be independently supplied and tied"
                " to its geometry. It is never automatically assigned from an "
                "unfactored estimate. Settlement assessment not implemented; "
                "elastic shortening is not calculated. Overall assessment remains "
                "incomplete."
            )
        )
        scroll_tab(self.tabs, body, "Actions and factor basis")

    def refresh(self):
        for box, records, labeler in (
            (
                self.saved_inputs,
                self.service.inputs(),
                lambda r: (
                    f"{r.payload.get('name', r.key)} · r{r.revision} · {r.review}/{r.freshness}"
                ),
            ),
            (
                self.models,
                [r for r in self.session.list_records() if r.kind == "ground:model"],
                lambda r: f"{r.payload['name']} · r{r.revision} · {r.review}/{r.freshness}",
            ),
            (
                self.waters,
                [r for r in self.session.list_records() if r.kind == "ground:water"],
                lambda r: f"{r.payload['name']} · r{r.revision} · {r.review}/{r.freshness}",
            ),
            (
                self.design_piles,
                self.session.list_imported("design_piles"),
                lambda r: r.payload["values"]["record_id"],
            ),
        ):
            selected = box.currentData()
            box.clear()
            if box is self.design_piles:
                box.addItem("No imported design-pile link", "")
            for record in records:
                box.addItem(labeler(record), record.key)
            if selected and box.findData(selected) >= 0:
                box.setCurrentIndex(box.findData(selected))
        selected = self.saved_runs.currentData()
        self.saved_runs.clear()
        for activity in self.session.activities():
            if activity.module == "design":
                self.saved_runs.addItem(
                    f"{activity.activity_type} · {activity.execution_status}/"
                    f"{activity.review_status}/{activity.freshness_status} · "
                    f"{activity.completed_at:%Y-%m-%d %H:%M}",
                    activity.activity_id,
                )
        if selected and self.saved_runs.findData(selected) >= 0:
            self.saved_runs.setCurrentIndex(self.saved_runs.findData(selected))
        synthetic = bool(self.session.read_record("project").payload.get("synthetic"))
        self.demo_button.setEnabled(synthetic and not self.session.list_imported())
        self.demo_design_button.setEnabled(synthetic)
        self.run_button.setEnabled(synthetic and not self.busy)
        self.compare_button.setEnabled(synthetic and not self.busy)
        self.changed()

    def new(self):
        self.record = None
        self.baseline = None
        for field in [
            *self.geometry.values(),
            *self.base.values(),
            *self.construction.values(),
            *self.basis.values(),
        ]:
            field.clear()
        set_rows(self.methods, [])
        set_rows(self.actions, [])
        self.scope.setChecked(False)
        self.uniform.setChecked(False)
        self.factor_enabled.setChecked(False)
        self.factors.clear()
        for check in self.conditions.values():
            check.setChecked(False)
        self.status.setText(
            "New unsaved pile input: engineering parameters and units remain explicit."
        )

    def inspect_parameters(self):
        key = self.models.currentData()
        if key:
            self.parameters.setPlainText(
                json.dumps(self.session.read_record(key).payload, indent=2)
            )

    def initialize_layers(self):
        key = self.models.currentData()
        if key:
            set_rows(
                self.methods,
                [
                    [layer["id"]] + [""] * (len(METHOD_FIELDS) - 1)
                    for layer in self.session.read_record(key).payload.get("layers", [])
                ],
            )

    def show_payload(self, payload):
        pile = payload.get("pile", {})
        material = payload.get("material", {})
        for key, field in self.geometry.items():
            value = {
                "material_name": material.get("name", ""),
                "material_source": material.get("source", ""),
            }.get(key, payload.get(key, pile.get(key, "")))
            field.setText(str(value))
        for name, fields in (
            ("base", self.base),
            ("construction", self.construction),
            ("basis", self.basis),
        ):
            for key, field in fields.items():
                field.setText(str(payload.get(name, {}).get(key, "")))
        self.scope.setChecked(payload.get("scope_confirmed") is True)
        for name, check in self.conditions.items():
            check.setChecked(name in payload.get("unsupported_conditions", []))
        self.uniform.setChecked(
            payload.get("base", {}).get("uniform_bearing_zone_confirmed") is True
        )
        set_rows(
            self.methods,
            [[row.get(k, "") for k in METHOD_FIELDS] for row in payload.get("layer_methods", [])],
        )
        set_rows(
            self.actions,
            [[row.get(k, "") for k in ACTION_FIELDS] for row in payload.get("actions", [])],
        )
        self.factor_enabled.setChecked(payload.get("factor_profile") is not None)
        self.factors.setPlainText(json.dumps(payload.get("factor_profile", {}), indent=2))
        for box, key in (
            (self.models, "model_key"),
            (self.waters, "water_key"),
            (self.design_piles, "design_pile_key"),
        ):
            index = box.findData(payload.get(key, ""))
            if index >= 0:
                box.setCurrentIndex(index)
        self.baseline = json.dumps(self.payload(), sort_keys=True)

    def payload(self):
        g = {k: f.text() for k, f in self.geometry.items()}
        result = {
            "name": g["name"],
            "model_key": self.models.currentData(),
            "water_key": self.waters.currentData(),
            "design_pile_key": self.design_piles.currentData(),
            "scope_confirmed": self.scope.isChecked(),
            "unsupported_conditions": [k for k, c in self.conditions.items() if c.isChecked()],
            "length_unit": g["length_unit"],
            "pile": {
                "type": "circular_bored",
                **{
                    k: g[k]
                    for k in (
                        "id",
                        "diameter",
                        "length",
                        "head_level",
                        "toe_level",
                        "vertical_datum",
                    )
                },
            },
            "material": {"name": g["material_name"], "source": g["material_source"]},
            "notes": g["notes"],
            "layer_methods": [
                dict(zip(METHOD_FIELDS, row, strict=True)) for row in values(self.methods)
            ],
            "actions": [dict(zip(ACTION_FIELDS, row, strict=True)) for row in values(self.actions)],
            "construction": {k: f.text() for k, f in self.construction.items()},
            "base": {
                **{k: f.text() for k, f in self.base.items()},
                "uniform_bearing_zone_confirmed": self.uniform.isChecked(),
            },
            "basis": {k: f.text() for k, f in self.basis.items()},
        }
        if self.factor_enabled.isChecked():
            value = json.loads(self.factors.toPlainText())
            if not isinstance(value, dict):
                raise ValueError("Factor configuration must be a JSON object; no rows discarded")
            result["factor_profile"] = value
        return result

    def save(self):
        try:
            payload = self.payload()
        except (ValueError, TypeError) as error:
            self.status.setText(str(error))
            return
        old = self.record
        self.task(
            lambda: self.service.save(
                old.key if old else None, payload, old.revision if old else 0, self.author
            ),
            self.saved,
        )

    def saved(self, record):
        self.record = record
        self.refresh()
        self.show_payload(record.payload)
        self.last_activity = next(
            a.activity_id for a in self.session.activities() if record.record_id in a.entity_ids
        )
        self.status.setText(
            f"Saved input r{record.revision} · {record.review}/{record.freshness}. "
            + "; ".join(record.payload.get("findings", []))
        )
        self.details.setPlainText(json.dumps(record.payload, indent=2))

    def load(self):
        key = self.saved_inputs.currentData()
        if key:
            self.saved(self.session.read_record(key))

    def prepare_demo(self):
        def create_inputs():
            evidence = self.session.seed_investigation_demo(self.author)
            api = self.session.investigation()
            model = api.save_model(None, synthetic_pile_model(evidence), 0, self.author)
            water = api.save_water(
                None, synthetic_water(model.key, evidence["water_evidence"]), 0, self.author
            )
            return model, water

        def prepared(records):
            self.refresh()
            self.models.setCurrentIndex(self.models.findData(records[0].key))
            self.waters.setCurrentIndex(self.waters.findData(records[1].key))
            self.status.setText(
                "SYNTHETIC source imports/model/water DRAFTS saved. In Ground "
                "Model, review the model, then reload/resave the water scenario "
                "and review it. No review was fabricated."
            )

        self.task(create_inputs, prepared)

    def fill_demo_design(self):
        model = (
            self.session.read_record(self.models.currentData())
            if self.models.currentData()
            else None
        )
        water = (
            self.session.read_record(self.waters.currentData())
            if self.waters.currentData()
            else None
        )
        if not model or not water:
            self.status.setText("Choose existing model and water scenarios first")
            return
        try:
            payload = synthetic_design(model, water)
        except (StopIteration, KeyError):
            self.status.setText(
                "Selected model lacks the explicit synthetic su/N60 fixture "
                "parameters; use a new synthetic demonstration project"
            )
            return
        self.record = None
        self.show_payload(payload)
        self.diameters.setText("0.4,0.5")
        self.depths.setText("2,3,4")
        self.status.setText(
            "Explicit SYNTHETIC configuration filled but unsaved. Inspect "
            "every factor/source and save before running."
        )

    def run(self):
        self.start_run(None)

    def compare(self):
        self.start_run(
            {
                "diameters": [v.strip() for v in self.diameters.text().split(",") if v.strip()],
                "toe_depths": [v.strip() for v in self.depths.text().split(",") if v.strip()],
            }
        )

    def start_run(self, comparison):
        if not self.record:
            self.status.setText("Save an input revision before running")
            return
        try:
            current = json.dumps(self.payload(), sort_keys=True)
        except ValueError as error:
            self.status.setText(str(error))
            return
        if current != self.baseline:
            self.status.setText(
                "Unsaved input changes: explicitly save the revision before running"
            )
            return
        record = self.record
        self.cancelled.clear()
        self.busy = True
        self.progress.setValue(0)
        self.timer.start()
        self.refresh()
        self.task(
            lambda: self.service.run(
                record.key,
                record.revision,
                self.author,
                comparison,
                self.cancelled.is_set,
                lambda done, total: self.progress_queue.put((done, total)),
            ),
            self.completed,
        )

    def poll_progress(self):
        while True:
            try:
                done, total = self.progress_queue.get_nowait()
            except Empty:
                break
            self.progress.setRange(0, total)
            self.progress.setValue(done)
            self.status.setText(
                f"Calculation worker: {done}/{total} candidates. "
                "Cancellation discards partial worker results."
            )
        if self.busy and hasattr(self.window(), "io_worker") and self.window().io_worker is None:
            self.busy = False
            self.timer.stop()
            self.refresh()

    def completed(self, activity):
        self.busy = False
        self.timer.stop()
        self.poll_progress()
        self.last_activity = activity.activity_id
        result = activity.snapshot.payload["details"].get("result", {})
        rows = []
        for case in result.get("cases", []):
            r = case["result"]
            geometry = r.get("geometry", {})
            resistance = r.get("resistance", {})
            rows.append(
                [
                    case["candidate"],
                    geometry.get("diameter_m"),
                    geometry.get("toe_depth_m"),
                    resistance.get("shaft_unfactored_kN"),
                    resistance.get("base_unfactored_kN"),
                    resistance.get("total_unfactored_kN"),
                    r.get("status"),
                    "incomplete",
                ]
            )
        set_rows(self.results, rows)
        self.status.setText(
            f"Saved execution {activity.execution_status}; review {activity.review_status}; "
            f"freshness {activity.freshness_status}. " + "; ".join(result.get("diagnostics", []))
        )
        self.summary.setText(
            "Overall assessment INCOMPLETE. Settlement assessment not "
            "implemented. Formal code verification BLOCKED. Inspect stored "
            "details for governing preliminary factor arithmetic and "
            "unresolved checks."
        )
        governing = []
        for case in result.get("cases", []):
            value = case["result"].get("factor_arithmetic", {}).get("governing")
            if value:
                governing.append(
                    f"{case['candidate']}: {value['action']}/{value['combination']} "
                    f"ratio={value['ratio']} (supplied characteristic basis only)"
                )
        if governing:
            self.summary.setText(
                self.summary.text() + "\nGoverning preliminary arithmetic: " + "; ".join(governing)
            )
        self.details.setPlainText(json.dumps(activity.snapshot.payload["details"], indent=2))
        self.refresh()
        self.saved_runs.setCurrentIndex(self.saved_runs.findData(activity.activity_id))

    def inspect(self):
        selected = self.saved_runs.currentData()
        activity = next((a for a in self.session.activities() if a.activity_id == selected), None)
        if activity:
            self.completed(activity)
