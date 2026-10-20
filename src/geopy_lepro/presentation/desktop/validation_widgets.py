"""Validation & Reviews workspace. Application services enforce every transition."""

import json
from pathlib import Path

from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from geopy_lepro.application.validation.service import NOTICE

from .investigation_widgets import ActivityTools


class ValidationWorkspace(QWidget):
    def __init__(self, session, author, task, changed, parent=None):
        super().__init__(parent)
        self.session, self.author, self.task, self.changed = session, author, task, changed
        self.api = session.validation_reviews()
        layout = QVBoxLayout(self)
        title = QLabel("GeoPy.lePRO · Validation & Reviews\n" + NOTICE)
        title.setWordWrap(True)
        layout.addWidget(title)
        self.methods = QTableWidget(0, 5)
        self.methods.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.methods.setHorizontalHeaderLabels(
            [
                "Method / version",
                "Software",
                "Engineering",
                "Independent review",
                "Outstanding requirements",
            ]
        )
        layout.addWidget(self.methods)
        row = QHBoxLayout()
        self.packages = QComboBox()
        self.packages.setMinimumWidth(280)
        row.addWidget(self.packages)
        self.operation = QComboBox()
        self.operation.addItems(
            [
                "package",
                "benchmark run",
                "pending review",
                "review decision",
                "engineering assessment",
                "review authority",
                "impact assessment",
                "preliminary use",
            ]
        )
        self.operation.currentTextChanged.connect(self.load_form)
        row.addWidget(self.operation)
        self.attach = QPushButton("Attach managed evidence...")
        self.attach.clicked.connect(self.attach_evidence)
        row.addWidget(self.attach)
        layout.addLayout(row)
        self.editor = QPlainTextEdit()
        self.editor.setMinimumHeight(240)
        layout.addWidget(self.editor)
        row = QHBoxLayout()
        self.save = QPushButton("Validate and record")
        self.save.clicked.connect(self.record)
        row.addWidget(self.save)
        self.capture = QPushButton("Capture validation dossier / register")
        self.capture.clicked.connect(
            lambda: self.task(lambda: self.api.dossier(self.author), self.saved)
        )
        row.addWidget(self.capture)
        self.example = QPushButton("Add SYNTHETIC SPT benchmark")
        self.example.clicked.connect(
            lambda: self.task(lambda: self.api.synthetic_example(self.author), self.saved)
        )
        row.addWidget(self.example)
        self.run_example = QPushButton("Run SPT benchmarks")
        self.run_example.clicked.connect(self.run_benchmarks)
        row.addWidget(self.run_example)
        layout.addLayout(row)
        self.history = QComboBox()
        self.history.currentIndexChanged.connect(self.show_history)
        layout.addWidget(self.history)
        self.details = QPlainTextEdit()
        self.details.setReadOnly(True)
        layout.addWidget(self.details)
        self.tools = ActivityTools(session, task, self.activity_id, changed, self)
        self.tools.format.clear()
        self.tools.format.addItems(["pdf", "csv", "xlsx", "zip"])
        layout.addWidget(self.tools)
        self.refresh()
        self.load_form()

    def refresh(self):
        selected = self.packages.currentData()
        self.packages.clear()
        self.packages.addItem("Select exact validation package", "")
        for r in self.api.records("package"):
            self.packages.addItem(
                r.payload["method_id"] + " / " + r.payload["method_version"] + " · " + r.key[-8:],
                r.key,
            )
        self.packages.setCurrentIndex(max(0, self.packages.findData(selected)))
        inventory = self.api.inventory()
        self.methods.setRowCount(len(inventory))
        for i, method in enumerate(inventory):
            status = method["status"]
            for j, value in enumerate(
                [
                    method["method_id"] + " / " + method["version"],
                    status["software_verification"],
                    status["engineering_validation"],
                    status["independent_review"],
                    "; ".join(status.get("restrictions", []) + status["outstanding_requirements"]),
                ]
            ):
                self.methods.setItem(i, j, QTableWidgetItem(str(value)))
        self.methods.resizeColumnsToContents()
        self.history.clear()
        for r in self.api.records():
            self.history.addItem(r.kind + " · " + r.created_at + " · " + r.key[-8:], r.key)
        self.history.setCurrentIndex(self.history.count() - 1)

    def load_form(self, *_):
        forms = {
            "package": dict(
                method_id="",
                method_version="1",
                scope="",
                exclusions=[],
                equations=[],
                references=[],
                adopted_standards=(
                    "State exact editions/clauses or explicitly not applicable with reasons"
                ),
                validation_requirements=[],
                evidence_ids=[],
                benchmarks=[
                    dict(
                        id="",
                        inputs={},
                        expected=None,
                        unit="",
                        origin="independent analytical derivation",
                        source_reference="",
                        independence_explanation="",
                        source_evidence_id="",
                        generated_by_tested_implementation=False,
                        absolute_tolerance=None,
                        relative_tolerance=None,
                    )
                ],
            ),
            "benchmark run": dict(
                actuals={"benchmark identifier": {"value": None, "unit": ""}}, evidence_ids=[]
            ),
            "pending review": dict(
                decision="pending",
                reviewer_name=None,
                findings="Review requested; reviewer may remain unnamed",
            ),
            "review decision": dict(
                decision="accepted with restrictions",
                reviewer_name="",
                organization="",
                qualifications="",
                registration="State registration or reason not applicable",
                relationship="",
                conflicts="",
                independence_rationale="",
                independent=False,
                build_id=self.api.build_id,
                scope="",
                date="YYYY-MM-DD",
                findings="",
                unresolved_issues=[],
                restrictions=[],
                review_document_id="",
                evidence_reviewed_ids=[],
                requirement_dispositions={},
            ),
            "engineering assessment": dict(status="in progress", rationale="", evidence_ids=[]),
            "review authority": dict(registrars=[], rationale="", evidence_ids=[]),
            "impact assessment": dict(
                new_version="",
                changes="Equations / factors / dependencies / processing: describe changes",
                assessment="",
                revalidation_required=True,
            ),
            "preliminary use": dict(method_ids=[], acknowledgement=False),
        }
        self.editor.setPlainText(json.dumps(forms[self.operation.currentText()], indent=2))

    def attach_evidence(self):
        path, _ = QFileDialog.getOpenFileName(self, "Attach evidence to managed project storage")
        if path:
            self.task(
                lambda: self.session.add_attachment(Path(path), self.author), self.attachment_saved
            )

    def attachment_saved(self, attachment):
        self.details.setPlainText(
            "Managed evidence reference (copy attachment_id into form):\n"
            + json.dumps(attachment, indent=2)
            + "\n"
            + NOTICE
        )
        self.changed()

    def record(self):
        text = self.editor.toPlainText()
        key = self.packages.currentData()
        operation = self.operation.currentText()

        def perform():
            data = json.loads(text)
            if operation == "package":
                return self.api.package(data, self.author)
            if operation == "benchmark run":
                return self.api.benchmark_run(
                    key, data["actuals"], data["evidence_ids"], self.author
                )
            if operation in {"pending review", "review decision"}:
                return self.api.review(key, data, self.author)
            if operation == "engineering assessment":
                return self.api.assess(
                    key, data["status"], data["rationale"], data["evidence_ids"], self.author
                )
            if operation == "review authority":
                return self.api.authority(
                    data["registrars"], data["rationale"], data["evidence_ids"], self.author
                )
            if operation == "impact assessment":
                return self.api.impact(
                    key,
                    data["new_version"],
                    data["changes"],
                    data["assessment"],
                    data["revalidation_required"],
                    self.author,
                )
            return self.api.preliminary_policy(
                data["method_ids"], data["acknowledgement"], self.author
            )

        self.task(perform, self.saved)

    def saved(self, record):
        self.refresh()
        if record.kind == "validation:package":
            self.packages.setCurrentIndex(self.packages.findData(record.key))
        self.changed()

    def run_benchmarks(self):
        key = self.packages.currentData()
        self.task(lambda: self.api.run_spt_benchmarks(key, self.author), self.saved)

    def show_history(self, *_):
        record = self.session.read_record(self.history.currentData() or "")
        if record:
            self.details.setPlainText(json.dumps(record.payload, indent=2))

    def activity_id(self):
        key = self.history.currentData()
        return next(
            (
                a.activity_id
                for a in reversed(self.session.activities())
                if a.snapshot.payload.get("details", {}).get("record_key") == key
            ),
            None,
        )
