"""Early, DPI-aware launch artwork and main-thread startup handover.

The approved bitmap supplies branding/illustration. Its decorative progress area
is covered by live Qt controls; no bitmap percentage is used as startup progress.
"""

from collections.abc import Callable
from importlib.resources import files

from PySide6.QtCore import QObject, QRect, QRectF, QSize, Qt, QThread, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPixmap
from PySide6.QtWidgets import QApplication, QLabel, QProgressBar, QWidget

ARTWORK = "resources/images/Launch_Screen_v3.png"


class LaunchSplash(QWidget):
    def __init__(self):
        super().__init__(None, Qt.WindowType.SplashScreen | Qt.WindowType.FramelessWindowHint)
        self.setWindowTitle("Geo.pylePRO — Starting")
        self.setAccessibleName("Geo.pylePRO by akeula launch screen")
        self.artwork = QPixmap()
        if not self.artwork.loadFromData(files("geopy_lepro").joinpath(ARTWORK).read_bytes()):
            raise OSError("The packaged launch artwork could not be decoded")
        self.loading = True
        self.progress = QProgressBar(self)
        self.progress.setRange(0, 0)
        self.progress.setTextVisible(False)
        self.progress.setAccessibleName("Startup in progress; completion percentage unknown")
        self.progress.setStyleSheet(
            "QProgressBar {border:0; background:#20394b; border-radius:2px;}"
            "QProgressBar::chunk {background:#15c9dc; border-radius:2px;}"
        )
        self.status = QLabel("Starting application…", self)
        self.status.setStyleSheet("color:#ced9e6; background:transparent;")
        self.status.setWordWrap(True)
        self.fit_to_available(self.screen().availableGeometry())

    def fit_to_available(self, available: QRect):
        # Qt uses device-independent pixels; leave margins even on small displays.
        bounds = QSize(max(1, available.width() - 40), max(1, available.height() - 40))
        size = self.artwork.size().scaled(
            QSize(min(1120, bounds.width()), min(630, bounds.height())),
            Qt.AspectRatioMode.KeepAspectRatio,
        )
        self.setFixedSize(size)
        self.move(available.center() - self.rect().center())
        self._layout_status()

    def artwork_rect(self) -> QRect:
        return self.rect()

    def status_rect(self) -> QRect:
        return QRectF(
            self.width() * 0.045,
            self.height() * 0.824,
            self.width() * 0.405,
            self.height() * 0.12,
        ).toAlignedRect()

    def resizeEvent(self, event):
        self._layout_status()
        super().resizeEvent(event)

    def _layout_status(self):
        panel = self.status_rect()
        inset = max(4, round(self.width() * 0.011))
        bar_height = max(3, round(self.height() * 0.006))
        self.progress.setGeometry(
            panel.x() + inset, panel.y() + inset, panel.width() - 2 * inset, bar_height
        )
        self.status.setGeometry(
            panel.x() + inset,
            panel.y() + inset + bar_height + 5,
            panel.width() - 2 * inset,
            panel.height() - inset - bar_height - 5,
        )
        font = QFont("Segoe UI")
        font.setPixelSize(max(9, round(self.height() * 0.020)))
        self.status.setFont(font)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        painter.drawPixmap(self.artwork_rect(), self.artwork)
        # Opaque native-control panel fully occludes both baked-in bar and message.
        painter.fillRect(self.status_rect(), QColor("#081925"))

    def set_stage(self, text: str):
        self.status.setText(text)
        self.status.setAccessibleName(text)

    def stop(self, text: str):
        self.loading = False
        self.progress.hide()
        self.set_stage(text)

    def closeEvent(self, event):
        # Prevent Alt+F4 from destroying a running import thread. Failure offers Exit.
        if self.loading:
            event.ignore()
        else:
            super().closeEvent(event)


class PreparationWorker(QThread):
    stage = Signal(str)

    def __init__(self, prepare: Callable, parent):
        super().__init__(parent)
        self.prepare = prepare
        self.result = None
        self.failure = None

    def run(self):
        try:
            self.result = self.prepare(self.stage.emit)
        except Exception:
            import traceback

            self.failure = traceback.format_exc()


class StartupController(QObject):
    """Composition callbacks keep storage/import work out of the presentation layer."""

    ready = Signal()
    failed = Signal(str)

    def __init__(self, splash, prepare, create_window, on_failure):
        super().__init__()
        self.splash = splash
        self.create_window = create_window
        self.on_failure = on_failure
        self.window = None
        self.worker = PreparationWorker(prepare, self)
        self.worker.stage.connect(splash.set_stage)
        self.worker.finished.connect(self._prepared)

    def start(self):
        self.splash.show()
        self.splash.repaint()
        QTimer.singleShot(0, self.worker.start)

    def _prepared(self):
        if self.worker.failure:
            self._fail(self.worker.failure)
            return
        self.splash.set_stage("Preparing workspace…")
        # Let the stage paint before bounded, main-thread Qt widget construction.
        QTimer.singleShot(0, self._create_window)

    def _create_window(self):
        try:
            assert QThread.currentThread() == QApplication.instance().thread()
            self.window = self.create_window(self.worker.result)
            self.window.show()
            QTimer.singleShot(0, self._handover)
        except Exception:
            import traceback

            self._fail(traceback.format_exc())

    def _handover(self):
        if not self.window.isVisible():
            self._fail("The main workspace did not become visible.")
            return
        self.splash.stop("Workspace ready")
        self.splash.close()
        self.window.raise_()
        QApplication.instance().setQuitOnLastWindowClosed(True)
        self.ready.emit()

    def _fail(self, detail):
        if self.window:
            self.window.close()
        self.splash.stop("Startup could not complete. See the error message.")
        self.failed.emit(detail)
        self.on_failure(detail)
