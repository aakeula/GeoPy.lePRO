"Accessible quantity fields, independent status dimensions and evidence references."

from PySide6.QtCore import QLocale, Signal
from PySide6.QtGui import QDoubleValidator
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)


def wrapped(text: str, name: str = "") -> QLabel:
    label = QLabel(text)
    label.setWordWrap(True)
    if name:
        label.setObjectName(name)
    return label


class QuantityField(QWidget):
    changed = Signal()

    def __init__(self, label: str, unit: str, value: str, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        caption = QLabel(label)
        layout.addWidget(caption)
        row = QHBoxLayout()
        self.edit = QLineEdit(value)
        self.edit.setAccessibleName(f"{label}, {unit}, synthetic session value")
        caption.setBuddy(self.edit)
        validator = QDoubleValidator(-1e12, 1e12, 6, self)
        locale = QLocale.c()
        locale.setNumberOptions(QLocale.NumberOption.RejectGroupSeparator)
        validator.setLocale(locale)
        validator.setNotation(QDoubleValidator.Notation.StandardNotation)
        self.edit.setValidator(validator)
        row.addWidget(self.edit, 1)
        row.addWidget(QLabel(unit))
        layout.addLayout(row)
        self.message = wrapped("Decimal point: '.' · No unit conversion or engineering validation")
        self.message.setObjectName("muted")
        layout.addWidget(self.message)
        self.edit.textChanged.connect(self._changed)

    def _changed(self):
        valid = self.edit.hasAcceptableInput()
        self.message.setText(
            "Session value only · No engineering validation"
            if valid
            else "Input incomplete: enter a number using '.' as the decimal point"
        )
        self.edit.setAccessibleDescription(self.message.text())
        self.changed.emit()


class StateIndicators(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        for text in (
            "Execution: Not run",
            "Review: Draft / unreviewed",
            "Freshness: No result snapshot",
        ):
            label = wrapped(text, "stateBadge")
            label.setAccessibleName(text)
            layout.addWidget(label)


class ValidationPanel(QWidget):
    def __init__(self, caution: str, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(wrapped("BLOCKED · Engineering validation has not run", "blocking"))
        layout.addWidget(wrapped(caution))
        layout.addWidget(
            wrapped(
                "CAUTION · All displayed records are synthetic. Missing evidence is not a pass.",
                "caution",
            )
        )


class EvidenceLink(QPushButton):
    def __init__(self, reference: str, parent=None):
        super().__init__("View evidence details", parent)
        self.reference = reference
        self.setToolTip(f"Synthetic reference: {reference}; no real attachment")
        self.setAccessibleName(f"View synthetic evidence reference {reference}")
        self.clicked.connect(self.show_reference)

    def show_reference(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Synthetic evidence reference")
        dialog.resize(500, 300)
        layout = QVBoxLayout(dialog)
        details = QTextBrowser()
        details.setPlainText(
            f"Reference: {self.reference}\n\nSYNTHETIC fixture · Not an attached document.\n"
            "Source: built-in interface demonstration.\nReview: unreviewed.\n"
            "Confidence: not assessed.\nHash: unavailable; there are no attachment bytes.\n\n"
            "Open attachment: Not implemented. Project file storage begins in Prompt 3."
        )
        layout.addWidget(details)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        dialog.exec()
