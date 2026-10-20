"Synthetic input layouts. No calculations, database operations or saved activities."

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QPen
from PySide6.QtWidgets import (
    QFormLayout,
    QGraphicsScene,
    QGraphicsView,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from geopy_lepro.application.demo import DemoPage
from geopy_lepro.presentation.desktop.components.data_table import SessionTable
from geopy_lepro.presentation.desktop.components.fields import (
    EvidenceLink,
    QuantityField,
    ValidationPanel,
    wrapped,
)
from geopy_lepro.presentation.desktop.components.report_actions import ReportActions


class DemoModulePage(QWidget):
    dirty = Signal()
    selected = Signal(str)
    navigate_requested = Signal(str, str)

    def __init__(self, spec: DemoPage, parent=None):
        super().__init__(parent)
        self.spec = spec
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.tabs = QTabWidget()
        self.tabs.setAccessibleName(f"{spec.title} detail tabs")
        inputs = QWidget()
        inputs_layout = QVBoxLayout(inputs)
        self.records = SessionTable(spec.headers, spec.rows)
        self.records.edited.connect(self.dirty)
        self.records.selection_changed.connect(self.selected)
        inputs_layout.addWidget(self.records, 1)
        form = QFormLayout()
        self.quantity = QuantityField(spec.field_label, spec.unit, spec.value)
        self.quantity.changed.connect(self.dirty)
        form.addRow(self.quantity)
        self.notes = QLineEdit()
        self.notes.setPlaceholderText("Optional synthetic session note; not saved")
        self.notes.setAccessibleName(f"{spec.title} synthetic session note")
        self.notes.textEdited.connect(self.dirty)
        label = QLabel("&Session note")
        label.setBuddy(self.notes)
        form.addRow(label, self.notes)
        inputs_layout.addLayout(form)
        input_scroll = QScrollArea()
        input_scroll.setWidgetResizable(True)
        input_scroll.setWidget(inputs)
        input_scroll.setAccessibleName(f"{spec.title} scrollable inputs")
        self.tabs.addTab(input_scroll, "Inputs")
        validation = QWidget()
        validation_layout = QVBoxLayout(validation)
        validation_layout.addWidget(ValidationPanel(spec.caution))
        validation_layout.addStretch()
        self.tabs.addTab(validation, "Validation")
        for name, message in (
            (
                "Results",
                "Not implemented · No calculation has run and no engineering result exists.",
            ),
            ("Evidence", "Synthetic references only. There are no attached source documents."),
            (
                "History",
                "Not implemented · Session edits are not an audit trail or persisted revisions.",
            ),
        ):
            body = QWidget()
            body_layout = QVBoxLayout(body)
            body_layout.addWidget(wrapped(message))
            if name == "Evidence":
                body_layout.addWidget(EvidenceLink(spec.rows[0][0]))
            body_layout.addStretch()
            self.tabs.addTab(body, name)
        layout.addWidget(self.tabs, 1)
        self.report_actions = ReportActions(spec.title)
        layout.addWidget(self.report_actions)


class OverviewPage(QWidget):
    navigate_requested = Signal(str, str)

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        body = QWidget()
        content = QVBoxLayout(body)
        cards = QHBoxLayout()
        for title, value, route, query in (
            ("Investigation records", "3 synthetic boreholes", "investigation", ""),
            ("Foundation inputs", "2 unassessed piles", "design", ""),
            ("Evidence gaps", "2 synthetic issues", "quality", ""),
        ):
            card = QPushButton(f"{title}\n\n{value}\nView records →")
            card.setObjectName("overviewCard")
            card.setMinimumHeight(112)
            card.clicked.connect(
                lambda _=False, r=route, q=query: self.navigate_requested.emit(r, q)
            )
            cards.addWidget(card)
        content.addLayout(cards)
        content.addWidget(wrapped("Workspace readiness", "sectionTitle"))
        content.addWidget(
            ValidationPanel(
                "Design basis unresolved · Ground model unreviewed · Testing evidence missing. "
                "Stale results / overdue monitoring / pending engineering reviews: not evaluated."
            )
        )
        content.addWidget(
            wrapped("Synthetic site plan · Schematic, not a survey or design", "sectionTitle")
        )
        scene = QGraphicsScene(0, 0, 620, 210, self)
        for x in range(20, 620, 40):
            scene.addLine(x, 0, x, 210, QPen(QColor("#e5edf0")))
        for y in range(10, 210, 40):
            scene.addLine(0, y, 620, y, QPen(QColor("#e5edf0")))
        for x, y, title, borehole in (
            (75, 50, "BH-S01", True),
            (300, 135, "BH-S02", True),
            (510, 50, "BH-S03", True),
            (220, 65, "P-S01", False),
            (410, 145, "P-S02", False),
        ):
            if borehole:
                scene.addEllipse(x, y, 12, 12, QPen(QColor("#087f83")), QColor("#087f83"))
            else:
                scene.addRect(x, y, 12, 12, QPen(QColor("#24445a")), QColor("#24445a"))
            scene.addText(title).setPos(x + 16, y - 5)
        self.plan = QGraphicsView(scene)
        self.plan.setAccessibleName(
            "Synthetic schematic: three boreholes and two piles; not a survey"
        )
        self.plan.setMinimumHeight(230)
        content.addWidget(self.plan)
        content.addWidget(
            wrapped("Legend: teal circle = borehole · navy square = pile · No coordinate reference")
        )
        content.addWidget(ReportActions("Overview"))
        content.addStretch()
        scroll.setWidget(body)
        layout.addWidget(scroll)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.plan.fitInView(self.plan.sceneRect(), Qt.AspectRatioMode.KeepAspectRatio)
