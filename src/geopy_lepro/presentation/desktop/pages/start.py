"""Start screen: explicit storage limits and an actual synthetic workspace action."""

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from geopy_lepro import PRODUCT_NAME, __version__
from geopy_lepro.presentation.desktop.components.fields import wrapped


class StartPage(QScrollArea):
    open_demo = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWidgetResizable(True)
        body = QWidget()
        self.setWidget(body)
        layout = QVBoxLayout(body)
        layout.setContentsMargins(48, 42, 48, 32)
        layout.setSpacing(20)
        layout.addWidget(wrapped("GROUND INVESTIGATION → FOUNDATION RECORDS", "eyebrow"))
        layout.addWidget(wrapped(PRODUCT_NAME, "heroTitle"))
        layout.addWidget(
            wrapped(
                "One connected workspace, from ground evidence to foundation decisions.", "subtitle"
            )
        )
        layout.addWidget(
            wrapped(
                "Interface preview · Offline Windows desktop · "
                "No production engineering calculations",
                "caution",
            )
        )
        row = QHBoxLayout()
        self.new_button = QPushButton("New Project")
        self.open_button = QPushButton("Open Project")
        self.restore_button = QPushButton("Restore Backup")
        for button in (self.new_button, self.open_button, self.restore_button):
            button.setEnabled(False)
            button.setToolTip("Not implemented · Project storage and recovery begin in Prompt 3")
            row.addWidget(button)
        row.addStretch()
        layout.addLayout(row)
        layout.addWidget(
            wrapped(
                "Not implemented · New, Open and Restore require the project-storage milestone. "
                "No file has been opened and no project will be created in this preview.",
                "muted",
            )
        )
        card = QFrame()
        card.setObjectName("demoCard")
        card_layout = QVBoxLayout(card)
        card_layout.setSpacing(14)
        card_layout.addWidget(wrapped("Explore the synthetic workspace", "sectionTitle"))
        card_layout.addWidget(
            wrapped(
                "SYN-001 · Coastal site demonstration\n"
                "Inspect all modules, edit temporary layout values and try the report diagnostic. "
                "This is synthetic data, not a live job. "
                "Nothing is saved as an engineering project."
            )
        )
        self.demo_button = QPushButton("Open &Synthetic Workspace")
        self.demo_button.setObjectName("primaryButton")
        self.demo_button.setAccessibleName("Open synthetic workspace; not a live project")
        self.demo_button.clicked.connect(self.open_demo)
        card_layout.addWidget(self.demo_button)
        layout.addWidget(card)
        layout.addWidget(wrapped("Recent Projects", "sectionTitle"))
        layout.addWidget(
            wrapped(
                "No real recent projects. Recent-project history and missing-path checks are "
                "not implemented until project storage exists.\n"
                "The built-in synthetic workspace has no project file location.",
                "muted",
            )
        )
        layout.addStretch()
        layout.addWidget(
            wrapped(f"Version {__version__} · Local / offline · Prompt 2 interface shell", "muted")
        )
