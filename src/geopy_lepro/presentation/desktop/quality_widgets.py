"""Native QA workspace. No engineering formulas or persistence implementation."""

import json
from pathlib import Path
from threading import Event

from PySide6.QtCharts import QChart, QChartView, QScatterSeries
from PySide6.QtCore import Qt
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
    QScrollArea,
    QTableWidget,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from geopy_lepro.application.projects.contracts import ProjectError
from geopy_lepro.application.quality import demo
from geopy_lepro.domain.quality import SURVEY_FIELDS

from .components.fields import wrapped
from .investigation_widgets import ActivityTools, set_rows


def button(text, slot, layout):
    widget = QPushButton(text)
    widget.clicked.connect(slot)
    layout.addWidget(widget)
    return widget


def table(headers):
    widget = QTableWidget(0, len(headers))
    widget.setHorizontalHeaderLabels(headers)
    widget.setAlternatingRowColors(True)
    return widget


class SurveyImportWizard(QDialog):
    def __init__(self, workspace):
        super().__init__(workspace)
        self.w = workspace
        self.api = workspace.api
        self.attempt = None
        self.cancelled = Event()
        self.mapping = {}
        self.matches = {}
        self.setWindowTitle("GeoPy.lePRO — survey import: original evidence retained")
        self.resize(1150, 780)
        layout = QVBoxLayout(self)
        self.steps = QTabWidget()
        layout.addWidget(self.steps)
        choose = QWidget()
        box = QVBoxLayout(choose)
        button("Choose CSV / XLSX", self.choose, box)
        button("Download blank CSV/XLSX template", self.w.template, box)
        self.filename = wrapped(
            "Choose file → select sheet → map columns and pile IDs → confirm "
            "references → preview/validate → resolve → confirm"
        )
        box.addWidget(self.filename)
        self.sheet = QComboBox()
        box.addWidget(self.sheet)
        button("Select sheet / map columns", self.map_columns, box)
        self.steps.addTab(choose, "1 File / sheet")
        mapping = QWidget()
        self.map_layout = QFormLayout(mapping)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(mapping)
        self.steps.addTab(scroll, "2 Mapping / references")
        self.decimal = QComboBox()
        self.decimal.addItems(["unresolved", "dot", "comma"])
        self.units = QCheckBox("I explicitly confirm each row's coordinate units")
        self.refs = QCheckBox("I explicitly confirm CRS, both datums and level references")
        self.cartesian = QCheckBox(
            "Coordinates are projected Cartesian; no lat/long transformation"
        )
        self.synthetic = QCheckBox(
            "I explicitly consent to importing labelled synthetic example data"
        )
        self.map_layout.addRow("Decimal convention", self.decimal)
        for widget in (self.units, self.refs, self.cartesian, self.synthetic):
            self.map_layout.addRow(widget)
        self.validate_button = QPushButton("Preview and validate original + normalized values")
        self.validate_button.clicked.connect(self.validate)
        self.map_layout.addRow(self.validate_button)
        preview = QWidget()
        pv = QVBoxLayout(preview)
        self.preview = table(
            [
                "Source row",
                "Original cells",
                "Normalized metres",
                "Findings",
                "Disposition",
                "Reason",
            ]
        )
        pv.addWidget(self.preview)
        button("Revalidate after explicit exclusions", self.validate, pv)
        self.commit_button = button("Confirm transactional import", self.commit, pv)
        self.commit_button.setEnabled(False)
        self.steps.addTab(preview, "3 Preview / resolve / confirm")
        self.status = wrapped("No import attempt yet")
        layout.addWidget(self.status)
        button("Cancel import", self.reject, layout)

    def choose(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Survey source", filter="CSV/XLSX (*.csv *.xlsx)"
        )
        if path:
            self.load_file(Path(path))

    def load_file(self, path):
        self.w.task(
            lambda: self.api.start_import(path, self.w.author, self.cancelled.is_set), self.loaded
        )

    def loaded(self, record):
        self.attempt = record
        self.w.set_activity(record)
        if self.cancelled.is_set():
            self.api.cancel_import(record.key, self.w.author)
            return
        self.filename.setText(
            record.payload["filename"] + " / SHA256 " + str(record.payload.get("source_sha256"))
        )
        self.sheet.clear()
        self.sheet.addItems(list(record.payload.get("tables", {})))
        self.status.setText(json.dumps(record.payload.get("findings", [])))

    def map_columns(self):
        if not self.attempt:
            return
        sheet = self.attempt.payload["tables"].get(self.sheet.currentText())
        if not sheet:
            return
        for field, combo in self.mapping.items():
            combo.clear()
            combo.addItems(["<unmapped>"] + sheet["headers"])
            combo.setCurrentText(field if field in sheet["headers"] else "<unmapped>")
        if not self.mapping:
            for field in SURVEY_FIELDS:
                combo = QComboBox()
                combo.addItems(["<unmapped>"] + sheet["headers"])
                combo.setCurrentText(field if field in sheet["headers"] else "<unmapped>")
                self.mapping[field] = combo
                self.map_layout.addRow(field, combo)
        # Matching is supplied explicitly through a labelled JSON map of source ID to pile UUID.
        if not hasattr(self, "match_editor"):
            self.match_editor = QPlainTextEdit()
            self.match_editor.setMaximumHeight(90)
            self.match_editor.setPlaceholderText('{"source pile ID":"persistent pile UUID"}')
            self.map_layout.addRow("Explicit source pile-ID → UUID map (JSON)", self.match_editor)
            self.map_layout.addRow(
                wrapped(
                    "Known pile UUIDs: "
                    + json.dumps({v["label"]: k for k, v in self.api.piles().items()})
                )
            )
        self.steps.setCurrentIndex(1)

    def configuration(self):
        decisions = {}
        for i in range(self.preview.rowCount()):
            choice = self.preview.cellWidget(i, 4)
            if choice and choice.currentText() == "exclude":
                decisions[self.preview.item(i, 0).text()] = dict(
                    action="exclude", reason=self.preview.cellWidget(i, 5).text()
                )
        return dict(
            mapping={k: c.currentText() for k, c in self.mapping.items()},
            matches=json.loads(self.match_editor.toPlainText() or "{}"),
            decimal=self.decimal.currentText(),
            units_confirmed=self.units.isChecked(),
            references_confirmed=self.refs.isChecked(),
            coordinate_type="projected_cartesian" if self.cartesian.isChecked() else "unresolved",
            synthetic_confirmed=self.synthetic.isChecked(),
            decisions=decisions,
        )

    def validate(self):
        if not self.attempt:
            return
        try:
            config = self.configuration()
            self.last_config = config
            key = self.attempt.key
            sheet = self.sheet.currentText()
            self.w.task(
                lambda: self.api.validate_import(key, sheet, config, self.w.author), self.validated
            )
        except (ValueError, ProjectError) as error:
            self.status.setText(str(error))

    def validated(self, record):
        self.attempt = record
        self.w.set_activity(record)
        rows = record.payload.get("source_rows", [])
        set_rows(
            self.preview,
            [
                [
                    r["row"],
                    json.dumps(r["original"]),
                    json.dumps(r.get("normalized")),
                    json.dumps(r.get("findings", [])),
                    "",
                    "",
                ]
                for r in rows
            ],
        )
        for i, row in enumerate(rows):
            choice = QComboBox()
            choice.addItems(["include", "exclude"])
            choice.setCurrentText("exclude" if row.get("excluded") else "include")
            reason = QLineEdit(row.get("decision", {}).get("reason", ""))
            choice.currentTextChanged.connect(lambda *_: self.commit_button.setEnabled(False))
            reason.textChanged.connect(lambda *_: self.commit_button.setEnabled(False))
            self.preview.setCellWidget(i, 4, choice)
            self.preview.setCellWidget(i, 5, reason)
        self.commit_button.setEnabled(record.payload["ready"])
        self.status.setText(
            "Ready for explicit confirmation"
            if record.payload["ready"]
            else json.dumps(record.payload["findings"])
        )
        self.steps.setCurrentIndex(2)

    def commit(self):
        if not self.attempt:
            return
        if self.configuration() != self.last_config:
            self.status.setText("Mapping/reference decisions changed; validate again")
            return
        key = self.attempt.key

        def done(records):
            self.attempt = records[-1]
            self.w.set_activity(records[-1])
            self.w.refresh()
            self.accept()

        self.w.task(lambda: self.api.commit_import(key, self.w.author, self.cancelled.is_set), done)

    def reject(self):
        self.cancelled.set()
        if self.attempt:
            self.api.cancel_import(self.attempt.key, self.w.author)
        super().reject()


