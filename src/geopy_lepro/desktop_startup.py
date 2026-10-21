"""Normal-desktop composition only. Diagnostic entry points bypass this module."""

import sys
from pathlib import Path

from geopy_lepro import PRODUCT_NAME, __version__


def prepare_services(local_root, stage):
    # Only non-Qt imports/adapters run on this worker. No project is opened.
    stage("Loading reporting and numerical dependencies…")
    from geopy_lepro.infrastructure.reporting import create_report_service

    service = create_report_service()
    stage("Loading project storage…")
    from geopy_lepro.infrastructure.persistence.projects import LocalProjectGateway

    return service, LocalProjectGateway(local_root / "settings", service)


def create_workspace(prepared, root):
    from geopy_lepro.bootstrap import diagnostic_values
    from geopy_lepro.presentation.desktop.app import create_application
    from geopy_lepro.presentation.desktop.durable_shell import DurableShellWindow

    create_application([PRODUCT_NAME])
    service, gateway = prepared
    return DurableShellWindow(
        service,
        root,
        lambda cancelled: service.generate_bootstrap_report(
            root, diagnostic_values(), cancelled=cancelled
        ),
        gateway,
    )


def run_desktop(*, local_root=None, observe=None, noninteractive_failure=None):
    from PySide6.QtCore import QStandardPaths, QTimer, QUrl
    from PySide6.QtGui import QDesktopServices
    from PySide6.QtWidgets import QApplication, QMessageBox

    from geopy_lepro.infrastructure.startup_logging import startup_logger
    from geopy_lepro.presentation.desktop.launch_splash import LaunchSplash, StartupController

    # Minimal Qt first: importing the full app module also loads PDF infrastructure.
    app = QApplication.instance() or QApplication([PRODUCT_NAME])
    app.setApplicationName(PRODUCT_NAME)
    app.setOrganizationName(PRODUCT_NAME)
    app.setApplicationVersion(__version__)
    app.setQuitOnLastWindowClosed(False)
    local_root = local_root or Path(
        QStandardPaths.writableLocation(QStandardPaths.AppLocalDataLocation)
    )
    logger = None
    log_path = None

    def failure(detail):
        if logger:
            logger.error("Startup failed\n%s", detail)
        else:
            print(detail, file=sys.stderr)
        if noninteractive_failure:
            noninteractive_failure(detail)
            QTimer.singleShot(0, lambda: app.exit(1))
            return
        box = QMessageBox()
        box.setIcon(QMessageBox.Icon.Critical)
        box.setWindowTitle("Geo.pylePRO — Startup failed")
        location = f"Technical details: {log_path}" if log_path else "Local log unavailable."
        box.setText("The workspace could not start. Your project files have not been opened.")
        box.setInformativeText(
            "Exit, check the application installation and access to local settings, "
            f"then try again.\n{location}"
        )
        box.setDetailedText(detail)
        box.addButton("Exit", QMessageBox.ButtonRole.RejectRole)
        if log_path:
            logs = box.addButton("Open log folder", QMessageBox.ButtonRole.ActionRole)
            logs.clicked.connect(
                lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(log_path.parent)))
            )
        box.finished.connect(lambda _: app.exit(1))
        app.startup_error = box  # Retain the non-modal dialog through the event loop.
        box.open()

    try:
        logger, log_path = startup_logger(local_root)
        logger.info("Starting %s %s", PRODUCT_NAME, __version__)
        splash = LaunchSplash()
        controller = StartupController(
            splash,
            lambda stage: prepare_services(local_root, stage),
            lambda prepared: create_workspace(prepared, local_root / "bootstrap_reports"),
            failure,
        )
        controller.ready.connect(lambda: logger.info("Main workspace displayed"))
        app.startup_controller = controller
        controller.start()
        if observe:
            observe(controller)
    except Exception:
        import traceback

        failure(traceback.format_exc())
    result = app.exec()
    if logger:
        for handler in logger.handlers:
            handler.close()
    return result
