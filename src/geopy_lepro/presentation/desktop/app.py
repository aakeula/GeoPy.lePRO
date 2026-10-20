"""Minimal Prompt 1 window and the bootstrap diagnostic reporting workflow."""

from collections.abc import Callable
from pathlib import Path
from threading import Event

from PySide6.QtCore import QThread, QUrl, Signal
from PySide6.QtGui import QColor, QDesktopServices, QIcon, QPalette
from PySide6.QtPdf import QPdfDocument
from PySide6.QtPdfWidgets import QPdfView
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from geopy_lepro import PRODUCT_NAME, __version__
from geopy_lepro.application.reports.contracts import ReportCancelled


class ReportWorker(QThread):
    completed = Signal(object)
    failed = Signal(str)
    cancelled = Signal()

    def __init__(self, generate: Callable, parent: QWidget):
        super().__init__(parent)
        self.stop_requested = Event()
        self.generate = generate

    def run(self):
        try:
            report = self.generate(self.stop_requested.is_set)
        except ReportCancelled:
            self.cancelled.emit()
        except Exception as exc:
            self.failed.emit(str(exc))
        else:
            self.completed.emit(report)


class ReportPreview(QDialog):
    def __init__(self, path: Path, parent: QWidget):
        super().__init__(parent)
        self.setWindowTitle(f"{PRODUCT_NAME} - PDF preview")
        self.resize(850, 700)
        layout = QVBoxLayout(self)
        self.document = QPdfDocument(self)
        self.view = QPdfView(self)
        self.view.setDocument(self.document)
        self.view.setPageMode(QPdfView.PageMode.MultiPage)
        self.view.setZoomMode(QPdfView.ZoomMode.FitToWidth)
        layout.addWidget(self.view)
        error = self.document.load(str(path))
        if error != QPdfDocument.Error.None_:
            raise OSError(f"PDF preview could not open the registered artifact: {error.name}")


