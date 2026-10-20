"""Offline monitoring widgets. Formulas and persistence live in services."""

import json
from datetime import UTC, date, datetime
from pathlib import Path
from threading import Event

from PySide6.QtCharts import QChart, QChartView, QLineSeries, QScatterSeries
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QTableWidget,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from geopy_lepro.application.monitoring import demo
from geopy_lepro.application.projects.contracts import ProjectError
from geopy_lepro.domain.monitoring import FIELDS, timestamp

from .components.fields import wrapped
from .investigation_widgets import ActivityTools, set_rows


def button(label, slot, layout):
    b = QPushButton(label)
    b.clicked.connect(slot)
    layout.addWidget(b)
    return b


def table(headers):
    t = QTableWidget(0, len(headers))
    t.setHorizontalHeaderLabels(headers)
    t.setAlternatingRowColors(True)
    return t


class MonitoringImportWizard(QDialog):
    def __init__(self, workspace):
        super().__init__(workspace)
        self.w, self.api, self.record = workspace, workspace.api, None
        self.cancelled = Event()
        self.setWindowTitle("GeoPy.lePRO — monitoring import / original evidence retained")
        self.resize(1100, 780)
        layout = QVBoxLayout(self)
        button("Choose CSV/XLSX", self.choose, layout)
        button("Download blank template", workspace.template, layout)
        self.status = wrapped(
            "Choose file → select sheet → map → confirm units/references "
            "→ preview/resolve → confirm import"
        )
        layout.addWidget(self.status)
        self.sheet = QComboBox()
        layout.addWidget(self.sheet)
        button("Map selected sheet", self.map_sheet, layout)
        self.map_box = QWidget()
        self.mapping_form = QFormLayout(self.map_box)
        self.mapping = {}
        layout.addWidget(self.map_box)
        self.confirm = QCheckBox(
            "I confirm known timestamp offsets, dot decimals, "
            "explicit units and exact reference datums"
        )
        layout.addWidget(self.confirm)
        self.exclusions = QLineEdit("{}")
        self.exclusions.setPlaceholderText(
            'Explicit exclusions JSON: {"source row number": "reason"}'
        )
        layout.addWidget(self.exclusions)
        button("Preview and validate / revalidate exclusions", self.validate, layout)
        self.preview = table(
            ["Source row", "Original", "Normalized", "Findings", "Excluded / reason"]
        )
        layout.addWidget(self.preview)
        self.commit_button = button("Confirm transactional import", self.commit, layout)
        self.commit_button.setEnabled(False)
        button("Cancel import", self.reject, layout)
        for field in (self.exclusions,):
            field.textChanged.connect(lambda: self.commit_button.setEnabled(False))
        self.confirm.toggled.connect(lambda: self.commit_button.setEnabled(False))

    def choose(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Monitoring observations", filter="CSV/XLSX (*.csv *.xlsx)"
        )
        if path:
            self.load_file(Path(path))

    def load_file(self, path):
        self.w.task(
            lambda: self.api.start_import(path, self.w.author, self.cancelled.is_set), self.loaded
        )

    def loaded(self, record):
        self.record = record
        self.w.saved(record)
        self.sheet.clear()
        self.sheet.addItems(record.payload.get("tables", {}))
        self.status.setText(record.payload["state"] + " / " + str(record.payload.get("findings")))
        self.commit_button.setEnabled(False)

    def map_sheet(self):
        if not self.record:
            return
        while self.mapping_form.rowCount():
            self.mapping_form.removeRow(0)
        self.mapping = {}
        headers = self.record.payload["tables"][self.sheet.currentText()]["headers"]
        for field in FIELDS:
            combo = QComboBox()
            combo.addItems(["(unmapped)", *headers])
            if field in headers:
                combo.setCurrentText(field)
            combo.currentTextChanged.connect(lambda: self.commit_button.setEnabled(False))
            self.mapping[field] = combo
            self.mapping_form.addRow(field, combo)
        self.commit_button.setEnabled(False)

    def validate(self):
        if not self.record:
            return
        try:
            exclusions = json.loads(self.exclusions.text())
        except ValueError as e:
            self.status.setText(str(e))
            return
        mapping = {f: c.currentText() for f, c in self.mapping.items() if c.currentIndex() > 0}
        record, sheet, confirmed = self.record, self.sheet.currentText(), self.confirm.isChecked()
        self.w.task(
            lambda: self.api.validate_import(
                record.key,
                record.revision,
                sheet,
                mapping,
                confirmed,
                exclusions,
                self.w.author,
            ),
            self.validated,
        )

    def validated(self, record):
        self.record = record
        self.w.saved(record)
        d = record.payload
        set_rows(
            self.preview,
            [
                [
                    r["row"],
                    str(r["original"]),
                    str(r["normalized"]),
                    str(r["findings"]),
                    str(r["excluded"]) + " / " + r["exclusion_reason"],
                ]
                for r in d.get("rows", [])
            ],
        )
        self.status.setText(str(len(d.get("rows", []))) + " rows / " + str(d["findings"]))
        self.commit_button.setEnabled(
            not d["findings"] and any(not r["excluded"] for r in d["rows"])
        )

    def commit(self):
        self.w.task(
            lambda: self.api.commit_import(
                self.record.key, self.record.revision, self.w.author, self.cancelled.is_set
            ),
            self.committed,
        )

    def committed(self, record):
        self.record = record
        self.w.saved(record)
        self.accept()

    def reject(self):
        self.cancelled.set()
        if self.record and self.record.payload["state"] != "committed":
            self.w.task(
                lambda: self.api.cancel_import(
                    self.record.key, self.record.revision, self.w.author
                ),
                self.w.saved,
            )
        super().reject()


