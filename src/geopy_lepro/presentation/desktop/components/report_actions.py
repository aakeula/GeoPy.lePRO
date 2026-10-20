"""Consistent unavailable report controls until a real activity provider exists."""

from PySide6.QtWidgets import QHBoxLayout, QPushButton, QVBoxLayout, QWidget

from .fields import wrapped


class ReportActions(QWidget):
    def __init__(self, scope: str, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        row = QHBoxLayout()
        self.buttons = []
        for text in ("Generate report", "Preview", "Save As..."):
            button = QPushButton(text)
            button.setEnabled(False)
            button.setToolTip(f"Not implemented: no completed {scope} activity or stored result")
            button.setAccessibleDescription(button.toolTip())
            self.buttons.append(button)
            row.addWidget(button)
        row.addStretch()
        layout.addLayout(row)
        self.notice = wrapped(
            f"Not implemented · {scope} reports require a completed activity "
            "and immutable snapshot. "
            "The Reports page offers the working software diagnostic PDF only.",
            "muted",
        )
        layout.addWidget(self.notice)