class BootstrapWindow(QMainWindow):
    def __init__(self, service, report_root: Path, generate: Callable, compact: bool = False):
        super().__init__()
        self.service = service
        self.report_root = report_root
        self.generate = generate
        self.worker = None
        self.reports = []
        self.last_export = None
        self.setWindowTitle(f"{PRODUCT_NAME} - Repository bootstrap")
        self.resize(960, 700)
        self.setMinimumSize(640, 480)
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setContentsMargins(28, 24, 28, 24)
        title = QLabel(PRODUCT_NAME)
        title.setStyleSheet("font-size: 28px; font-weight: 600; color: #163449;")
        layout.addWidget(title)
        intro = QLabel(
            f"Version {__version__} | Prompt 1: repository bootstrap and deployment proof\n\n"
            "Offline Windows desktop application.\n"
            "Production geotechnical calculations: Not implemented.\n"
            "Project create/open, engineering records and the full interface: Not implemented.\n\n"
            "The synthetic deployment diagnostic checks the numerical dependencies "
            "and PDF renderer. "
            "Its output is a draft software diagnostic, with no engineering conclusions."
        )
        intro.setWordWrap(True)
        if compact:
            title.setText("Software diagnostic reports")
            intro.setText(
                "Working PDF workflow · Synthetic software diagnostic only. "
                "No engineering module report provider is implemented yet."
            )
        layout.addWidget(intro)
        actions = QHBoxLayout()
        self.generate_button = QPushButton(
            "Generate report" if compact else "Run diagnostic / Generate report"
        )
        self.generate_button.setAccessibleName(
            "Run synthetic deployment diagnostic and generate PDF"
        )
        self.generate_button.clicked.connect(self.start_report)
        actions.addWidget(self.generate_button)
        self.cancel_button = QPushButton("Cancel generation")
        self.cancel_button.setEnabled(False)
        self.cancel_button.clicked.connect(self.cancel_generation)
        actions.addWidget(self.cancel_button)
        layout.addLayout(actions)
        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.hide()
        layout.addWidget(self.progress)
        layout.addWidget(QLabel("Bootstrap diagnostic report register"))
        self.report_filter = QLineEdit()
        self.report_filter.setPlaceholderText(
            "Filter diagnostic reports by ID, activity or UTC date"
        )
        self.report_filter.setAccessibleName("Filter registered diagnostic reports")
        self.report_filter.textChanged.connect(self.filter_reports)
        layout.addWidget(self.report_filter)
        self.register = QListWidget()
        self.register.setAccessibleName("Registered bootstrap diagnostic reports")
        self.register.currentRowChanged.connect(self.selection_changed)
        layout.addWidget(self.register, 1)
        export_actions = QHBoxLayout()
        self.preview_button = QPushButton("Preview" if compact else "Preview PDF")
        self.preview_button.clicked.connect(self.preview_report)
        self.save_button = QPushButton("Save As...")
        self.save_button.clicked.connect(self.save_report)
        self.open_button = QPushButton("Open saved file")
        self.open_button.clicked.connect(self.open_export)
        self.folder_button = QPushButton("Show save folder")
        self.folder_button.clicked.connect(self.open_folder)
        for button in (self.preview_button, self.save_button, self.open_button, self.folder_button):
            export_actions.addWidget(button)
        layout.addLayout(export_actions)
        self.open_button.setEnabled(False)
        self.folder_button.setEnabled(False)
        note = QLabel(
            "Available format: PDF. CSV/XLSX and figures are unavailable for this diagnostic "
            "because no engineering tables or plots are produced.\n"
            f"Diagnostic register: {report_root}"
        )
        note.setWordWrap(True)
        layout.addWidget(note)
        self.statusBar().showMessage("Local / offline | No project open | Bootstrap only")
        self.refresh_register()

    def refresh_register(self):
        available = True
        try:
            self.reports = list(self.service.list_reports(self.report_root))
        except Exception as exc:
            self.statusBar().showMessage(f"Report register unavailable: {exc}")
            self.reports = []
            available = False
        self.register.clear()
        for report in self.reports:
            manifest = report.manifest
            self.register.addItem(
                f"Bootstrap / deployment diagnostic | {manifest.generated_at:%Y-%m-%d %H:%M} UTC "
                f"| Revision {manifest.report_revision} | Draft\n"
                f"Entity: bootstrap-environment | Report {manifest.report_id}"
            )
        if self.reports:
            self.register.setCurrentRow(0)
        self.filter_reports(self.report_filter.text())
        self.selection_changed()
        return available

    def filter_reports(self, query):
        visible = []
        for row in range(self.register.count()):
            item = self.register.item(row)
            item.setHidden(query.casefold() not in item.text().casefold())
            if not item.isHidden():
                visible.append(row)
        if self.register.currentRow() not in visible:
            self.register.setCurrentRow(visible[0] if visible else -1)
        self.selection_changed()

    def selected_report(self):
        row = self.register.currentRow()
        return self.reports[row] if 0 <= row < len(self.reports) else None

    def selection_changed(self, *_):
        selected = self.selected_report() is not None
        self.preview_button.setEnabled(selected)
        self.save_button.setEnabled(selected)

    def start_report(self):
        if self.worker is not None and self.worker.isRunning():
            return
        self.generate_button.setEnabled(False)
        self.cancel_button.setEnabled(True)
        self.progress.show()
        self.statusBar().showMessage("Generating synthetic diagnostic PDF...")
        self.worker = ReportWorker(self.generate, self)
        self.worker.completed.connect(self.report_completed)
        self.worker.failed.connect(self.report_failed)
        self.worker.cancelled.connect(lambda: self.statusBar().showMessage("Generation cancelled"))
        self.worker.finished.connect(self.generation_finished)
        self.worker.start()

    def cancel_generation(self):
        if self.worker is not None:
            self.worker.stop_requested.set()
            self.statusBar().showMessage("Cancellation requested...")

    def report_completed(self, _report):
        if self.refresh_register():
            self.statusBar().showMessage(
                "Draft diagnostic registered. Preview or Save As is available."
            )

    def report_failed(self, error):
        self.statusBar().showMessage("Diagnostic report failed. Existing reports were preserved.")
        QMessageBox.warning(self, "Diagnostic report failed", str(error))

    def generation_finished(self):
        self.progress.hide()
        self.generate_button.setEnabled(True)
        self.cancel_button.setEnabled(False)

    def preview_report(self):
        report = self.selected_report()
        if report is not None:
            try:
                ReportPreview(report.preview_path, self).exec()
            except OSError as exc:
                QMessageBox.warning(self, "Preview failed", str(exc))

    def save_report(self):
        report = self.selected_report()
        if report is None:
            return
        filename, _ = QFileDialog.getSaveFileName(
            self, "Save diagnostic PDF as", report.manifest.artifact_name, "PDF (*.pdf)"
        )
        try:
            saved = self.service.export_report(report, Path(filename) if filename else None)
        except (OSError, ValueError) as exc:
            self.statusBar().showMessage("Save failed. The registered report was preserved.")
            QMessageBox.warning(self, "Save failed", str(exc))
        else:
            if saved is None:
                self.statusBar().showMessage("Save cancelled. No external file created.")
                return
            self.last_export = saved
            self.open_button.setEnabled(True)
            self.folder_button.setEnabled(True)
            self.statusBar().showMessage(f"Saved diagnostic PDF: {saved}")

    def open_export(self):
        if self.last_export:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.last_export)))

    def open_folder(self):
        if self.last_export:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.last_export.parent)))

    def closeEvent(self, event):
        if self.worker is not None and self.worker.isRunning():
            self.cancel_generation()
            self.statusBar().showMessage("Cancelling generation; close again when it has finished.")
            event.ignore()
            return
        super().closeEvent(event)


def create_application(argv: list[str]) -> QApplication:
    app = QApplication.instance() or QApplication(argv)
    if app.property("geopyConfigured"):
        return app
    app.setApplicationName(PRODUCT_NAME)
    app.setOrganizationName(PRODUCT_NAME)
    app.setApplicationVersion(__version__)
    app.setWindowIcon(QIcon(str(Path(__file__).resolve().parents[2] / "resources" / "app.ico")))
    app.setStyle("Fusion")
    palette = QPalette()
    for role, color in (
        (QPalette.ColorRole.Window, "#f5f8fa"),
        (QPalette.ColorRole.WindowText, "#172f3f"),
        (QPalette.ColorRole.Base, "#ffffff"),
        (QPalette.ColorRole.AlternateBase, "#edf2f5"),
        (QPalette.ColorRole.Text, "#172f3f"),
        (QPalette.ColorRole.Button, "#edf2f5"),
        (QPalette.ColorRole.ButtonText, "#172f3f"),
        (QPalette.ColorRole.PlaceholderText, "#647783"),
        (QPalette.ColorRole.Highlight, "#d5e9ec"),
        (QPalette.ColorRole.HighlightedText, "#172f3f"),
    ):
        palette.setColor(role, QColor(color))
    for role in (QPalette.ColorRole.Text, QPalette.ColorRole.ButtonText):
        palette.setColor(QPalette.ColorGroup.Disabled, role, QColor("#84939c"))
    app.setPalette(palette)
    # Replacing QStyle on every service/test event-loop lookup traverses all live
    # widgets, including active charts/dialogs. Configure each QApplication once.
    app.setProperty("geopyConfigured", True)
    return app
