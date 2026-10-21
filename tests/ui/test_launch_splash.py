"""Actual Qt launch controls, worker failures, fast handover and screen fitting."""

import time
from threading import Event

import pytest
from PySide6.QtCore import QRect, QThread, QTimer
from PySide6.QtWidgets import QApplication, QMessageBox, QWidget

from geopy_lepro.presentation.desktop.launch_splash import LaunchSplash, StartupController


@pytest.fixture
def app():
    return QApplication.instance() or QApplication(["Launch verification"])


def wait(app, predicate):
    end = time.monotonic() + 10
    while not predicate():
        app.processEvents()
        if time.monotonic() > end:
            pytest.fail("Startup did not complete")
        time.sleep(0.001)


@pytest.mark.parametrize("bounds", [(1440, 900), (1280, 720), (800, 600), (640, 360)])
def test_artwork_fits_without_clipping_and_real_unknown_progress(app, bounds):
    splash = LaunchSplash()
    area = QRect(100, 50, *bounds)
    splash.fit_to_available(area)
    assert area.contains(splash.geometry())
    assert (
        abs(splash.width() / splash.height() - splash.artwork.width() / splash.artwork.height())
        < 0.01
    )
    assert (splash.progress.minimum(), splash.progress.maximum()) == (0, 0)
    assert splash.status_rect().contains(splash.progress.geometry())
    assert splash.status_rect().contains(splash.status.geometry())
    assert not splash.grab().isNull()
    splash.stop("Done")
    splash.close()


def test_fast_handover_has_no_minimum_duration_and_widgets_stay_on_gui_thread(app):
    calls = []

    def prepare(stage):
        assert QThread.currentThread() != app.thread()
        stage("Actual preparation")
        calls.append("prepared")
        return "prepared"

    def create(value):
        assert QThread.currentThread() == app.thread()
        assert value == "prepared"
        calls.append("window")
        return QWidget()

    splash = LaunchSplash()
    controller = StartupController(splash, prepare, create, pytest.fail)
    controller.ready.connect(lambda: calls.append("ready"))
    controller.start()
    assert splash.isVisible()
    wait(app, lambda: "ready" in calls)
    assert calls == ["prepared", "window", "ready"]
    assert not splash.isVisible()
    assert controller.window.isVisible()
    assert controller.window.windowFlags() & splash.windowFlags() != splash.windowFlags()
    controller.window.close()


def test_slow_preparation_keeps_event_loop_responsive(app):
    release = Event()
    heartbeat = []
    splash = LaunchSplash()
    controller = StartupController(
        splash, lambda stage: release.wait(5), lambda result: QWidget(), pytest.fail
    )
    ready = []
    controller.ready.connect(lambda: ready.append(True))
    controller.start()
    QTimer.singleShot(0, lambda: heartbeat.append(True))
    wait(app, lambda: heartbeat)
    assert splash.isVisible() and controller.worker.isRunning()
    release.set()
    wait(app, lambda: ready)
    controller.window.close()


@pytest.mark.parametrize("phase", ["worker", "window"])
def test_failures_stop_loading_and_never_show_success(app, phase):
    def fail(*args):
        raise RuntimeError("SYNTHETIC initialization failure")

    errors, ready = [], []
    splash = LaunchSplash()
    controller = StartupController(
        splash,
        fail if phase == "worker" else lambda stage: None,
        fail if phase == "window" else lambda value: QWidget(),
        errors.append,
    )
    controller.ready.connect(lambda: ready.append(True))
    controller.start()
    wait(app, lambda: errors)
    assert "SYNTHETIC initialization failure" in errors[0]
    assert not splash.loading and splash.progress.isHidden()
    assert not ready
    splash.close()


def test_real_composition_failure_logs_and_exit_needs_no_test_interaction(
    app, tmp_path, monkeypatch
):
    from geopy_lepro import desktop_startup

    def fail(*args):
        raise RuntimeError("SYNTHETIC service preparation failure")

    def close_error():
        for widget in app.topLevelWidgets():
            if isinstance(widget, QMessageBox) and "Startup failed" in widget.windowTitle():
                assert "project files have not been opened" in widget.text()
                assert "SYNTHETIC service preparation failure" in widget.detailedText()
                widget.reject()

    monkeypatch.setattr(desktop_startup, "prepare_services", fail)
    timer = QTimer()
    timer.timeout.connect(close_error)
    timer.start(10)
    try:
        assert desktop_startup.run_desktop(local_root=tmp_path) == 1
        assert "SYNTHETIC service preparation failure" in (tmp_path / "logs/startup.log").read_text(
            encoding="utf-8"
        )
        assert not app.startup_controller.splash.loading
    finally:
        timer.stop()
        app.startup_controller.splash.close()


@pytest.mark.parametrize("phase", ["artwork", "logging"])
def test_opt_in_proof_exits_without_dialog_even_before_controller_exists(
    app, tmp_path, monkeypatch, phase
):
    from geopy_lepro import desktop_startup
    from geopy_lepro.infrastructure import startup_logging
    from geopy_lepro.presentation.desktop import launch_splash

    def fail(*args):
        raise OSError(f"SYNTHETIC {phase} unavailable")

    if phase == "artwork":
        monkeypatch.setattr(launch_splash, "LaunchSplash", fail)
    else:
        monkeypatch.setattr(startup_logging, "startup_logger", fail)
    failures = []
    assert (
        desktop_startup.run_desktop(local_root=tmp_path, noninteractive_failure=failures.append)
        == 1
    )
    assert f"SYNTHETIC {phase} unavailable" in failures[0]
    assert not any(isinstance(w, QMessageBox) and w.isVisible() for w in app.topLevelWidgets())
