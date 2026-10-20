"""Explicit section editor; mechanics and persistence remain in application services."""

import json
from queue import Empty, Queue
from threading import Event

from PySide6.QtCharts import QChart, QChartView, QLineSeries, QScatterSeries
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QBrush, QColor, QPen
from PySide6.QtWidgets import (
    QComboBox,
    QGraphicsScene,
    QGraphicsView,
    QHBoxLayout,
    QPlainTextEdit,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from geopy_lepro.application.reports.structural_content import structural_data
from geopy_lepro.application.structural.demo import blank_model, create_demo, pending_basis

from .components.fields import wrapped
from .investigation_widgets import ActivityTools


class StructuralWorkspace(QWidget):
    def __init__(self, session, author, task, changed, parent=None):
        super().__init__(parent)
        self.session, self.author, self.task, self.changed = session, author, task, changed
        self.service = session.structural()
        self.record, self.last_activity = None, None
        self.cancelled, self.progress_queue = Event(), Queue()
        layout = QVBoxLayout(self)
        layout.addWidget(
            wrapped(
                "EXPERIMENTAL circular RC section / static compression and uniaxial bending. "
                "Explicit material analysis inputs are not verified Eurocode design values. "
                "No formal structural pass/fail. EC2 edition, Annex/project provisions, licensed "
                "copy and independent structural reviewer PENDING. Member stability, second "
                "order, restraint, SLS, durability, detailing and cap checks UNAVAILABLE."
            )
        )
        self.sources, self.runs = QComboBox(), QComboBox()
        layout.addWidget(wrapped("Saved section setups / exact source revisions:"))
        layout.addWidget(self.sources)
        layout.addWidget(wrapped("Stored numerical runs:"))
        layout.addWidget(self.runs)
        row = QHBoxLayout()
        layout.addLayout(row)
        for label, action in (
            ("Refresh", self.refresh),
            ("New blank setup", self.new),
            ("Load setup", self.load),
            ("SYNTHETIC demonstration", self.demo),
            ("Save setup revision", self.save),
            ("Inspect stored run", self.inspect),
        ):
            b = QPushButton(label)
            b.clicked.connect(action)
            row.addWidget(b)
        self.editor = QPlainTextEdit("{}")
        self.editor.setMinimumHeight(300)
        layout.addWidget(
            wrapped(
                "Complete model / material provenance / actions / units / references JSON. "
                "No engineering defaults. See docs/user/Structural_Section_Workflow.md."
            )
        )
        layout.addWidget(self.editor)
        self.bars = QTableWidget(0, 4)
        self.bars.setHorizontalHeaderLabels(["Bar ID", "x m", "y m", "Diameter m"])
        layout.addWidget(
            wrapped("Reinforcement: edit table then Apply bar edits; x symmetry is required.")
        )
        layout.addWidget(self.bars)
        row = QHBoxLayout()
        layout.addLayout(row)
        for label, action in (
            ("Refresh bars / drawing", self.fill_bars),
            ("Add bar", self.add_bar),
            ("Remove selected bar", self.remove_bar),
            ("Apply bar edits", self.apply_bars),
        ):
            b = QPushButton(label)
            b.clicked.connect(action)
            row.addWidget(b)
        self.basis = QPlainTextEdit(json.dumps(pending_basis(), indent=2))
        self.basis.setMaximumHeight(130)
        layout.addWidget(
            wrapped("Versioned standard profile draft; recording does not adopt or enable it:")
        )
        layout.addWidget(self.basis)
        b = QPushButton("Record standard-profile draft (no adoption)")
        b.clicked.connect(self.save_basis)
        layout.addWidget(b)
        self.sensitivity = QPlainTextEdit("[]")
        self.sensitivity.setMaximumHeight(90)
        layout.addWidget(
            wrapped(
                "Optional numerical sensitivity: [{label, model}] with complete explicit inputs."
            )
        )
        layout.addWidget(self.sensitivity)
        self.notes = QPlainTextEdit()
        self.notes.setPlaceholderText("Review submission / unresolved issues; no approval")
        self.notes.setMaximumHeight(60)
        layout.addWidget(self.notes)
        row = QHBoxLayout()
        layout.addLayout(row)
        for label, action in (
            ("Run numerical section analysis", self.run),
            ("Cancel", self.cancelled.set),
            ("Record SYN analytical benchmarks", self.verify),
            ("Submit review notes", self.review),
        ):
            b = QPushButton(label)
            b.clicked.connect(action)
            row.addWidget(b)
        self.status = wrapped("Save a complete explicit setup before running.")
        layout.addWidget(self.status)
        self.progress = wrapped("No numerical job running")
        layout.addWidget(self.progress)
        self.plots = QTabWidget()
        self.plots.setMinimumHeight(380)
        layout.addWidget(self.plots)
        self.details = QPlainTextEdit()
        self.details.setReadOnly(True)
        self.details.setMinimumHeight(200)
        layout.addWidget(self.details)
        self.tools = ActivityTools(session, task, lambda: self.last_activity, changed)
        layout.addWidget(self.tools)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_progress)
        self.timer.start(80)
        self.refresh()

    def refresh(self):
        for box, kind in ((self.sources, "structural:input"), (self.runs, "structural:job")):
            old = box.currentData()
            box.clear()
            for r in self.session.list_records():
                if r.kind == kind:
                    box.addItem(
                        f"{r.payload.get('name', r.key)} / r{r.revision} / "
                        f"{r.execution}/{r.freshness}",
                        r.key,
                    )
            if old and box.findData(old) >= 0:
                box.setCurrentIndex(box.findData(old))

    def set_editor(self, value):
        self.editor.setPlainText(json.dumps(value, indent=2))
        self.fill_bars()

    def demo(self):
        self.record = None
        self.task(lambda: create_demo(self.session, self.author), self.set_editor)

    def new(self):
        self.record = None
        self.set_editor(blank_model())

    def load(self):
        self.record = self.session.read_record(self.sources.currentData())
        if self.record:
            self.set_editor(self.record.payload)

    def fill_bars(self):
        try:
            m = json.loads(self.editor.toPlainText())
            bars = m.get("bars", [])
            self.bars.setRowCount(len(bars))
            for i, b in enumerate(bars):
                for j, k in enumerate(("id", "x_m", "y_m", "diameter_m")):
                    self.bars.setItem(i, j, QTableWidgetItem(str(b.get(k))))
            if m.get("diameter_m"):
                self.show_details(dict(record=m))
        except (ValueError, KeyError, TypeError) as e:
            self.status.setText(str(e))

    def add_bar(self):
        self.bars.insertRow(self.bars.rowCount())

    def remove_bar(self):
        if self.bars.currentRow() >= 0:
            self.bars.removeRow(self.bars.currentRow())

    def apply_bars(self):
        try:
            m = json.loads(self.editor.toPlainText())
            m["bars"] = [
                dict(
                    id=self.bars.item(i, 0).text(),
                    x_m=float(self.bars.item(i, 1).text()),
                    y_m=float(self.bars.item(i, 2).text()),
                    diameter_m=float(self.bars.item(i, 3).text()),
                )
                for i in range(self.bars.rowCount())
            ]
            self.set_editor(m)
        except (ValueError, KeyError, AttributeError) as e:
            self.status.setText(str(e))

    def save(self):
        try:
            value = json.loads(self.editor.toPlainText())
        except ValueError as e:
            self.status.setText(str(e))
            return
        key, rev = (self.record.key, self.record.revision) if self.record else (None, 0)
        self.task(lambda: self.service.save(key, value, rev, self.author), self.saved)

    def saved(self, record):
        self.record = record
        self.set_editor(record.payload)
        self.recorded(record)

    def recorded(self, record):
        self.last_activity = next(
            a.activity_id for a in self.session.activities() if record.record_id in a.entity_ids
        )
        self.status.setText(
            f"Saved r{record.revision}; EXPERIMENTAL / formal structural conclusions DISABLED"
        )
        self.refresh()
        self.changed()

    def save_basis(self):
        try:
            value = json.loads(self.basis.toPlainText())
        except ValueError as e:
            self.status.setText(str(e))
            return
        self.task(lambda: self.service.save_basis(value, self.author), self.recorded)

    def run(self):
        try:
            if not self.record or json.loads(self.editor.toPlainText()) != self.record.payload:
                self.status.setText("Save all input edits before running")
                return
            variants = json.loads(self.sensitivity.toPlainText())
        except ValueError as e:
            self.status.setText(str(e))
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
        self.task(lambda: self.service.request_review(key, notes, self.author), self.recorded)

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
            "Numerical verification recorded; engineering validation NOT ASSESSED / review PENDING"
        )
        self.changed()

    def show_details(self, d):
        self.details.setPlainText(json.dumps(d, indent=2))
        while self.plots.count():
            old = self.plots.widget(0)
            self.plots.removeTab(0)
            old.deleteLater()
        self.status.setText(
            f"{d.get('state', 'snapshot')} / {d.get('current_freshness', 'stored revision')} / "
            "EXPERIMENTAL / overall INCOMPLETE / no structural pass/fail"
        )
        m, variants = structural_data(d)
        scene = QGraphicsScene()
        if m.get("diameter_m"):
            r = m["diameter_m"] / 2
            scale = 300 / m["diameter_m"]
            scene.addEllipse(
                -r * scale, -r * scale, 2 * r * scale, 2 * r * scale, QPen(QColor("navy"))
            )
            for b in m["bars"]:
                x, y, rb = b["x_m"] * scale, -b["y_m"] * scale, b["diameter_m"] * scale / 2
                scene.addEllipse(
                    x - rb, y - rb, 2 * rb, 2 * rb, QPen(QColor("navy")), QBrush(QColor("navy"))
                )
                label = scene.addText(b["id"])
                label.setPos(x + 4, y)
        view = QGraphicsView(scene)
        scene.setParent(view)
        view.setMinimumHeight(330)
        self.plots.addTab(view, "Conceptual section / +x right,+y up / m in table")
        for title, field, unit in (
            ("Strain-boundary locus", "locus", "kN"),
            ("Bar strain", "strain", "1"),
            ("Bar stress", "stress_kPa", "kPa"),
        ):
            chart = QChart()
            chart.setTitle(title + " / EXPERIMENTAL; no code envelope acceptance")
            for i, v in enumerate(variants, 1):
                result = v["result"]
                if field == "locus":
                    s = QLineSeries()
                    s.setName(f"V{i}: {v['candidate']}")
                    for p in result.get("locus", []):
                        s.append(p["Mx_kNm"], p["N_kN"])
                    chart.addSeries(s)
                for j, a in enumerate(result.get("actions", []), 1):
                    s = QScatterSeries()
                    s.setName(f"V{i}/A{j} " + ("matched" if a["matched"] else "UNRESOLVED"))
                    if field == "locus":
                        s.append(a["action"]["Mx_kNm"], a["action"]["N_kN"])
                    else:
                        for b in a["response"]["bars"]:
                            s.append(b[field], b["y_m"])
                    chart.addSeries(s)
                    if field != "locus":
                        concrete = QLineSeries()
                        concrete.setName(f"V{i}/A{j} concrete")
                        for p in a["response"].get("concrete_profile", []):
                            concrete.append(p[field], p["y_m"])
                        chart.addSeries(concrete)
            chart.createDefaultAxes()
            chart.legend().setAlignment(Qt.AlignmentFlag.AlignRight)
            for ax in chart.axes():
                ax.setTitleText(
                    ("N compression (kN)" if field == "locus" else "y (m)")
                    if ax.orientation().value == 2
                    else ("Mx (kN m)" if field == "locus" else unit)
                )
            self.plots.addTab(QChartView(chart), title)

    def update_progress(self):
        try:
            while True:
                a, b = self.progress_queue.get_nowait()
                self.progress.setText(f"Progress {a}/{b}; EXPERIMENTAL")
        except Empty:
            pass
