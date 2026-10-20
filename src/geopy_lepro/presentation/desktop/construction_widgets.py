"""Native construction register/forms. Quantities and persistence stay behind ports."""

import json
from pathlib import Path
from uuid import uuid4

from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from geopy_lepro.application.construction import demo
from geopy_lepro.application.projects.contracts import ProjectError

from .components.fields import wrapped
from .investigation_widgets import ActivityTools

INSTALLATION_FIELDS = (
    "boring_start_depth",
    "boring_end_depth",
    "date",
    "shift",
    "contractor",
    "rig",
    "personnel",
    "boring_start",
    "boring_end",
    "encountered_strata",
    "base_cleaning",
    "base_inspection_evidence",
    "cage_details",
    "cage_checks",
    "cover_observations",
    "tremie",
    "placement_start",
    "placement_end",
    "interruptions",
    "founding_decision",
    "founding_reviewer",
    "reviewer_instructions",
    "departures",
    "replaces_pile_uuid",
    "replacement_reason",
)
ACTUAL_FIELDS = (
    "diameter",
    "ground_level",
    "platform_level",
    "cutoff_level",
    "founding_level",
    "placement_top_level",
    "datum",
    "coordinate_reference",
)
TICKET_FIELDS = (
    "ticket_id",
    "supplier",
    "mix_reference",
    "batch_reference",
    "delivery_time",
    "discharge_time",
    "placement_time",
    "delivered",
    "rejected",
    "returned",
    "unplaced",
    "observations",
)
EVIDENCE_FIELDS = (
    "observed_date",
    "description",
    "specimen_id",
    "test_date",
    "reported_result",
    "result_unit",
    "requirements_reference",
)
ISSUE_FIELDS = ("description", "responsible_person", "disposition", "reviewer_comments")


