"""Group editor and labelled plots; all calculations and saves use application ports."""

import json
from queue import Empty, Queue
from threading import Event

from PySide6.QtCharts import QChart, QChartView, QLineSeries, QScatterSeries
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QHBoxLayout,
    QListWidget,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from geopy_lepro.application.groups.demo import create_demo
from geopy_lepro.application.reports.group_content import group_data

from .components.fields import wrapped
from .investigation_widgets import ActivityTools


class GroupWorkspace(QWidget):
    def __init__(self, session, author, task, changed, parent=None):
        super().__init__(parent)
        self.session, self.author, self.task, self.changed = session, author, task, changed
        self.service = session.groups()
        self.record, self.last_activity = None, None
        self.cancelled, self.progress_queue = Event(), Queue()
        layout = QVBoxLayout(self)
        layout.addWidget(
            wrapped(
                "EXPERIMENTAL / immediate elastic response only. "
                "Identical vertical circular bored piles, homogeneous elastic halfspace, "
                "free-standing rigid cap. Interaction coefficients and isolated stiffness "
                "require explicit evidence. Overall assessment INCOMPLETE: group/block "
                "resistance, consolidation and structural cap/pile checks unavailable. "
                "Review PENDING."
            )
        )
        self.sources, self.models, self.waters, self.runs = (QComboBox() for _ in range(4))
        for label, box in (
            ("Saved group setups", self.sources),
            ("Ground revision", self.models),
            ("Water revision", self.waters),
            ("Stored group analyses", self.runs),
        ):
            layout.addWidget(wrapped(label))
            layout.addWidget(box)
        self.members = QListWidget()
        self.members.setSelectionMode(QAbstractItemView.SelectionMode.MultiSelection)
        self.members.setMaximumHeight(100)
        layout.addWidget(wrapped("Select existing design members (UUIDs retained):"))
        layout.addWidget(self.members)
        row = QHBoxLayout()
        layout.addLayout(row)
        for label, action in (
            ("Refresh", self.refresh),
            ("New from selected piles", self.new),
            ("Load setup", self.load),
            ("Create SYNTHETIC demonstration", self.demo),
            ("Save setup revision", self.save),
        ):
            button = QPushButton(label)
            button.clicked.connect(action)
            row.addWidget(button)
        self.editor = QPlainTextEdit("{}")
        self.editor.setMinimumHeight(300)
        layout.addWidget(
            wrapped("Explicit model / parameters / provenance JSON (no engineering defaults):")
        )
        layout.addWidget(self.editor)
        self.plan_table = QTableWidget(0, 4)
        self.plan_table.setHorizontalHeaderLabels(["Pile ID", "Design x m", "Design y m", "EA kN"])
        layout.addWidget(
            wrapped(
                "Editable design plan coordinates and stiffness; apply to editor, then "
                "explicitly store member bases and reassess factor applicability."
            )
        )
        layout.addWidget(self.plan_table)
        self.notes = QPlainTextEdit()
        self.notes.setPlaceholderText(
            "Source / reason for member basis changes, factor reassessment or review submission"
        )
        self.notes.setMaximumHeight(70)
        layout.addWidget(self.notes)
        row = QHBoxLayout()
        layout.addLayout(row)
        for label, action in (
            ("Refresh plan table", self.fill_plan),
            ("Apply plan edits", self.apply_plan),
            ("Store member bases (new design revisions)", self.store_bases),
            ("Reassess factor/stiffness basis", self.reassess),
        ):
            button = QPushButton(label)
            button.clicked.connect(action)
            row.addWidget(button)
        self.sensitivity = QPlainTextEdit("[]")
        self.sensitivity.setMaximumHeight(90)
        layout.addWidget(
            wrapped(
                "Sensitivity: list of {label, model} with complete explicit "
                "revised inputs/evidence. "
                "Independent baseline is always computed; never double counted."
            )
        )
        layout.addWidget(self.sensitivity)
        row = QHBoxLayout()
        layout.addLayout(row)
        for label, action in (
            ("Run and compare baseline", self.run),
            ("Cancel", self.cancelled.set),
            ("Inspect stored run", self.inspect),
            ("Submit review notes", self.review),
            ("Record SYN numerical benchmarks", self.verify),
        ):
            button = QPushButton(label)
            button.clicked.connect(action)
            row.addWidget(button)
        self.progress = QProgressBar()
        layout.addWidget(self.progress)
        self.status = wrapped("Save a complete explicit setup before running.")
        layout.addWidget(self.status)
        self.plots = QTabWidget()
        self.plots.setMinimumHeight(350)
        layout.addWidget(self.plots)
        self.cap_summary = wrapped(
            "Cap translation, rotation and diagnostics appear after analysis."
        )
        layout.addWidget(self.cap_summary)
        self.response_table = QTableWidget(0, 5)
        self.response_table.setHorizontalHeaderLabels(
            ["Variant / action", "Model", "Pile", "Compression kN", "Movement m"]
        )
        self.response_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        layout.addWidget(self.response_table)
        self.details = QPlainTextEdit()
        self.details.setReadOnly(True)
        layout.addWidget(self.details)
        self.tools = ActivityTools(session, task, lambda: self.last_activity, changed)
        layout.addWidget(self.tools)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_progress)
        self.timer.start(80)
        self.refresh()

    def refresh(self):
        records = self.session.list_records()
        self.member_keys = []
        self.members.clear()
        for r in records:
            if r.kind == "design:input":
                self.members.addItem(
                    f"{r.payload.get('pile', {}).get('id', r.key)} / {r.record_id} / r{r.revision}"
                )
                self.member_keys.append(r.key)
        for box, kind in (
            (self.sources, "group:input"),
            (self.models, "ground:model"),
            (self.waters, "ground:water"),
            (self.runs, "group:job"),
        ):
            old = box.currentData()
            box.clear()
            for r in records:
                if r.kind == kind:
                    box.addItem(
                        f"{r.payload.get('name', r.key)} / r{r.revision} / {r.freshness}", r.key
                    )
            if old and box.findData(old) >= 0:
                box.setCurrentIndex(box.findData(old))

    def set_editor(self, value):
        self.editor.setPlainText(json.dumps(value, indent=2))
        self.fill_plan()

    def new(self):
        keys = [self.member_keys[self.members.row(i)] for i in self.members.selectedItems()]
        model, water = self.models.currentData(), self.waters.currentData()
        self.record = None
        self.task(lambda: self.service.new_from_members(keys, model, water), self.set_editor)

    def demo(self):
        self.record = None
        self.task(lambda: create_demo(self.session, self.author), self.set_editor)

    def load(self):
        self.record = self.session.read_record(self.sources.currentData())
        if self.record:
            self.set_editor(self.record.payload)

    def fill_plan(self):
        try:
            value = json.loads(self.editor.toPlainText())
            self.plan_table.setRowCount(len(value.get("piles", [])))
            for i, p in enumerate(value.get("piles", [])):
                for j, key in enumerate(("id", "x_m", "y_m", "EA_kN")):
                    self.plan_table.setItem(i, j, QTableWidgetItem(str(p.get(key))))
        except ValueError as error:
            self.status.setText(str(error))

    def apply_plan(self):
        try:
            value = json.loads(self.editor.toPlainText())
            for i, p in enumerate(value["piles"]):
                for j, key in enumerate(("x_m", "y_m", "EA_kN"), 1):
                    p[key] = float(self.plan_table.item(i, j).text())
            self.set_editor(value)
        except (ValueError, KeyError, AttributeError) as error:
            self.status.setText(str(error))

    def store_bases(self):
        try:
            value, reason = json.loads(self.editor.toPlainText()), self.notes.toPlainText()
        except ValueError as error:
            self.status.setText(str(error))
            return
        self.task(
            lambda: self.service.store_member_bases(value, reason, self.author), self.set_editor
        )

    def reassess(self):
        try:
            self.set_editor(
                self.service.reassess_basis(
                    json.loads(self.editor.toPlainText()), self.notes.toPlainText()
                )
            )
        except (ValueError, KeyError, RuntimeError) as error:
            self.status.setText(str(error))

    def save(self):
        try:
            value = json.loads(self.editor.toPlainText())
        except ValueError as error:
            self.status.setText(str(error))
            return
        key, revision = (self.record.key, self.record.revision) if self.record else (None, 0)
        self.task(lambda: self.service.save(key, value, revision, self.author), self.saved)

    def saved(self, record):
        self.record = record
        self.set_editor(record.payload)
        self.last_activity = next(
            a.activity_id for a in self.session.activities() if record.record_id in a.entity_ids
        )
        self.status.setText(f"Saved setup r{record.revision}; EXPERIMENTAL / review PENDING")
        self.refresh()
        self.changed()

    def run(self):
        try:
            if not self.record or json.loads(self.editor.toPlainText()) != self.record.payload:
                self.status.setText("Save setup edits before running")
                return
            variants = json.loads(self.sensitivity.toPlainText())
        except ValueError as error:
            self.status.setText(str(error))
            return
        key = self.record.key
        self.cancelled.clear()
        self.task(
            lambda: self.service.run(
                key,
                self.author,
                self.cancelled.is_set,
                lambda a, b: self.progress_queue.put((a, b)),
                variants,
            ),
            self.finished,
        )

    def finished(self, activity):
        self.last_activity = activity.activity_id
        self.show_details(activity.snapshot.payload["details"])
        self.refresh()
        self.changed()

    def inspect(self):
        r = self.session.read_record(self.runs.currentData())
        if r:
            self.last_activity = next(
                a.activity_id for a in self.session.activities() if r.record_id in a.entity_ids
            )
            self.show_details(dict(r.payload, current_freshness=r.freshness))

    def review(self):
        key, notes = self.runs.currentData(), self.notes.toPlainText()
        self.task(lambda: self.service.request_review(key, notes, self.author), self.reviewed)

    def reviewed(self, record):
        self.last_activity = next(
            a.activity_id for a in self.session.activities() if record.record_id in a.entity_ids
        )
        self.show_details(record.payload)
        self.changed()

    def verify(self):
        self.cancelled.clear()
        self.task(
            lambda: self.service.numerical_validation(
                self.author, self.cancelled.is_set, lambda a, b: self.progress_queue.put((a, b))
            ),
            self.verified,
        )

    def verified(self, value):
        self.details.setPlainText(json.dumps(value, indent=2))
        self.status.setText(
            "Numerical evidence recorded / engineering validation NOT ASSESSED / "
            "independent review PENDING"
        )
        self.changed()

    def show_details(self, details):
        self.details.setPlainText(json.dumps(details, indent=2))
        self.status.setText(
            f"{details.get('state', 'recorded')} / "
            f"{details.get('current_freshness', 'snapshot')} / "
            "EXPERIMENTAL / engineering review PENDING / overall INCOMPLETE"
        )
        m, variants = group_data(details)
        self.cap_summary.setText(
            "\n".join(
                f"{v['candidate']} / {c['action']} / {c['model']}: "
                f"w0={c['cap_m']:.8g}m, theta_x={c['theta_x_rad']:.8g}rad, "
                f"theta_y={c['theta_y_rad']:.8g}rad; residuals [kN,kN m,kN m]="
                f"{c['residuals']}; compatibility={c['compatibility_m']:.3g}m; "
                f"converged={c['numerical_convergence']}, supported={c['supported']}"
                for v in variants
                for c in v["result"].get("cases", [])
            )
        )
        self.plots.clear()
        plan = QChart()
        plan.setTitle(
            "Design plan / +x,+y metre axes / "
            + m.get("name", "")
            + " / elastic-group-interaction/1"
        )
        for p in m.get("piles", []):
            s = QScatterSeries()
            s.setName(p["id"])
            s.append(p["x_m"], p["y_m"])
            plan.addSeries(s)
        if m.get("reference"):
            for label, p in [
                ("Cap ref", m["reference"]),
                *[(f"Load{i}", c) for i, c in enumerate(m["actions"], 1)],
            ]:
                s = QScatterSeries()
                s.setName(label)
                s.append(p["x_m"], p["y_m"])
                plan.addSeries(s)
        plan.createDefaultAxes()
        plan.legend().setAlignment(Qt.AlignmentFlag.AlignRight)
        for ax in plan.axes():
            vertical = ax.orientation().value == 2
            ax.setTitleText("Design y (m)" if vertical else "Design x (m)")
            key = "y_m" if vertical else "x_m"
            positions = [p[key] for p in m.get("piles", [])]
            positions += [p[key] for p in m.get("actions", [])]
            if positions:
                padding = max(0.5, (max(positions) - min(positions)) * 0.15)
                ax.setRange(min(positions) - padding, max(positions) + padding)
        self.plots.addTab(QChartView(plan), "Plan / spacing in model")
        self.response_table.setRowCount(0)
        for title, field, unit in (
            ("Pile head actions", "load_kN", "kN"),
            ("Pile head movements", "movement_m", "m"),
        ):
            chart = QChart()
            chart.setTitle(title + " / EXPERIMENTAL / " + m.get("name", ""))
            chart.legend().setAlignment(Qt.AlignmentFlag.AlignRight)
            for vi, variant in enumerate(variants, 1):
                for ci, c in enumerate(variant["result"].get("cases", [])):
                    s = QLineSeries()
                    label = variant["candidate"] + "/" + c["action"] + "/" + c["model"]
                    # Compact legend; complete names remain in the table and cap summary.
                    code = "I" if c["model"] == "Interaction" else "B"
                    ai = ci % max(1, len(m.get("actions", []))) + 1
                    s.setName(f"V{vi}/A{ai}/{code}" + ("" if c["supported"] else " DIAGNOSTIC"))
                    for i, p in enumerate(c["piles"]):
                        s.append(i + 1, p[field])
                        if field == "load_kN":
                            row = self.response_table.rowCount()
                            self.response_table.insertRow(row)
                            for col, value in enumerate(
                                (label, c["model"], p["id"], p["load_kN"], p["movement_m"])
                            ):
                                self.response_table.setItem(row, col, QTableWidgetItem(str(value)))
                    chart.addSeries(s)
            chart.createDefaultAxes()
            for ax in chart.axes():
                ax.setTitleText(
                    unit if ax.orientation().value == 2 else "Pile index (IDs in table)"
                )
            self.plots.addTab(QChartView(chart), title)

    def update_progress(self):
        try:
            while True:
                done, total = self.progress_queue.get_nowait()
                self.progress.setRange(0, total)
                self.progress.setValue(done)
        except Empty:
            pass
