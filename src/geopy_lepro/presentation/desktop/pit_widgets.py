"""Experimental PIT editor and individual-impact viewer, using application ports."""

import json
from queue import Empty, Queue
from threading import Event

from PySide6.QtCharts import QChart, QChartView, QLineSeries
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QLineEdit,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from geopy_lepro.application.pit import demo
from geopy_lepro.application.reports.pit_content import pit_plot_specs, pit_result

from .components.fields import wrapped
from .investigation_widgets import ActivityTools


class PitWorkspace(QWidget):
    def __init__(self, session, author, task, changed, parent=None):
        super().__init__(parent)
        self.session, self.author, self.task, self.changed = session, author, task, changed
        self.service = session.pit()
        self.setup_record = None
        self.profile_record = None
        self.import_record = None
        self.interpretation_record = None
        self.last_activity = None
        self.cancelled = Event()
        self.queue = Queue()
        self.shown = {}
        root = QVBoxLayout(self)
        root.addWidget(
            wrapped(
                "EXPERIMENTAL low-strain PIT / synthetic processing only. ASTM D5882-16"
                " withdrawn 2025. No toe identification, defect diagnosis, capacity or "
                "acceptance. Specialist and field validation pending."
            )
        )
        self.tabs = QTabWidget()
        root.addWidget(self.tabs)

        def tab(label):
            body = QWidget()
            layout = QVBoxLayout(body)
            self.tabs.addTab(body, label)
            return layout

        def editor(layout, label, height=190):
            layout.addWidget(wrapped(label))
            e = QPlainTextEdit("{}")
            e.setMinimumHeight(height)
            layout.addWidget(e)
            return e

        def buttons(layout, items):
            row = QHBoxLayout()
            layout.addLayout(row)
            for text, action in items:
                b = QPushButton(text)
                b.clicked.connect(action)
                row.addWidget(b)

        setup = tab("Test and instruments")
        self.installations = QComboBox()
        self.calibrations = QComboBox()
        self.setups = QComboBox()
        for w in (self.installations, self.calibrations, self.setups):
            setup.addWidget(w)
        buttons(
            setup,
            [
                ("Prepare SYNTHETIC PIT evidence", self.prepare_demo),
                ("Refresh sources", self.refresh),
                ("Fill SYNTHETIC setup", self.demo_setup),
                ("Load setup", self.load_setup),
                ("Save setup revision", self.save_setup),
            ],
        )
        self.setup_editor = editor(
            setup,
            (
                "Explicit test metadata, per-impact units/scaling/position and "
                "calibration. Add calibration files through Audit & Files."
            ),
        )
        imp = tab("Import and validation")
        self.sheets = QComboBox()
        imp.addWidget(self.sheets)
        buttons(
            imp,
            [
                ("CSV template", lambda: self.template("csv")),
                ("XLSX template", lambda: self.template("xlsx")),
                ("Choose CSV/XLSX", self.choose_file),
                ("Cancel import", self.cancelled.set),
                ("Validate mapped rows", self.validate_import),
                ("Confirm import", self.commit),
            ],
        )
        self.mapping = editor(imp, "One-to-one mapping JSON; decimal must be dot or comma", 80)
        self.mapping.setPlainText(
            json.dumps(
                dict(
                    mapping={f: f for f in ("impact_id", "sample_index", "time", "value")},
                    decimal="dot",
                    examples_confirmed=False,
                ),
                indent=2,
            )
        )
        self.import_preview = QPlainTextEdit()
        self.import_preview.setReadOnly(True)
        imp.addWidget(self.import_preview)
        processing = tab("Processing profile")
        self.raws = QComboBox()
        self.profiles = QComboBox()
        self.runs = QComboBox()
        for w in (self.raws, self.profiles, self.runs):
            processing.addWidget(w)
        buttons(
            processing,
            [
                ("Fill SYNTHETIC pipeline", self.demo_profile),
                ("Load profile", self.load_profile),
                ("Save profile revision", self.save_profile),
                ("Process selected raw", self.process),
                ("Cancel", self.cancelled.set),
                ("Inspect stored run", self.inspect_run),
            ],
        )
        self.profile_editor = editor(
            processing,
            (
                "Reversible pipeline; selected impacts/exclusions and explicit time-"
                "zero, baseline, integration, filter, amplification"
            ),
        )
        self.markers = editor(
            processing,
            (
                "User candidates, wave-speed evidence/bounds, uncertainty and "
                "unobservable intervals. No automatic toe/defect label."
            ),
            140,
        )
        interpret = tab("Interpretation and specialist review")
        self.interpretations = QComboBox()
        interpret.addWidget(self.interpretations)
        self.interpretation_editor = editor(
            interpret,
            (
                "Interpretation JSON: notes, recommendations, limitations, "
                "length_assessment='inconclusive', evidence_keys list. Links preserve "
                "installation/concrete/other test revisions."
            ),
        )
        buttons(
            interpret,
            [
                ("Save interpretation revision", self.save_interpretation),
                ("Load interpretation", self.load_interpretation),
            ],
        )
        self.review_target = QComboBox()
        self.review_target.addItems(["submitted", "checked", "approved", "superseded"])
        self.reviewer = QLineEdit()
        self.reviewer.setPlaceholderText("Specialist/reviewer name (local unverified attribution)")
        self.role = QLineEdit()
        self.role.setPlaceholderText("Specialist qualification/role")
        self.reason = QLineEdit()
        self.reason.setPlaceholderText("Review rationale and recommendation disposition")
        for w in (self.review_target, self.reviewer, self.role, self.reason):
            interpret.addWidget(w)
        buttons(interpret, [("Record specialist review", self.review)])
        results = tab("Signals and quality")
        self.impact_view = QComboBox()
        results.addWidget(self.impact_view)
        results.addWidget(
            wrapped("Quality findings, uncertainty and repeatability (not acceptance)")
        )
        self.quality_details = QPlainTextEdit()
        self.quality_details.setReadOnly(True)
        self.quality_details.setMinimumHeight(170)
        results.addWidget(self.quality_details)
        self.plots = QTabWidget()
        self.plots.setMinimumHeight(400)
        results.addWidget(self.plots)
        self.result_details = QPlainTextEdit()
        self.result_details.setReadOnly(True)
        results.addWidget(self.result_details)
        self.impact_view.currentIndexChanged.connect(self.draw)
        self.status = wrapped("Choose or save test metadata first.")
        root.addWidget(self.status)
        self.progress = QProgressBar()
        root.addWidget(self.progress)
        self.tools = ActivityTools(session, task, lambda: self.last_activity, changed)
        root.addWidget(self.tools)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(80)
        self.refresh()

    def tick(self):
        try:
            while True:
                done, total = self.queue.get_nowait()
                self.progress.setRange(0, total)
                self.progress.setValue(done)
        except Empty:
            pass

    def refresh(self):
        records = self.session.list_records()
        for box, kind in (
            (self.installations, "construction:installation"),
            (self.setups, "pit:setup"),
            (self.raws, "pit:raw"),
            (self.profiles, "pit:profile"),
            (self.runs, "pit:job"),
            (self.interpretations, "pit:interpretation"),
        ):
            selected = box.currentData()
            box.clear()
            for r in records:
                if r.kind == kind:
                    box.addItem(
                        f"{r.payload.get('test_id', r.payload.get('name', r.key))} / "
                        f"r{r.revision} / {r.execution}/{r.review}/{r.freshness}",
                        r.key,
                    )
            if box.findData(selected) >= 0:
                box.setCurrentIndex(box.findData(selected))
        self.calibrations.clear()
        for a in self.session.attachments():
            self.calibrations.addItem(a["name"], a["attachment_id"])

    def prepare_demo(self):
        def prepared(data):
            self.refresh()
            self.installations.setCurrentIndex(
                self.installations.findData(data["installation_key"])
            )
            self.calibrations.setCurrentIndex(
                self.calibrations.findData(data["calibration_attachment_id"])
            )
            self.status.setText("SYNTHETIC evidence created; source CSV: " + data["source"])

        self.task(lambda: self.session.seed_pit_demo(self.author), prepared)

    def demo_setup(self):
        record = self.session.read_record(self.installations.currentData())
        if not record or not self.calibrations.currentData():
            self.status.setText("Choose a stored installation and calibration attachment")
            return
        if not self.session.read_record("project").payload.get("synthetic"):
            self.status.setText("Synthetic example requires SYNTHETIC project")
            return
        self.setup_record = None
        self.setup_editor.setPlainText(
            json.dumps(demo.setup(record, self.calibrations.currentData()), indent=2)
        )

    def load_setup(self):
        self.setup_record = self.session.read_record(self.setups.currentData())
        if self.setup_record:
            self.setup_editor.setPlainText(json.dumps(self.setup_record.payload, indent=2))

    def saved(self, record):
        self.refresh()
        self.last_activity = next(
            a.activity_id for a in self.session.activities() if record.record_id in a.entity_ids
        )
        self.status.setText(
            f"Saved {record.kind} r{record.revision} / {record.review}/{record.freshness}; "
            "specialist acceptance pending"
        )
        self.changed()
        if record.kind == "pit:setup":
            self.setup_record = record
            self.setup_editor.setPlainText(json.dumps(record.payload, indent=2))
        if record.kind == "pit:profile":
            self.profile_record = record
            self.profile_editor.setPlainText(json.dumps(record.payload, indent=2))
        if record.kind == "pit:interpretation":
            self.interpretation_record = record
            self.interpretation_editor.setPlainText(json.dumps(record.payload, indent=2))

    def save_editor(self, kind, editor, record, extra=None):
        try:
            value = json.loads(editor.toPlainText())
            value.update(extra or {})
        except ValueError as error:
            self.status.setText(str(error))
            return
        self.task(
            lambda: self.service.save(
                kind,
                value,
                self.author,
                record.key if record else None,
                record.revision if record else 0,
            ),
            self.saved,
        )

    def save_setup(self):
        self.save_editor("setup", self.setup_editor, self.setup_record)

    def template(self, fmt):
        path, _ = QFileDialog.getSaveFileName(
            self, "Save PIT template", "PIT-pit-signal-1." + fmt, f"{fmt.upper()} (*.{fmt})"
        )
        if path:
            self.task(
                lambda: self.service.files.template(path),
                lambda p: self.status.setText("Template saved: " + str(p)),
            )

    def choose_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Choose documented PIT export", "", "CSV/XLSX (*.csv *.xlsx)"
        )
        if path:
            self.cancelled.clear()
            self.task(
                lambda: self.service.begin_import(
                    self.setups.currentData(),
                    path,
                    self.author,
                    self.cancelled.is_set,
                    lambda a, b: self.queue.put((a, b)),
                ),
                self.imported,
            )

    def imported(self, record):
        self.import_record = record
        self.sheets.clear()
        for name in record.payload.get("tables", {}):
            self.sheets.addItem(name)
        self.import_preview.setPlainText(json.dumps(record.payload, indent=2))
        self.saved(record)

    def validate_import(self):
        if not self.import_record:
            return
        try:
            config = json.loads(self.mapping.toPlainText())
        except ValueError as error:
            self.status.setText(str(error))
            return
        self.task(
            lambda: self.service.validate_import(
                self.import_record.key,
                self.sheets.currentText(),
                config["mapping"],
                config["decimal"],
                self.author,
                config.get("examples_confirmed", False),
            ),
            self.imported,
        )

    def commit(self):
        if not self.import_record:
            return
        try:
            config = json.loads(self.mapping.toPlainText())
            if config["mapping"] != self.import_record.payload.get("mapping") or config[
                "decimal"
            ] != self.import_record.payload.get("decimal"):
                self.status.setText("Mapping changed since preview; validate again")
                return
        except (ValueError, KeyError) as error:
            self.status.setText(str(error))
            return
        self.task(
            lambda: self.service.commit(
                self.import_record.key, self.author, config.get("confirm_revision", False)
            ),
            self.saved,
        )

    def demo_profile(self):
        self.profile_record = None
        self.profile_editor.setPlainText(
            json.dumps(demo.profile(self.setups.currentData()), indent=2)
        )
        self.markers.setPlainText(json.dumps(demo.interpretation(), indent=2))

    def load_profile(self):
        self.profile_record = self.session.read_record(self.profiles.currentData())
        if self.profile_record:
            self.profile_editor.setPlainText(json.dumps(self.profile_record.payload, indent=2))

    def save_profile(self):
        self.save_editor(
            "profile",
            self.profile_editor,
            self.profile_record,
            dict(setup_key=self.setups.currentData()),
        )

    def process(self):
        try:
            profile = self.session.read_record(self.profiles.currentData())
            settings = json.loads(self.profile_editor.toPlainText())
            interpretation = json.loads(self.markers.toPlainText())
            if not profile or settings != profile.payload:
                self.status.setText("Save profile edits explicitly before processing")
                return
        except ValueError as error:
            self.status.setText(str(error))
            return
        self.cancelled.clear()
        self.task(
            lambda: self.service.process(
                self.raws.currentData(),
                profile.key,
                interpretation,
                self.author,
                self.cancelled.is_set,
                lambda a, b: self.queue.put((a, b)),
            ),
            self.finished,
        )

    def finished(self, activity):
        self.last_activity = activity.activity_id
        self.shown = activity.snapshot.payload["details"]
        self.show_result()
        self.refresh()
        self.changed()

    def inspect_run(self):
        record = self.session.read_record(self.runs.currentData())
        if record:
            self.last_activity = next(
                a.activity_id for a in self.session.activities() if record.record_id in a.entity_ids
            )
            self.shown = dict(
                record.payload, current_freshness=record.freshness, current_review=record.review
            )
            self.show_result()

    def show_result(self):
        result = pit_result(self.shown)
        self.quality_details.setPlainText(
            json.dumps(
                dict(
                    processing_findings=result.get("findings", []),
                    impact_findings=[
                        dict(
                            impact_id=p["id"],
                            findings=p["findings"],
                            record_geometry_check=p.get("record_geometry_check"),
                        )
                        for p in result.get("impacts", [])
                    ],
                    repeatability=result.get("repeatability", []),
                    candidate_estimates=result.get("reflections", []),
                    unobservable_intervals=result.get("interpretation_basis", {}).get(
                        "unobservable_intervals", []
                    ),
                    validation="Specialist/field validation pending; no acceptance assessment",
                ),
                indent=2,
            )
        )
        self.impact_view.clear()
        for impact in pit_result(self.shown).get("impacts", []):
            self.impact_view.addItem(impact["id"] + " / " + impact["position"], impact["id"])
        self.result_details.setPlainText(json.dumps(self.shown, indent=2))
        self.draw()
        self.status.setText(
            f"PIT execution {self.shown.get('state')} / "
            f"freshness {self.shown.get('current_freshness', 'at processing')} / "
            "length inconclusive; no acceptance"
        )
        self.tabs.setCurrentIndex(4)

    def draw(self):
        self.plots.clear()
        for spec in pit_plot_specs(self.shown, self.impact_view.currentData()):
            chart = QChart()
            chart.setTitle(spec["title"])
            for row in spec["series"]:
                series = QLineSeries()
                series.setName(row["label"])
                series.setPointsVisible(len(row["x"]) == 1)
                for x, y in zip(row["x"], row["y"], strict=True):
                    series.append(x, y)
                chart.addSeries(series)
            chart.createDefaultAxes()
            for axis in chart.axes():
                axis.setTitleText(spec["y"] if axis.orientation().value == 2 else spec["x"])
            self.plots.addTab(QChartView(chart), spec["title"])

    def save_interpretation(self):
        self.save_editor(
            "interpretation",
            self.interpretation_editor,
            self.interpretation_record,
            dict(run_key=self.runs.currentData()),
        )

    def load_interpretation(self):
        self.interpretation_record = self.session.read_record(self.interpretations.currentData())
        if self.interpretation_record:
            self.interpretation_editor.setPlainText(
                json.dumps(self.interpretation_record.payload, indent=2)
            )

    def review(self):
        record = self.interpretation_record
        if record:
            self.task(
                lambda: self.session.pit_review(
                    record.key,
                    record.revision,
                    self.review_target.currentText(),
                    self.reviewer.text(),
                    self.reason.text(),
                    self.role.text(),
                ),
                self.saved,
            )