class ConstructionWorkspace(QWidget):
    def __init__(self, session, author, task, changed, parent=None):
        super().__init__(parent)
        self.session, self.author, self.task, self.changed = session, author, task, changed
        self.api = session.construction()
        self.record, self.last_activity = None, None
        self.fields = {}
        layout = QVBoxLayout(self)
        layout.addWidget(
            wrapped(
                "Construction observations and concrete bookkeeping. No "
                "No automatic founding, material or pile acceptance. "
                "Numerical execution SYNTHETIC ONLY pending independent review."
            )
        )
        row = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setMinimumWidth(120)
        self.search.setMaximumWidth(220)
        self.search.setPlaceholderText("Search pile UUID, ticket, description or record type")
        self.search.textChanged.connect(self.refresh)
        self.records = QComboBox()
        self.records.setMinimumWidth(180)
        load = QPushButton("Load selected record")
        load.clicked.connect(self.load)
        fresh = QPushButton("New record")
        fresh.clicked.connect(self.new)
        for w in (self.search, self.records, load, fresh):
            row.addWidget(w)
        layout.addLayout(row)
        row = QHBoxLayout()
        self.kind = QComboBox()
        self.kind.addItems(["installation", "ticket", "evidence", "issue", "metadata"])
        self.kind.currentTextChanged.connect(self.show_kind)
        self.design = QComboBox()
        self.design_revision = QLineEdit()
        self.design_revision.setPlaceholderText("Explicit saved design revision")
        self.parent_installation = QComboBox()
        for w in (self.kind, self.design, self.design_revision, self.parent_installation):
            row.addWidget(w)
        layout.addLayout(row)
        self.demo_button = QPushButton("Prepare clearly labelled SYNTHETIC installation fixture")
        self.demo_button.clicked.connect(self.synthetic)
        layout.addWidget(self.demo_button)
        self.tabs = QTabWidget()
        self.tabs.setMinimumHeight(360)
        layout.addWidget(self.tabs)
        self.forms = {}
        for kind, names in (
            ("installation", INSTALLATION_FIELDS),
            ("ticket", TICKET_FIELDS),
            ("evidence", EVIDENCE_FIELDS),
            ("issue", ISSUE_FIELDS),
            ("metadata", ("contractor", "rig", "personnel", "requirements_reference")),
        ):
            widget = QWidget()
            form = QFormLayout(widget)
            form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
            values = {}
            for name in names:
                field = QLineEdit()
                form.addRow(
                    name.replace("_", " ")
                    + (
                        " (ISO date/time with offset)"
                        if "time" in name or name.endswith(("start", "end"))
                        else ""
                    ),
                    field,
                )
                values[name] = field
            self.fields[kind] = values
            if kind == "installation":
                self.role = QComboBox()
                self.role.addItems(["production", "trial", "test", "replacement"])
                form.addRow("Pile role", self.role)
                self.actual = {}
                for name in ACTUAL_FIELDS:
                    f = QLineEdit()
                    form.addRow("ACTUAL " + name.replace("_", " "), f)
                    self.actual[name] = f
                self.length_unit = QComboBox()
                self.length_unit.addItems(["m", "mm", "ft"])
                form.addRow("Actual geometry/level unit", self.length_unit)
                self.coordinates = QPlainTextEdit()
                self.coordinates.setPlaceholderText(
                    "Actual coordinates JSON; never replaces design/survey records"
                )
                self.coordinates.setMaximumHeight(70)
                form.addRow("Actual coordinates", self.coordinates)
                self.applicability = {}
                for name in ("casing", "support_fluid"):
                    combo = QComboBox()
                    combo.addItems(["unresolved", "applicable", "not_applicable"])
                    text = QLineEdit()
                    form.addRow(name + " applicability", combo)
                    form.addRow(name + " observations/evidence", text)
                    self.applicability[name] = (combo, text)
            elif kind == "ticket":
                self.volume_unit = QComboBox()
                self.volume_unit.addItems(["m3", "L", "ft3"])
                form.addRow("Ticket quantity unit (all deductions)", self.volume_unit)
                self.allocations = QTableWidget(0, 11)
                self.allocations.setMinimumHeight(180)
                self.allocations.setHorizontalHeaderLabels(
                    [
                        "Allocation ID",
                        "Pile UUID",
                        "Net quantity",
                        "Unit",
                        "Top level",
                        "Toe level",
                        "Length unit",
                        "Datum",
                        "Placement start",
                        "Placement end",
                        "Reason",
                    ]
                )
                form.addRow("Net allocations after deductions", self.allocations)
                add = QPushButton("Add allocation row")
                add.clicked.connect(lambda: self.allocations.insertRow(self.allocations.rowCount()))
                form.addRow(add)
            elif kind == "evidence":
                self.evidence_kind = QComboBox()
                self.evidence_kind.addItems(
                    [
                        "inspection",
                        "concrete_sample",
                        "strength_certificate",
                        "photograph",
                        "site_instruction",
                    ]
                )
                form.addRow("Evidence kind", self.evidence_kind)
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setWidget(widget)
            self.forms[kind] = scroll
            self.tabs.addTab(scroll, kind.title())
        self.tabs.currentChanged.connect(lambda i: self.kind.setCurrentIndex(i) if i < 5 else None)
        self.attachments = QLineEdit()
        self.attachments.setPlaceholderText("Comma-separated immutable attachment IDs")
        row = QHBoxLayout()
        row.addWidget(self.attachments)
        attach = QPushButton("Attach original evidence...")
        attach.clicked.connect(self.attach)
        row.addWidget(attach)
        layout.addLayout(row)
        self.reason = QLineEdit()
        self.reason.setPlaceholderText(
            "Required correction/revision reason when editing a saved record"
        )
        layout.addWidget(self.reason)
        row = QHBoxLayout()
        self.save_button = QPushButton("Save draft / revision")
        self.save_button.clicked.connect(self.save)
        row.addWidget(self.save_button)
        apply = QPushButton("Apply saved project metadata explicitly")
        apply.clicked.connect(self.apply_metadata)
        row.addWidget(apply)
        layout.addLayout(row)
        row = QHBoxLayout()
        self.review_target = QComboBox()
        self.review_target.addItems(["submitted", "checked", "approved", "superseded"])
        row.addWidget(self.review_target)
        self.reviewer = QLineEdit()
        self.reviewer.setPlaceholderText("Named local reviewer")
        row.addWidget(self.reviewer)
        self.review_button = QPushButton("Record review")
        self.review_button.clicked.connect(self.review)
        row.addWidget(self.review_button)
        layout.addLayout(row)
        self.configuration = QPlainTextEdit()
        self.configuration.setPlaceholderText(
            "Explicit reconciliation configuration JSON: selection, "
            "extent, allowance_m3/source, assumptions, tickets_complete, "
            "synchronized, measurements. No defaults for live records."
        )
        self.configuration.setMaximumHeight(130)
        layout.addWidget(self.configuration)
        row = QHBoxLayout()
        self.run_button = QPushButton("Reconcile saved installation and current ticket ledger")
        self.run_button.clicked.connect(self.run)
        row.addWidget(self.run_button)
        fixture = QPushButton("Fill SYNTHETIC ticket / reconciliation configuration")
        fixture.clicked.connect(self.synthetic_ticket)
        row.addWidget(fixture)
        layout.addLayout(row)
        self.status = wrapped(
            "Save an installation linked to an existing pile design "
            "UUID/revision. Draft findings remain visible."
        )
        layout.addWidget(self.status)
        self.comparison = QTableWidget(0, 3)
        self.comparison.setHorizontalHeaderLabels(
            ["Field / reference", "Planned selected revision", "Actual observations"]
        )
        self.comparison.setMaximumHeight(160)
        layout.addWidget(self.comparison)
        self.result = QPlainTextEdit()
        self.result.setReadOnly(True)
        self.result.setMaximumHeight(220)
        layout.addWidget(self.result)
        self.reconciliation = QTableWidget(0, 2)
        self.reconciliation.setHorizontalHeaderLabels(
            ["Stored quantity / definition", "Value (units in name)"]
        )
        self.reconciliation.setMaximumHeight(180)
        layout.addWidget(self.reconciliation)
        self.activity = QComboBox()
        self.activity.currentIndexChanged.connect(self.inspect_activity)
        layout.addWidget(self.activity)
        self.reports = ActivityTools(session, task, lambda: self.last_activity, changed)
        layout.addWidget(self.reports)
        self.refresh()
        for combo in (self.records, self.design, self.parent_installation):
            combo.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
            combo.setMinimumContentsLength(10)
            combo.setSizeAdjustPolicy(
                QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
            )
        self.design_revision.setMaximumWidth(150)

    def show_kind(self, kind):
        if kind in self.forms:
            self.tabs.setCurrentWidget(self.forms[kind])

    def refresh(self, *_):
        selected = self.records.currentData()
        self.records.blockSignals(True)
        self.records.clear()
        query = self.search.text().casefold()
        for r in self.api.records():
            identity = (
                r.payload.get("ticket_id")
                or r.payload.get("planned", {}).get("id")
                or r.payload.get("description", "")[:40]
                or r.record_id
            )
            label = (
                f"{r.kind.split(':')[1]} · {identity} · r{r.revision} / {r.review} / {r.freshness}"
            )
            if query in (label + json.dumps(r.payload)).casefold():
                self.records.addItem(label, r.key)
        self.records.setCurrentIndex(max(0, self.records.findData(selected)))
        self.records.blockSignals(False)
        for combo, records in (
            (self.design, [r for r in self.session.list_records() if r.kind == "design:input"]),
            (self.parent_installation, self.api.records("installation")),
        ):
            key = combo.currentData()
            combo.clear()
            for r in records:
                combo.addItem(
                    str(r.payload.get("pile", {}).get("id", r.payload.get("pile_uuid", r.key)))
                    + f" · r{r.revision}",
                    r.key,
                )
            combo.setCurrentIndex(max(0, combo.findData(key)))
        key = self.activity.currentData()
        self.activity.blockSignals(True)
        self.activity.clear()
        pile = self.record.payload.get("pile_uuid") if self.record else None
        for a in self.session.activities():
            if a.module == "construction" and (not pile or pile in a.entity_ids):
                self.activity.addItem(
                    f"{a.completed_at.isoformat()} · {a.activity_type} · "
                    f"{a.review_status.value}/{a.freshness_status.value}",
                    str(a.activity_id),
                )
        self.activity.setCurrentIndex(max(0, self.activity.findData(key)))
        self.activity.blockSignals(False)

    def new(self):
        self.record = None
        self.last_activity = None
        self.result.clear()
        self.reason.clear()
        self.attachments.clear()
        for fields in self.fields.values():
            for f in fields.values():
                f.clear()
        for f in self.actual.values():
            f.clear()
        self.allocations.setRowCount(0)
        self.coordinates.clear()
        self.status.setText(
            "New draft; observations remain blank. Select the existing design revision explicitly."
        )

    def populate(self, kind, data):
        self.kind.setCurrentText(kind)
        for name, f in self.fields[kind].items():
            f.setText(str(data.get(name, "")))
        self.attachments.setText(",".join(data.get("attachment_ids", [])))
        self.reason.setText(data.get("correction_reason", ""))
        if kind == "installation":
            self.design.setCurrentIndex(self.design.findData(data["design_key"]))
            self.design_revision.setText(str(data["design_revision"]))
            self.role.setCurrentText(data.get("role", "production"))
            for name, f in self.actual.items():
                f.setText(str(data.get("actual", {}).get(name, "")))
            self.length_unit.setCurrentText(data.get("actual", {}).get("unit", "m"))
            self.coordinates.setPlainText(json.dumps(data.get("actual", {}).get("coordinates", {})))
            for name, (combo, f) in self.applicability.items():
                combo.setCurrentText(data.get(name, {}).get("applicability", "unresolved"))
                f.setText(data.get(name, {}).get("observations", ""))
            self.show_comparison(data)
        elif kind == "ticket":
            self.volume_unit.setCurrentText(data.get("unit", "m3"))
            self.allocations.setRowCount(0)
            for a in data.get("allocations", []):
                row = self.allocations.rowCount()
                self.allocations.insertRow(row)
                ref = a.get("extent", {})
                values = [
                    a.get("allocation_id", ""),
                    a.get("pile_uuid", ""),
                    a.get("quantity", ""),
                    a.get("unit", ""),
                    ref.get("top_level", ""),
                    ref.get("toe_level", ""),
                    ref.get("unit", ""),
                    ref.get("datum", ""),
                    a.get("placement_start", ""),
                    a.get("placement_end", ""),
                    a.get("reason", ""),
                ]
                for col, v in enumerate(values):
                    self.allocations.setItem(row, col, QTableWidgetItem(str(v)))
        elif kind in {"issue", "evidence"}:
            self.parent_installation.setCurrentIndex(
                self.parent_installation.findData(data.get("installation_key"))
            )
            if kind == "evidence":
                self.evidence_kind.setCurrentText(data.get("evidence_kind", "inspection"))

    def load(self):
        record = self.session.read_record(self.records.currentData() or "")
        if not record:
            return
        self.record = record
        if record.kind == "construction:reconciliation":
            self.result.setPlainText(json.dumps(record.payload, indent=2))
            return
        self.populate(record.kind.split(":")[1], record.payload)
        self.baseline = self.payload()
        self.status.setText(
            "Saved revision "
            + str(record.revision)
            + "; findings: "
            + "; ".join(record.payload.get("findings", []))
        )
        self.refresh()

    def payload(self):
        kind = self.kind.currentText()
        data = {k: f.text() for k, f in self.fields[kind].items()}
        data.update(
            attachment_ids=[x.strip() for x in self.attachments.text().split(",") if x.strip()],
            correction_reason=self.reason.text(),
        )
        if kind == "installation":
            data.update(
                design_key=self.design.currentData(),
                design_revision=int(self.design_revision.text()),
                role=self.role.currentText(),
                actual={k: f.text() for k, f in self.actual.items()},
            )
            data["actual"].update(
                unit=self.length_unit.currentText(),
                coordinates=json.loads(self.coordinates.toPlainText() or "{}"),
            )
            for name, (combo, f) in self.applicability.items():
                data[name] = dict(applicability=combo.currentText(), observations=f.text())
        elif kind == "ticket":
            data.update(unit=self.volume_unit.currentText(), allocations=[])
            for row in range(self.allocations.rowCount()):
                v = [
                    self.allocations.item(row, c).text() if self.allocations.item(row, c) else ""
                    for c in range(11)
                ]
                data["allocations"].append(
                    dict(
                        allocation_id=v[0],
                        pile_uuid=v[1],
                        quantity=v[2],
                        unit=v[3],
                        extent=dict(top_level=v[4], toe_level=v[5], unit=v[6], datum=v[7]),
                        placement_start=v[8],
                        placement_end=v[9],
                        reason=v[10],
                    )
                )
        elif kind in {"issue", "evidence"}:
            data["installation_key"] = self.parent_installation.currentData()
            if kind == "evidence":
                data["evidence_kind"] = self.evidence_kind.currentText()
        return data

    def save(self):
        try:
            kind = self.kind.currentText()
            data = self.payload()
            current = (
                self.record if self.record and self.record.kind == "construction:" + kind else None
            )
            record = self.api.save(
                kind,
                data,
                self.author,
                current.key if current else None,
                current.revision if current else 0,
            )
            self.record = record
            self.baseline = self.payload()
            self.status.setText(
                "Saved draft r"
                + str(record.revision)
                + " · missing/contradictory: "
                + (
                    "; ".join(record.payload.get("findings", []))
                    or "none structurally identified; not acceptance"
                )
            )
            self.last_activity = next(
                a.activity_id
                for a in self.session.activities()
                if record.record_id in a.entity_ids and a.activity_type == kind + "_saved"
            )
            if kind == "installation":
                self.show_comparison(record.payload)
            self.refresh()
            self.changed()
        except (ValueError, RuntimeError, ProjectError) as error:
            self.status.setText(str(error))

    def review(self):
        if not self.record:
            return
        try:
            # Review reasons are separate from record-entry corrections.
            pending = self.payload()
            baseline = dict(getattr(self, "baseline", {}))
            pending.pop("correction_reason", None)
            baseline.pop("correction_reason", None)
            if pending != baseline:
                raise ProjectError("Unsaved observations: save a revision before review")
            self.record = self.api.review(
                self.record.key,
                self.record.revision,
                self.review_target.currentText(),
                self.reviewer.text(),
                self.reason.text(),
            )
            self.status.setText(
                "Recorded local review: " + self.record.review + "; no automatic pile acceptance"
            )
            self.last_activity = next(
                a.activity_id
                for a in self.session.activities()
                if self.record.record_id in a.entity_ids
            )
            self.refresh()
            self.changed()
        except (ValueError, RuntimeError, ProjectError) as error:
            self.status.setText(str(error))

    def run(self):
        try:
            if self.record and self.record.kind == "construction:installation":
                if self.payload() != getattr(self, "baseline", {}):
                    raise ProjectError(
                        "Unsaved installation edits: save explicitly before reconciliation"
                    )
            config = json.loads(self.configuration.toPlainText())
            key = self.parent_installation.currentData()
            if self.record and self.record.kind == "construction:installation":
                key = self.record.key
            self.task(lambda: self.api.run(key, config, self.author), self.finished)
        except (ValueError, RuntimeError, ProjectError) as error:
            self.status.setText(str(error))

    def finished(self, activity):
        self.last_activity = activity.activity_id
        self.show_quantities(activity.snapshot.payload["details"].get("result", {}))
        self.result.setPlainText(
            json.dumps(activity.snapshot.payload["details"].get("result", {}), indent=2)
        )
        self.status.setText(
            "Stored reconciliation; inspect reference extents, warnings "
            "and missing evidence. No automatic acceptance."
        )
        self.refresh()
        self.changed()

    def inspect_activity(self, *_):
        key = self.activity.currentData()
        if not key:
            return
        activity = next((a for a in self.session.activities() if str(a.activity_id) == key), None)
        if activity:
            self.last_activity = activity.activity_id
            self.show_quantities(activity.snapshot.payload["details"].get("result", {}))
            self.result.setPlainText(json.dumps(activity.snapshot.payload["details"], indent=2))

    def show_quantities(self, result):
        rows = list(result.get("volumes", {}).items()) + list(result.get("comparison", {}).items())
        self.reconciliation.setRowCount(len(rows))
        for row, (key, value) in enumerate(rows):
            self.reconciliation.setItem(row, 0, QTableWidgetItem(key))
            self.reconciliation.setItem(row, 1, QTableWidgetItem(str(value)))

    def show_comparison(self, data):
        planned, actual = data.get("planned", {}), data.get("actual", {})
        rows = [
            ("Persistent pile UUID", data.get("pile_uuid"), data.get("pile_uuid")),
            ("Design revision", data.get("design_revision"), "observed record"),
            ("Diameter", planned.get("diameter"), actual.get("diameter")),
            ("Toe / founding level", planned.get("toe_level"), actual.get("founding_level")),
            ("Head / placement top", planned.get("head_level"), actual.get("placement_top_level")),
            ("Units", planned.get("unit"), actual.get("unit")),
            ("Vertical datum", planned.get("datum"), actual.get("datum")),
            ("Coordinates (raw, separate)", planned.get("coordinates"), actual.get("coordinates")),
        ]
        self.comparison.setRowCount(len(rows))
        for row, values in enumerate(rows):
            for col, v in enumerate(values):
                self.comparison.setItem(row, col, QTableWidgetItem(str(v)))

    def attach(self):
        path, _ = QFileDialog.getOpenFileName(self, "Attach original construction evidence")
        if not path:
            return
        self.task(
            lambda: self.session.add_attachment(Path(path), self.author),
            lambda a: self.attachments.setText(
                ",".join(filter(None, [self.attachments.text(), a["attachment_id"]]))
            ),
        )

    def apply_metadata(self):
        records = self.api.records("metadata")
        if not records:
            return
        latest = max(records, key=lambda record: record.updated_at)
        for name, f in self.fields[self.kind.currentText()].items():
            if name in latest.payload and not f.text():
                f.setText(str(latest.payload[name]))

    def synthetic(self):
        if not self.session.read_record("project").payload.get("synthetic"):
            self.status.setText("Synthetic fixture unavailable in live projects")
            return
        designs = [r for r in self.session.list_records() if r.kind == "design:input"]
        if not designs:
            design = self.session.design_save(
                "design:input:" + str(uuid4()),
                dict(
                    pile=dict(
                        id="SYN-CON-P1",
                        diameter=1,
                        length=10,
                        head_level=10,
                        toe_level=0,
                        unit="m",
                        datum="SYN datum",
                    ),
                    findings=[
                        "SYN construction geometry fixture only; no approved ground "
                        "model or resistance calculation"
                    ],
                    dependencies={},
                ),
                0,
                self.author,
            )
        else:
            design = self.session.read_record(self.design.currentData()) or designs[0]
        self.new()
        self.refresh()
        self.populate("installation", demo.installation(design))
        self.configuration.setPlainText(json.dumps(demo.configuration(), indent=2))
        self.status.setText(
            "Unsaved SYNTHETIC fixture. Save explicitly; selected design remains unchanged."
        )

    def synthetic_ticket(self):
        if not self.session.read_record("project").payload.get("synthetic"):
            return
        parent = self.session.read_record(self.parent_installation.currentData() or "")
        if not parent:
            return
        self.new()
        self.populate("ticket", demo.ticket(parent.payload["pile_uuid"]))
        self.configuration.setPlainText(json.dumps(demo.configuration(), indent=2))