class QualityWorkspace(QWidget):
    def __init__(self, session, author, task, changed, parent=None):
        super().__init__(parent)
        self.session, self.author, self.task, self.changed = session, author, task, changed
        self.api = session.quality()
        self.last_activity = None
        self.record = None
        self.manual_attempt = None
        self.cancelled = Event()
        layout = QVBoxLayout(self)
        layout.addWidget(
            wrapped(
                "As-built QA/QC: measurement ≠ tolerance ≠ evidence readiness ≠ "
                "engineering disposition. "
                "Numerical execution SYNTHETIC ONLY. No automatic foundation "
                "certification. Local names are unverified attribution."
            )
        )
        row = QHBoxLayout()
        self.pile = QComboBox()
        self.pile.setMinimumWidth(200)
        row.addWidget(self.pile)
        button("Refresh evidence register", self.refresh, row)
        self.demo_button = button("Prepare unsaved SYNTHETIC QA examples", self.prepare, row)
        layout.addLayout(row)
        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)
        register = QWidget()
        reg = QVBoxLayout(register)
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search pile UUID, ID or readiness")
        self.search.textChanged.connect(self.refresh_register)
        reg.addWidget(self.search)
        self.register = table(
            ["Pile ID", "Persistent UUID", "Readiness", "Missing evidence", "Open issues"]
        )
        reg.addWidget(self.register)
        self.evidence_table = table(
            ["Category", "Evidence state", "Record UUID / revision", "Review / freshness"]
        )
        reg.addWidget(self.evidence_table)
        self.queue = table(["Review required", "Record UUID / revision", "Review / freshness"])
        reg.addWidget(self.queue)
        self.missing = wrapped("Requirements not configured")
        reg.addWidget(self.missing)
        self.summary = QPlainTextEdit()
        self.summary.setReadOnly(True)
        reg.addWidget(self.summary)
        self.tabs.addTab(register, "Readiness / evidence timeline")
        survey = QWidget()
        sv = QVBoxLayout(survey)
        r = QHBoxLayout()
        sv.addLayout(r)
        button("CSV/XLSX templates", self.template, r)
        button("Import survey wizard", self.open_import, r)
        self.manual_confirm = QCheckBox(
            "I explicitly match these rows to the selected pile UUID and "
            "confirm projected Cartesian units/datums"
        )
        sv.addWidget(self.manual_confirm)
        self.survey_table = table(SURVEY_FIELDS)
        sv.addWidget(self.survey_table)
        button(
            "Add blank manual row",
            lambda: self.survey_table.insertRow(self.survey_table.rowCount()),
            sv,
        )
        button("Validate manual originals / preview", self.validate_manual, sv)
        self.manual_preview = QPlainTextEdit()
        self.manual_preview.setReadOnly(True)
        self.manual_preview.setMaximumHeight(170)
        sv.addWidget(self.manual_preview)
        self.manual_commit = button("Confirm validated manual batch", self.commit_manual, sv)
        self.manual_commit.setEnabled(False)
        self.survey_table.itemChanged.connect(lambda *_: self.manual_commit.setEnabled(False))
        self.tabs.addTab(survey, "Survey originals / import")
        compare = QWidget()
        cp = QVBoxLayout(compare)
        form = QFormLayout()
        cp.addLayout(form)
        self.design_point = QComboBox()
        self.measured_point = QComboBox()
        self.profile = QComboBox()
        self.shaft_top = QComboBox()
        self.shaft_bottom = QComboBox()
        self.shaft_source = QLineEdit()
        self.shaft_confirm = QCheckBox(
            "Two suitable shaft-centre measurements; supplied method/source"
        )
        for label, widget in [
            ("Selected design/revised position", self.design_point),
            ("Explicit matched measured position", self.measured_point),
            ("Current tolerance profile", self.profile),
            ("Optional upper shaft point", self.shaft_top),
            ("Optional lower shaft point", self.shaft_bottom),
            ("Shaft measurement source", self.shaft_source),
        ]:
            form.addRow(label, widget)
        form.addRow(self.shaft_confirm)
        self.compare_button = button(
            "Calculate saved survey deviation / configured tolerance", self.compare, cp
        )
        button("Cancel operation", self.cancelled.set, cp)
        self.plan_refs = wrapped("Reference systems: no stored comparison selected")
        cp.addWidget(self.plan_refs)
        self.chart = QChartView()
        self.chart.setMinimumHeight(320)
        cp.addWidget(self.chart)
        self.results = QPlainTextEdit()
        self.results.setReadOnly(True)
        cp.addWidget(self.results)
        cp.addWidget(
            wrapped(
                "Plan symbols: square design, circle measured; axes "
                "Easting/Northing in metres. "
                "Structural, group/cap and Pe screening unavailable. Head-only "
                "survey gives no inclination."
            )
        )
        self.tabs.addTab(compare, "Deviation / plan / review queue")
        edit = QWidget()
        ed = QVBoxLayout(edit)
        er = QHBoxLayout()
        ed.addLayout(er)
        self.kind = QComboBox()
        self.kind.addItems(["basis", "profile", "requirements", "evidence", "issue", "survey"])
        er.addWidget(self.kind)
        self.saved_records = QComboBox()
        er.addWidget(self.saved_records)
        button("Load revision", self.load_record, er)
        button("New blank record", self.new_record, er)
        self.editor = QPlainTextEdit()
        self.editor.setPlaceholderText(
            "Explicit attributed record JSON; no hidden engineering defaults"
        )
        ed.addWidget(self.editor)
        self.reason = QLineEdit()
        self.reason.setPlaceholderText("Required reason for corrections/revisions")
        ed.addWidget(self.reason)
        button("Save record revision", self.save_record, ed)
        review = QHBoxLayout()
        ed.addLayout(review)
        self.target = QComboBox()
        self.target.addItems(["submitted", "checked", "approved", "superseded"])
        review.addWidget(self.target)
        self.reviewer = QLineEdit()
        self.reviewer.setPlaceholderText("Named local reviewer — not authenticated signature")
        review.addWidget(self.reviewer)
        button("Record local review", self.review, review)
        ed.addWidget(
            wrapped(
                "External test reports: category integrity_test/static_test/structural_review; "
                "evidence_state "
                "missing/pending/incomplete/inconclusive/reviewed/accepted. "
                "Attach originals and record attribution. "
                "Accepted external evidence still requires explicit local "
                "approval; no engine verification is implied."
            )
        )
        button("Attach original evidence file", self.attach, ed)
        self.attachments = wrapped("No attachment selected")
        ed.addWidget(self.attachments)
        self.tabs.addTab(edit, "Profiles / evidence / local review")
        issue = QWidget()
        il = QVBoxLayout(issue)
        self.issue = QComboBox()
        il.addWidget(self.issue)
        self.issue_action = QComboBox()
        self.issue_action.addItems(["assign", "propose", "review", "close", "reopen"])
        il.addWidget(self.issue_action)
        self.decision = QComboBox()
        self.decision.addItems(
            [
                "further_investigation",
                "additional_testing",
                "redesign",
                "repair",
                "replacement",
                "accept_with_justification",
            ]
        )
        il.addWidget(self.decision)
        self.issue_owner = QLineEdit()
        self.issue_owner.setPlaceholderText("Responsible person for assignment")
        il.addWidget(self.issue_owner)
        self.responsible = QLineEdit()
        self.responsible.setPlaceholderText("Decision author / configured closure authority")
        il.addWidget(self.responsible)
        self.issue_reason = QLineEdit()
        self.issue_reason.setPlaceholderText("Decision/review/closure/reopening justification")
        il.addWidget(self.issue_reason)
        self.closure_ids = QLineEdit()
        self.closure_ids.setPlaceholderText("Supporting attachment UUIDs, comma-separated")
        il.addWidget(self.closure_ids)
        self.replacement = QComboBox()
        il.addWidget(self.replacement)
        self.requirements = QComboBox()
        il.addWidget(self.requirements)
        button("Record issue decision / authorized local closure", self.issue_decision, il)
        self.history = QPlainTextEdit()
        self.history.setReadOnly(True)
        il.addWidget(self.history)
        button("Refresh selected issue history", self.inspect_issue, il)
        button("Generate immutable DRAFT completion dossier", self.dossier, il)
        il.addWidget(
            wrapped(
                "ZIP evidence bundle unavailable (optional); use the existing "
                "checked project backup for project exchange. "
                "Dossiers are readiness summaries, not foundation certificates."
            )
        )
        self.tabs.addTab(issue, "Nonconformance / close-out")
        self.activities = QComboBox()
        self.activities.currentIndexChanged.connect(self.inspect_activity)
        layout.addWidget(self.activities)
        self.tools = ActivityTools(session, task, lambda: self.last_activity, changed)
        layout.addWidget(self.tools)
        self.status = wrapped(
            "Select a pile; configure requirements explicitly. Unsupported checks stay visible."
        )
        layout.addWidget(self.status)
        self.pile.currentIndexChanged.connect(self.refresh_register)
        self.refresh()

    def refresh(self):
        selected = self.pile.currentData()
        self.pile.blockSignals(True)
        self.pile.clear()
        for key, pile in self.api.piles().items():
            self.pile.addItem(pile["label"] + " / " + key, key)
        self.pile.setCurrentIndex(max(0, self.pile.findData(selected)))
        self.pile.blockSignals(False)
        records = self.api.records()
        combos = [
            (
                self.design_point,
                [r for r in records if r.kind == "qa:survey" and r.payload["role"] != "surveyed"],
            ),
            (
                self.measured_point,
                [r for r in records if r.kind == "qa:survey" and r.payload["role"] == "surveyed"],
            ),
            (self.profile, self.api.records("profile")),
            (self.requirements, self.api.records("requirements")),
            (self.issue, self.api.records("issue")),
            (self.saved_records, records),
            (
                self.shaft_top,
                [
                    r
                    for r in records
                    if r.kind == "qa:survey" and r.payload.get("point_kind") == "shaft"
                ],
            ),
            (
                self.shaft_bottom,
                [
                    r
                    for r in records
                    if r.kind == "qa:survey" and r.payload.get("point_kind") == "shaft"
                ],
            ),
        ]
        for combo, rows in combos:
            key = combo.currentData()
            combo.clear()
            if combo in (self.shaft_top, self.shaft_bottom):
                combo.addItem("Not selected", None)
            for r in rows:
                combo.addItem(
                    f"{r.payload.get('point_id', r.kind)} · {r.record_id[:8]} "
                    f"r{r.revision} / {r.review} / {r.freshness}",
                    r.key,
                )
            combo.setCurrentIndex(max(0, combo.findData(key)))
        self.replacement.clear()
        self.replacement.addItem("No replacement", None)
        for key, pile in self.api.piles().items():
            self.replacement.addItem(pile["label"] + " / " + key, key)
        self.activities.blockSignals(True)
        key = self.activities.currentData()
        self.activities.clear()
        for a in self.session.activities():
            if a.module == "quality":
                self.activities.addItem(
                    f"{a.completed_at.isoformat()} · {a.activity_type} / "
                    f"{a.review_status.value} / {a.freshness_status.value}",
                    str(a.activity_id),
                )
        self.activities.setCurrentIndex(max(0, self.activities.findData(key)))
        self.activities.blockSignals(False)
        self.refresh_register()

    def refresh_register(self, *_):
        if not hasattr(self, "requirements"):
            return
        rows = []
        self.readiness = []
        text = self.search.text().casefold()
        for key, pile in self.api.piles().items():
            summary = self.api.evidence_register(key, self.requirements.currentData())
            values = [
                pile["label"],
                key,
                summary["readiness"],
                len(summary["missing_evidence"]),
                len(summary["open_issues"]),
            ]
            if not text or text in str(values).casefold():
                rows.append(values)
                self.readiness.append(summary)
            if key == self.pile.currentData():
                self.summary.setPlainText(json.dumps(summary, indent=2))
                set_rows(
                    self.evidence_table,
                    [
                        [
                            e["category"],
                            e["state"],
                            e["uuid"] + " / " + str(e["revision"]),
                            e["review"] + " / " + e["freshness"],
                        ]
                        for e in summary["evidence"]
                    ],
                )
                set_rows(
                    self.queue,
                    [
                        [
                            e["category"] + " / " + e["state"],
                            e["uuid"] + " / " + str(e["revision"]),
                            e["review"] + " / " + e["freshness"],
                        ]
                        for e in summary["evidence"]
                        if e["state"] not in {"accepted", "reviewed"}
                    ],
                )
                self.missing.setText(
                    "Missing evidence: "
                    + "; ".join(summary["missing_evidence"])
                    + " | Open issues: "
                    + str(len(summary["open_issues"]))
                )
        set_rows(self.register, rows)

    def set_activity(self, record):
        activity = next(
            (a for a in self.session.activities() if record.record_id in a.entity_ids), None
        )
        if activity:
            self.last_activity = activity.activity_id
        self.changed()
        self.refresh()

    def inspect_activity(self, *_):
        value = self.activities.currentData()
        if value:
            self.last_activity = value

    def prepare(self):
        try:
            data = demo.prepare(self.api, self.author)
            self.synthetic = data
            set_rows(self.survey_table, [[r[k] for k in SURVEY_FIELDS] for r in data["rows"]])
            self.editor.setPlainText(json.dumps(data["profile"], indent=2))
            self.kind.setCurrentText("profile")
            self.record = None
            self.refresh()
            self.status.setText(
                "SYN forms remain unsaved; save/review profile and requirements explicitly"
            )
        except (ValueError, ProjectError) as error:
            self.status.setText(str(error))

    def template(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "Save blank survey template", "Survey_QA_v1.xlsx", "XLSX (*.xlsx);;CSV (*.csv)"
        )
        if path:
            self.task(
                lambda: self.api.files.template(Path(path)),
                lambda p: self.status.setText("Template saved: " + str(p)),
            )

    def open_import(self):
        SurveyImportWizard(self).exec()

    def validate_manual(self):
        if not self.manual_confirm.isChecked():
            self.status.setText(
                "Explicit manual pile matching and Cartesian references confirmation required"
            )
            return
        rows = []
        for i in range(self.survey_table.rowCount()):
            row = {
                k: (self.survey_table.item(i, j).text() if self.survey_table.item(i, j) else "")
                for j, k in enumerate(SURVEY_FIELDS)
            }
            row.update(pile_uuid=self.pile.currentData(), coordinate_type="projected_cartesian")
            rows.append(row)
        if any(
            r["pile_id"] != self.api.piles().get(self.pile.currentData(), {}).get("label")
            for r in rows
        ):
            self.status.setText(
                "Manual source pile IDs must match the selected pile; use wizard "
                "mapping for aliases"
            )
            return
        self.pending_manual = rows
        self.task(lambda: self.api.manual(rows, self.author), self.manual_validated)

    def manual_validated(self, record):
        self.manual_attempt = record
        self.manual_preview.setPlainText(json.dumps(record.payload, indent=2))
        self.manual_commit.setEnabled(record.payload["ready"])
        self.set_activity(record)

    def commit_manual(self):
        if not self.manual_attempt:
            return
        key = self.manual_attempt.key
        self.task(
            lambda: self.api.commit_import(key, self.author),
            lambda records: self.set_activity(records[-1]),
        )
        self.manual_commit.setEnabled(False)

    def compare(self):
        keys = [c.currentData() for c in (self.design_point, self.measured_point, self.profile)]
        pair = [self.shaft_top.currentData(), self.shaft_bottom.currentData()]
        source = self.shaft_source.text()
        confirmed = self.shaft_confirm.isChecked()
        self.cancelled.clear()
        self.task(
            lambda: self.api.compare(
                *keys,
                self.author,
                shaft_keys=pair if any(pair) else (),
                inclination_source=source,
                inclination_confirmed=confirmed,
                cancelled=self.cancelled.is_set,
            ),
            self.compared,
        )

    def compared(self, record):
        self.results.setPlainText(json.dumps(record.payload, indent=2))
        self.result_record = record
        self.draw_plan(record.payload.get("result", {}).get("plan"))
        self.set_activity(record)
        self.status.setText(
            "Measurement/tolerance recorded. Evidence completeness and "
            "engineering disposition remain separate."
        )

    def draw_plan(self, plan):
        chart = QChart()
        chart.setTitle(
            "Stored compatible positions — Easting/Northing (m); square design / circle measured"
        )
        if plan:
            self.current_plan = plan
            self.plan_refs.setText("Stored references: " + json.dumps(plan["references"]))
            for role in ("design", "measured"):
                series = QScatterSeries()
                series.setName(role)
                series.append(*plan[role])
                series.setMarkerShape(
                    QScatterSeries.MarkerShape.MarkerShapeRectangle
                    if role == "design"
                    else QScatterSeries.MarkerShape.MarkerShapeCircle
                )
                series.setMarkerSize(12 if role == "design" else 7)
                chart.addSeries(series)
            chart.createDefaultAxes()
            for axis in chart.axes(Qt.Orientation.Horizontal):
                axis.setTitleText("Easting (m)")
            for axis in chart.axes(Qt.Orientation.Vertical):
                axis.setTitleText("Northing (m)")
            # Display padding keeps endpoint symbols inside the plot; measurements are unchanged.
            for axis in chart.axes():
                lower, upper = axis.min(), axis.max()
                padding = max((upper - lower) * 0.1, 0.001)
                axis.setRange(lower - padding, upper + padding)

        old = self.chart.chart()
        self.chart.setChart(chart)
        if old:
            old.deleteLater()

    def new_record(self):
        self.record = None
        self.editor.setPlainText("{}")
        self.reason.clear()

    def load_record(self):
        record = self.session.read_record(self.saved_records.currentData() or "")
        if record:
            self.record = record
            self.kind.setCurrentText(record.kind.split(":")[1])
            self.editor.setPlainText(json.dumps(record.payload, indent=2))

    def save_record(self):
        try:
            kind = self.kind.currentText()
            data = json.loads(self.editor.toPlainText())
            data["revision_reason"] = self.reason.text()
            if kind in {"survey", "evidence"}:
                data.setdefault("pile_uuid", self.pile.currentData())
            old = self.record
            record = self.api.save(
                kind, data, self.author, old.key if old else None, old.revision if old else 0
            )
            self.record = record
            self.editor.setPlainText(json.dumps(record.payload, indent=2))
            self.set_activity(record)
            self.status.setText("Saved explicit " + kind + " draft revision")
        except (ValueError, ProjectError) as error:
            self.status.setText(str(error))

    def review(self):
        if not self.record:
            return
        try:
            self.record = self.api.review(
                self.record.key,
                self.record.revision,
                self.target.currentText(),
                self.reviewer.text(),
                self.reason.text(),
            )
            self.editor.setPlainText(json.dumps(self.record.payload, indent=2))
            self.set_activity(self.record)
            self.status.setText(
                "Recorded local "
                + self.record.review
                + " acknowledgement; not authenticated signature"
            )
        except (ValueError, ProjectError) as error:
            self.status.setText(str(error))

    def attach(self):
        path, _ = QFileDialog.getOpenFileName(self, "Attach original external evidence")
        if path:

            def done(attachment):
                self.attachments.setText(
                    attachment["name"]
                    + " / UUID "
                    + attachment["attachment_id"]
                    + " / SHA256 "
                    + attachment["sha256"]
                )
                self.closure_ids.setText(attachment["attachment_id"])

            self.task(lambda: self.session.add_attachment(Path(path), self.author), done)

    def inspect_issue(self):
        issue = self.session.read_record(self.issue.currentData() or "")
        if issue:
            self.history.setPlainText(json.dumps(issue.payload, indent=2))

    def issue_decision(self):
        issue = self.session.read_record(self.issue.currentData() or "")
        if not issue:
            return
        try:
            record = self.api.issue_decision(
                issue.key,
                issue.revision,
                self.issue_action.currentText(),
                self.responsible.text(),
                self.issue_reason.text(),
                self.requirements.currentData(),
                decision=self.decision.currentText(),
                evidence_ids=[i.strip() for i in self.closure_ids.text().split(",") if i.strip()],
                replacement_pile_uuid=self.replacement.currentData(),
                responsible_person=self.issue_owner.text(),
            )
            self.history.setPlainText(json.dumps(record.payload, indent=2))
            self.set_activity(record)
        except (ValueError, ProjectError) as error:
            self.status.setText(str(error))

    def dossier(self):
        pile = self.pile.currentData()
        requirements = self.requirements.currentData()
        if pile:
            self.task(
                lambda: self.api.dossier(pile, requirements, self.author), self.dossier_created
            )

    def dossier_created(self, record):
        self.dossier_record = record
        self.history.setPlainText(json.dumps(record.payload, indent=2))
        self.set_activity(record)
        self.status.setText(
            "DRAFT close-out dossier recorded: "
            + record.payload["result"]["readiness"]
            + " — not certified"
        )
