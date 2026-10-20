"""Experimental model editor; numerical work and persistence use application services."""

import json
from queue import Empty, Queue
from threading import Event
from uuid import uuid4

from PySide6.QtCharts import QChart, QChartView, QLineSeries
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from geopy_lepro.application.reports.settlement_content import plot_specs
from geopy_lepro.application.settlement.demo import synthetic_model

from .components.fields import wrapped
from .investigation_widgets import ActivityTools


class SettlementWorkspace(QWidget):
    def __init__(self, session, author, task, changed, parent=None):
        super().__init__(parent)
        self.session, self.author, self.task, self.changed = session, author, task, changed
        self.service = session.settlements()
        self.record = None
        self.last_activity = None
        self.cancelled = Event()
        self.progress_queue = Queue()
        self.progress = QProgressBar()
        self.progress.setRange(0, 1)
        self.progress_timer = QTimer(self)
        self.progress_timer.timeout.connect(self.update_progress)
        self.progress_timer.start(80)
        layout = QVBoxLayout(self)
        layout.addWidget(
            wrapped(
                "EXPERIMENTAL / synthetic projects only. Single circular bored pile under"
                " monotonic compression. Explicit t-z/q-z curves and elastic stiffness. "
                "No serviceability approval; engineering validation pending."
            )
        )
        self.sources = QComboBox()
        self.models = QComboBox()
        self.waters = QComboBox()
        self.runs = QComboBox()
        self.tests = QComboBox()
        for label, widget in (
            ("Saved inputs", self.sources),
            ("Approved ground", self.models),
            ("Approved groundwater", self.waters),
            ("Prediction runs", self.runs),
            ("Stored static-test revision (current shown)", self.tests),
        ):
            layout.addWidget(wrapped(label))
            layout.addWidget(widget)
        row = QHBoxLayout()
        layout.addLayout(row)
        for label, action in (
            ("Refresh", self.refresh),
            ("Load input", self.load),
            ("Fill SYNTHETIC example", self.demo),
            ("Save input revision", self.save),
            ("Run analysis", self.run),
            ("Cancel", self.cancelled.set),
            ("Inspect run", self.inspect),
        ):
            button = QPushButton(label)
            button.clicked.connect(action)
            row.addWidget(button)
        self.editor = QPlainTextEdit()
        self.editor.setMinimumHeight(350)
        layout.addWidget(self.editor)
        layout.addWidget(
            wrapped(
                "Sensitivity variants JSON: explicit list of [label, settings object, "
                "load steps]. Empty list runs original only."
            )
        )
        self.sensitivity = QPlainTextEdit("[]")
        self.sensitivity.setMaximumHeight(90)
        layout.addWidget(self.sensitivity)
        layout.addWidget(
            wrapped(
                "Comparison declarations JSON: load_reference, movement_reference, "
                "construction_differences, purpose. Geometry mismatch is reported, not "
                "accepted. Manual calibration: supply adjusted parameter fields and "
                "reason; creates a separate copy."
            )
        )
        self.declarations = QPlainTextEdit("{}")
        self.declarations.setMaximumHeight(100)
        layout.addWidget(self.declarations)
        row = QHBoxLayout()
        layout.addLayout(row)
        for label, action in (
            ("Compare selected static revision", self.compare),
            ("Create calibrated copy from editor", self.calibrate),
        ):
            button = QPushButton(label)
            button.clicked.connect(action)
            row.addWidget(button)
        layout.addWidget(self.progress)
        self.status = wrapped("Save explicit inputs before calculation.")
        layout.addWidget(self.status)
        self.plots = QTabWidget()
        self.plots.setMinimumHeight(380)
        layout.addWidget(self.plots)
        self.details = QPlainTextEdit()
        self.details.setReadOnly(True)
        layout.addWidget(self.details)
        self.tools = ActivityTools(session, task, lambda: self.last_activity, changed)
        layout.addWidget(self.tools)
        self.refresh()

    def refresh(self):
        records = self.session.list_records()
        for box, kinds in (
            (self.sources, {"settlement:input"}),
            (self.models, {"ground:model"}),
            (self.waters, {"ground:water"}),
            (self.runs, {"settlement:job"}),
            (self.tests, {"static:run"}),
        ):
            selected = box.currentData()
            box.clear()
            for r in records:
                if r.kind in kinds:
                    box.addItem(
                        f"{r.payload.get('name', r.key)} / r{r.revision} / "
                        f"{r.execution}/{r.review}/{r.freshness}",
                        r.key,
                    )
            if selected:
                box.setCurrentIndex(box.findData(selected))

    def demo(self):
        self.record = None
        self.editor.setPlainText(json.dumps(synthetic_model(), indent=2))

    def load(self):
        self.record = self.session.read_record(self.sources.currentData())
        if self.record:
            self.editor.setPlainText(json.dumps(self.record.payload, indent=2))

    def saved(self, record):
        self.record = record
        self.refresh()
        self.editor.setPlainText(json.dumps(record.payload, indent=2))
        self.last_activity = next(
            a.activity_id for a in self.session.activities() if record.record_id in a.entity_ids
        )
        self.status.setText(
            f"Saved r{record.revision}; experimental, engineering acceptance pending"
        )
        self.changed()

    def save(self):
        try:
            value = json.loads(self.editor.toPlainText())
            value.update(model_key=self.models.currentData(), water_key=self.waters.currentData())
        except ValueError as error:
            self.status.setText(str(error))
            return
        self.task(
            lambda: self.service.save(
                self.record.key if self.record else "settlement:input:" + str(uuid4()),
                value,
                self.record.revision if self.record else 0,
                self.author,
            ),
            self.saved,
        )

    def run(self):
        if not self.record:
            self.status.setText("Save input first")
            return
        try:
            variants = json.loads(self.sensitivity.toPlainText())
        except ValueError as error:
            self.status.setText(str(error))
            return
        try:
            if json.loads(self.editor.toPlainText()) != self.record.payload:
                self.status.setText("Unsaved model edits: save a new revision before running")
                return
        except ValueError as error:
            self.status.setText(str(error))
            return
        self.cancelled.clear()
        self.task(
            lambda: self.service.run(
                self.record.key,
                self.author,
                self.cancelled.is_set,
                progress=lambda done, total: self.progress_queue.put((done, total)),
                sensitivity=variants,
            ),
            self.finished,
        )

    def update_progress(self):
        try:
            while True:
                done, total = self.progress_queue.get_nowait()
                self.progress.setRange(0, total)
                self.progress.setValue(done)
        except Empty:
            pass

    def finished(self, activity):
        self.last_activity = activity.activity_id
        self.show(activity.snapshot.payload["details"])
        self.refresh()
        self.changed()

    def inspect(self):
        record = self.session.read_record(self.runs.currentData())
        if record:
            self.last_activity = next(
                a.activity_id for a in self.session.activities() if record.record_id in a.entity_ids
            )
            self.show(
                dict(
                    record.payload, current_freshness=record.freshness, current_review=record.review
                )
            )

    def show(self, details):
        self.details.setPlainText(json.dumps(details, indent=2))
        self.status.setText(
            f"Execution {details.get('state')} / "
            f"freshness {details.get('current_freshness', 'at calculation')} / "
            "engineering acceptance pending / no SLS approval"
        )
        self.plots.clear()
        for spec in plot_specs(details):
            chart = QChart()
            chart.setTitle(spec["title"])
            for row in spec["series"]:
                series = QLineSeries()
                series.setName(row["label"])
                for x, y in zip(row["x"], row["y"], strict=False):
                    series.append(x, y)
                chart.addSeries(series)
            chart.createDefaultAxes()
            for axis in chart.axes():
                axis.setTitleText(spec["y"] if axis.orientation().value == 2 else spec["x"])
                if spec["depth"] and axis.orientation().value == 2:
                    axis.setReverse(True)
            self.plots.addTab(QChartView(chart), spec["title"])

    def compare(self):
        try:
            decl = json.loads(self.declarations.toPlainText())
        except ValueError as error:
            self.status.setText(str(error))
            return
        test = self.session.read_record(self.tests.currentData())
        if not test:
            return
        self.task(
            lambda: self.service.compare(
                self.runs.currentData(),
                test.key,
                decl.get("static_revision", test.revision),
                decl,
                self.author,
            ),
            self.compared,
        )

    def compared(self, record):
        self.last_activity = next(
            a.activity_id for a in self.session.activities() if record.record_id in a.entity_ids
        )
        self.show(dict(record.payload, current_freshness=record.freshness))
        self.changed()

    def calibrate(self):
        if not self.record:
            return
        try:
            edited = json.loads(self.editor.toPlainText())
            decl = json.loads(self.declarations.toPlainText())
            adjusted = {
                k: edited[k]
                for k in ("elastic_modulus_kPa", "stiffness_provenance", "layers", "base")
                if edited[k] != self.record.payload[k]
            }
            reason = decl["reason"]
        except (KeyError, ValueError) as error:
            self.status.setText(str(error))
            return
        test = self.session.read_record(self.tests.currentData())
        if test:
            self.task(
                lambda: self.service.calibrate(
                    self.record.key,
                    adjusted,
                    test.key,
                    decl.get("static_revision", test.revision),
                    reason,
                    self.author,
                ),
                self.saved,
            )