class MonitoringWorkspace(QWidget):
    def __init__(self, session, author, task, refresh):
        super().__init__()
        self.session, self.author, self.task, self.refresh_shell = session, author, task, refresh
        self.api, self.record, self.last_activity = session.monitoring(), None, None
        self.cancelled = Event()
        self.auto_busy = Event()
        layout = QVBoxLayout(self)
        layout.addWidget(
            wrapped(
                "EXPERIMENTAL offline monitoring — observations and arithmetic "
                "do not prove structural adequacy. No sensors, remote notifications "
                "or monitoring while the app is closed. Unreviewed limits are PROVISIONAL. "
                "11D structural approval remains pending independently."
            )
        )
        self.notifications = wrapped("No evaluation yet")
        layout.addWidget(self.notifications)
        top = QHBoxLayout()
        button("Refresh registers", self.refresh, top)
        button("Create labelled SYNTHETIC monitoring cycle", self.seed, top)
        button("Download CSV/XLSX template", self.template, top)
        button("Import observations", lambda: MonitoringImportWizard(self).exec(), top)
        layout.addLayout(top)
        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)
        register = QWidget()
        reg = QVBoxLayout(register)
        self.search = QLineEdit()
        self.search.setPlaceholderText(
            "Filter point, structure, quality, date text, event status or source"
        )
        self.search.textChanged.connect(self.refresh_register)
        reg.addWidget(self.search)
        filters = QFormLayout()
        self.point_filter, self.structure_filter = QLineEdit(), QLineEdit()
        self.date_from, self.date_to = QLineEdit(), QLineEdit()
        self.quality_filter, self.event_filter = QComboBox(), QComboBox()
        self.quality_filter.addItems(["all", "good", "suspect", "invalid", "missing"])
        self.event_filter.addItems(
            ["all", "open", "acknowledged", "investigating", "disposition_recorded", "closed"]
        )
        for label, field in (
            ("Point ID", self.point_filter),
            ("Linked structure/pile/project ID", self.structure_filter),
            ("Observation/event date from (YYYY-MM-DD)", self.date_from),
            ("Date through (YYYY-MM-DD)", self.date_to),
            ("Quality", self.quality_filter),
            ("Event status", self.event_filter),
        ):
            filters.addRow(label, field)
        reg.addLayout(filters)
        for field in (self.point_filter, self.structure_filter, self.date_from, self.date_to):
            field.textChanged.connect(self.refresh_register)
        for field in (self.quality_filter, self.event_filter):
            field.currentTextChanged.connect(self.refresh_register)
        self.register = table(
            ["Kind", "Point / event / version", "Key", "Revision", "Review / freshness"]
        )
        reg.addWidget(self.register)
        self.register.cellClicked.connect(self.load_row)
        self.detail = QPlainTextEdit()
        self.detail.setReadOnly(True)
        reg.addWidget(self.detail)
        self.tabs.addTab(register, "Points / observations / events")
        editor_page = QWidget()
        ed = QVBoxLayout(editor_page)
        self.kind = QComboBox()
        self.kind.addItems(["point", "baseline", "threshold", "configuration"])
        ed.addWidget(self.kind)
        self.editor = QPlainTextEdit()
        self.editor.setPlaceholderText(
            "Explicit versioned inputs as documented JSON. "
            "Select a record to inspect/revise; no hidden engineering defaults."
        )
        ed.addWidget(self.editor)
        button("New unsaved form", self.new_form, ed)
        button(
            "Save explicit setup / baseline / threshold / processing configuration",
            self.save_editor,
            ed,
        )
        self.review_author = QLineEdit(author)
        ed.addWidget(self.review_author)
        self.review_reason = QLineEdit()
        self.review_reason.setPlaceholderText(
            "Required review reason; typed names are local attribution"
        )
        ed.addWidget(self.review_reason)
        reviews = QHBoxLayout()
        for target in ("submitted", "checked", "approved", "superseded"):
            button(target, lambda _=False, t=target: self.review(t), reviews)
        ed.addLayout(reviews)
        self.tabs.addTab(editor_page, "Versioned setup / review")
        observation_page = QWidget()
        ob = QFormLayout(observation_page)
        self.point = QComboBox()
        ob.addRow("Installed point", self.point)
        self.inputs = {}
        for name in (
            "timestamp",
            "reading",
            "unit",
            "observer",
            "source",
            "series_id",
            "reference_datum",
            "notes",
            "attachment_ids",
        ):
            field = QLineEdit()
            self.inputs[name] = field
            ob.addRow(name, field)
        self.inputs["timestamp"].setText(datetime.now(UTC).isoformat())
        self.inputs["observer"].setText(author)
        self.point.currentIndexChanged.connect(self.point_selected)
        self.quality = QComboBox()
        self.quality.addItems(["good", "suspect", "invalid", "missing"])
        ob.addRow("Quality", self.quality)
        self.correction = QCheckBox(
            "Explicitly correct the selected observation revision (reason required)"
        )
        ob.addRow(self.correction)
        self.reason = QLineEdit()
        ob.addRow("Correction reason", self.reason)
        b = QPushButton("Save raw observation / correction")
        b.clicked.connect(self.save_observation)
        ob.addRow(b)
        b = QPushButton("Attach calibration / site / review evidence")
        b.clicked.connect(self.attach)
        ob.addRow(b)
        self.tabs.addTab(observation_page, "Manual readings / evidence")
        processing_page = QWidget()
        pr = QVBoxLayout(processing_page)
        self.configuration = QComboBox()
        pr.addWidget(self.configuration)
        self.as_of = QLineEdit(datetime.now(UTC).isoformat())
        pr.addWidget(self.as_of)
        button("Process selected configuration / evaluate thresholds", self.evaluate, pr)
        button("Cancel processing", self.cancelled.set, pr)
        self.plot_point = QComboBox()
        pr.addWidget(self.plot_point)
        self.plot_metric = QComboBox()
        self.plot_metric.addItems(["value", "change", "rate", "differential"])
        pr.addWidget(self.plot_metric)
        self.chart = QChartView()
        self.chart.setMinimumHeight(300)
        pr.addWidget(self.chart)
        self.results = table(
            ["Point / pair", "UTC time", "Value", "Unit / sign", "Quality / interval"]
        )
        pr.addWidget(self.results)
        self.plot_point.currentIndexChanged.connect(self.plot)
        self.plot_metric.currentTextChanged.connect(self.plot)
        self.tabs.addTab(processing_page, "Movement / rates / comparisons")
        event_page = QWidget()
        ev = QVBoxLayout(event_page)
        self.event = QComboBox()
        ev.addWidget(self.event)
        self.event_action = QComboBox()
        self.event_action.addItems(["acknowledge", "investigate", "disposition", "close"])
        ev.addWidget(self.event_action)
        self.response = QPlainTextEdit()
        self.response.setPlaceholderText(
            'Response JSON: {"reason":"...", "disposition":"...", '
            '"author":"...", "attachment_ids":[]}'
        )
        ev.addWidget(self.response)
        button("Record explicit event response", self.respond, ev)
        self.change = QPlainTextEdit()
        self.change.setPlaceholderText(
            'Instrument event JSON: {"point_key":"...", "revision":1, '
            '"event_type":"instrument_replacement", "effective_at":"...", '
            '"reason":"...", "changes":{}, "attachment_ids":[]}'
        )
        ev.addWidget(self.change)
        button("Record replacement / recalibration / reference change", self.series_change, ev)
        self.tabs.addTab(event_page, "Response / instrument history")
        self.status = wrapped("Save a record or select a stored activity")
        layout.addWidget(self.status)
        self.tools = ActivityTools(session, task, lambda: self.last_activity, refresh)
        layout.addWidget(self.tools)
        self.timer = QTimer(self)
        self.timer.setInterval(60000)
        self.timer.timeout.connect(self.automatic)
        self.timer.start()
        self.refresh()
        QTimer.singleShot(0, self.automatic)

    def saved(self, record):
        if isinstance(record, tuple):
            record = record[-1]
        self.record = record
        activities = [a for a in self.session.activities() if a.module == "monitoring"]
        self.last_activity = activities[0].activity_id if activities else None
        self.status.setText(
            record.key
            + " / r"
            + str(record.revision)
            + " / "
            + record.review
            + " / "
            + record.freshness
        )
        self.refresh()
        self.refresh_shell()

    def refresh(self):
        self.refresh_register()
        for combo, records, label in (
            (self.point, self.api.records("point"), "point_id"),
            (self.plot_point, self.api.records("point"), "point_id"),
            (self.configuration, self.api.records("configuration"), "version"),
            (self.event, self.api.records("event"), "message"),
        ):
            old = combo.currentData()
            combo.blockSignals(True)
            combo.clear()
            for r in records:
                combo.addItem(
                    r.payload.get(label, r.key) + " / " + (r.payload.get("status", r.freshness)),
                    r.key,
                )
            index = combo.findData(old)
            combo.setCurrentIndex(max(0, index))
            combo.blockSignals(False)
        self.point_selected()
        events = self.api.records("event")
        self.notifications.setText(
            "IN-APP response register: "
            + str(sum(e.payload["status"] != "closed" for e in events))
            + " open/acknowledged/investigated events; "
            + str(sum(e.payload["category"] == "overdue" for e in events))
            + " historical overdue assessments. Acknowledgement is not resolution. "
            "No closed-app monitoring."
        )
        self.plot()

    def refresh_register(self):
        terms = self.search.text().casefold().split()
        points = {r.key: r.payload for r in self.api.records("point")}
        try:
            lower = date.fromisoformat(self.date_from.text()) if self.date_from.text() else None
            upper = date.fromisoformat(self.date_to.text()) if self.date_to.text() else None
            if lower and upper and lower > upper:
                raise ValueError("Date range is reversed")
        except ValueError:
            self.visible = []
            self.register.setRowCount(0)
            self.status.setText("Use an ordered observation/event date range: YYYY-MM-DD")
            return

        def matches(record):
            payload = record.payload
            keys = payload.get("point_keys", []) + [payload.get("point_key")]
            context = [points[k] for k in keys if k in points]
            if payload.get("point_id"):
                context.append(payload)
            if (
                self.point_filter.text().casefold()
                not in " ".join(p.get("point_id", "") for p in context).casefold()
            ):
                return False
            if (
                self.structure_filter.text().casefold()
                not in " ".join(p.get("linked_id", "") for p in context).casefold()
            ):
                return False
            assessment = payload.get("assessment", {})
            quality = payload.get("quality", assessment.get("observation", {}).get("quality"))
            if (
                self.quality_filter.currentText() != "all"
                and quality != self.quality_filter.currentText()
            ):
                return False
            if (
                self.event_filter.currentText() != "all"
                and payload.get("status") != self.event_filter.currentText()
            ):
                return False
            if lower or upper:
                instant = payload.get(
                    "timestamp",
                    assessment.get(
                        "timestamp",
                        assessment.get(
                            "due",
                            assessment.get("observation", {}).get(
                                "timestamp", payload.get("result", {}).get("as_of")
                            ),
                        ),
                    ),
                )
                if not instant:
                    return False
                day = timestamp(instant).date()
                if (lower and day < lower) or (upper and day > upper):
                    return False
            text = (
                record.key
                + json.dumps(payload, ensure_ascii=False)
                + json.dumps(context, ensure_ascii=False)
            ).casefold()
            return all(term in text for term in terms)

        self.visible = [r for r in self.api.records() if matches(r)]
        set_rows(
            self.register,
            [
                [
                    r.kind,
                    r.payload.get(
                        "point_id",
                        r.payload.get(
                            "message", r.payload.get("version", r.payload.get("timestamp", ""))
                        ),
                    ),
                    r.key,
                    r.revision,
                    r.review + " / " + r.freshness,
                ]
                for r in self.visible
            ],
        )

    def load_row(self, row, _column):
        self.record = self.visible[row]
        r = self.record
        self.detail.setPlainText(json.dumps(r.payload, indent=2))
        kind = r.kind.split(":")[1]
        if self.kind.findText(kind) >= 0:
            self.kind.setCurrentText(kind)
            self.editor.setPlainText(json.dumps(r.payload, indent=2))
        if kind == "observation":
            self.point.setCurrentIndex(self.point.findData(r.payload["point_key"]))
            for k, field in self.inputs.items():
                v = r.payload.get(k, "")
                field.setText(
                    ";".join(v) if isinstance(v, list) else str(v) if v is not None else ""
                )
            self.quality.setCurrentText(r.payload["quality"])
        matching = [a for a in self.session.activities() if r.record_id in a.entity_ids]
        self.last_activity = matching[0].activity_id if matching else None

    def new_form(self):
        self.record = None
        value = (
            {k: "" for k in demo.point(self.session.project_id, "")}
            if self.kind.currentText() == "point"
            else {}
        )
        if self.kind.currentText() == "point":
            value.update(attachment_ids=[], schedule=None, benchmark_attachment_ids=[])
        self.editor.setPlainText(json.dumps(value, indent=2))

    def save_editor(self):
        try:
            value = json.loads(self.editor.toPlainText())
        except ValueError as e:
            self.status.setText(str(e))
            return
        kind = self.kind.currentText()
        current = self.record if self.record and self.record.kind == "monitor:" + kind else None
        self.task(
            lambda: self.api.save(
                kind,
                value,
                self.author,
                current.key if current else None,
                current.revision if current else 0,
            ),
            self.saved,
        )

    def point_selected(self):
        if self.point.currentData():
            p = self.api.get(self.point.currentData(), "point").payload
            for k, source in (
                ("unit", "unit"),
                ("series_id", "series_id"),
                ("reference_datum", "datum"),
            ):
                self.inputs[k].setText(p[source])

    def save_observation(self):
        d = {k: v.text() for k, v in self.inputs.items()}
        d.update(
            point_key=self.point.currentData(),
            quality=self.quality.currentText(),
            revision_reason=self.reason.text(),
        )
        d["attachment_ids"] = [v for v in d["attachment_ids"].split(";") if v]
        r = (
            self.record
            if self.correction.isChecked()
            and self.record
            and self.record.kind == "monitor:observation"
            else None
        )
        self.task(
            lambda: self.api.save(
                "observation", d, self.author, r.key if r else None, r.revision if r else 0
            ),
            self.saved,
        )

    def review(self, target):
        if self.record and self.record.kind == "monitor:threshold":
            record, author, reason = (
                self.record,
                self.review_author.text(),
                self.review_reason.text(),
            )
            self.task(
                lambda: self.api.review(
                    record.key,
                    record.revision,
                    target,
                    author,
                    reason,
                ),
                self.saved,
            )

    def evaluate(self):
        if self.configuration.currentData():
            key, as_of = self.configuration.currentData(), self.as_of.text()
            self.cancelled.clear()
            self.task(
                lambda: self.api.evaluate_configuration(
                    key,
                    as_of,
                    self.author,
                    self.cancelled.is_set,
                ),
                self.saved,
            )

    def automatic(self):
        if self.auto_busy.is_set() or getattr(self.session, "closed", False):
            return
        now = datetime.now(UTC).isoformat()
        key = self.api.automatic_due(now)
        if key:
            self.auto_busy.set()
            busy = self.auto_busy

            def done(record):
                busy.clear()
                self.saved(record)

            def run():
                try:
                    return self.api.evaluate_configuration(key, now, self.author)
                finally:
                    busy.clear()

            self.task(run, done)

    def plot(self):
        if not hasattr(self, "plot_metric"):
            return
        runs = self.api.records("run")
        chart = QChart()
        if not runs:
            chart.setTitle("No stored monitoring result; process explicitly")
            self.chart.setChart(chart)
            return
        run = max(runs, key=lambda r: r.created_at)
        result = run.payload["result"]
        metric, key = self.plot_metric.currentText(), self.plot_point.currentData()
        chart.setTitle(
            "EXPERIMENTAL / "
            + run.freshness
            + " / "
            + result.get("point_threshold_status", {}).get(key, result["threshold_status"])
            + " / UTC epoch seconds; no interpolation"
        )
        rows = (
            [r for r in result["differences"] if r["a"] == key]
            if metric == "differential"
            else [r for r in result["rows"] if r["point_key"] == key]
        )
        values = []
        series_by_quality = {}
        epochs = [timestamp(r["timestamp"]).timestamp() for r in rows]
        for r in rows:
            value = r.get("value" if metric == "differential" else metric)
            if value is not None:
                quality = r.get("quality", "good; exact epoch A-B")
                if quality not in series_by_quality:
                    series = QScatterSeries()
                    series.setName(
                        quality + " / " + r["unit"] + ("/day" if metric == "rate" else "")
                    )
                    if quality in {"invalid", "suspect"}:
                        series.setMarkerShape(QScatterSeries.MarkerShape.MarkerShapeRectangle)
                    series_by_quality[quality] = series
                series_by_quality[quality].append(timestamp(r["timestamp"]).timestamp(), value)
            values.append(
                [
                    r.get("point_id", str(r.get("a")) + " minus " + str(r.get("b"))),
                    r["timestamp"],
                    value,
                    r.get("unit", "") + " / " + r.get("sign", ""),
                    str(r.get("quality", "aligned measurements"))
                    + " / "
                    + str([r.get("interval_start"), r.get("interval_end"), r.get("interval_days")]),
                ]
            )
        for series in series_by_quality.values():
            chart.addSeries(series)

        def overlay(value, label):
            if epochs:
                line = QLineSeries()
                line.setName(label)
                line.append(min(epochs), value)
                line.append(max(epochs), value)
                chart.addSeries(line)

        if metric == "value" and rows and rows[0].get("baseline"):
            overlay(
                rows[0]["baseline"]["value"],
                "Selected baseline / " + rows[0]["baseline"]["version"],
            )
        for threshold in run.payload.get("input", {}).get("thresholds", []):
            if key in threshold["point_keys"] and threshold["metric"] == {"value": "reading"}.get(
                metric, metric
            ):
                overlay(
                    float(threshold["value"]),
                    threshold["level"] + " / " + threshold["version"] + " / " + threshold["review"],
                )
                if threshold["direction"] == "absolute_greater":
                    overlay(-float(threshold["value"]), "Negative absolute boundary")
        chart.createDefaultAxes()
        self.chart.setChart(chart)
        set_rows(self.results, values)

    def respond(self):
        try:
            d = json.loads(self.response.toPlainText())
            r = self.api.get(self.event.currentData(), "event")
        except (ValueError, ProjectError) as e:
            self.status.setText(str(e))
            return
        action = self.event_action.currentText()
        self.task(
            lambda: self.api.respond(
                r.key,
                r.revision,
                action,
                d.get("reason", ""),
                d.get("disposition", ""),
                d.get("author", ""),
                d.get("attachment_ids", []),
            ),
            self.saved,
        )

    def series_change(self):
        try:
            d = json.loads(self.change.toPlainText())
        except ValueError as e:
            self.status.setText(str(e))
            return
        self.task(lambda: self.api.change_series(author=self.author, **d), self.saved)

    def attach(self):
        path, _ = QFileDialog.getOpenFileName(self, "Managed monitoring evidence")
        if path:
            self.task(
                lambda: self.session.add_attachment(Path(path), self.author),
                lambda a: self.status.setText(
                    "Evidence UUID " + a["attachment_id"] + " / SHA256 " + a["sha256"]
                ),
            )

    def template(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "Monitoring template", "monitoring.csv", "CSV (*.csv);;XLSX (*.xlsx)"
        )
        if path:
            self.task(
                lambda: self.api.files.template(Path(path)),
                lambda p: self.status.setText("Template saved: " + str(p)),
            )

    def seed(self):
        def done(d):
            self.as_of.setText(d["as_of"])
            self.saved(d["configuration"])
            self.configuration.setCurrentIndex(self.configuration.findData(d["configuration"].key))

        self.task(lambda: demo.seed(self.api, self.author), done)
