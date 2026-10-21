"""Opt-in source/frozen launch proof. No user project is opened or modified."""

import hashlib
import json
import sys
import time
from importlib.resources import files

from geopy_lepro import __version__


def run(output):
    from PySide6.QtCore import QRect, QTimer
    from PySide6.QtWidgets import QApplication

    from geopy_lepro.desktop_startup import run_desktop
    from geopy_lepro.presentation.desktop.launch_splash import ARTWORK

    output.mkdir(parents=True, exist_ok=True)
    started = time.monotonic()
    evidence = dict(
        status="running",
        version=__version__,
        frozen=bool(getattr(sys, "frozen", False)),
        stages=[],
        heartbeats=0,
        captures=[],
        clean_windows="NOT PERFORMED",
    )
    timer = None
    last_tick = started

    def observe(controller):
        nonlocal timer, last_tick
        splash = controller.splash
        evidence["artwork_sha256"] = hashlib.sha256(
            files("geopy_lepro").joinpath(ARTWORK).read_bytes()
        ).hexdigest()
        timer = QTimer(controller)
        timer.setInterval(10)

        def heartbeat():
            nonlocal last_tick
            now = time.monotonic()
            evidence.update(
                heartbeats=evidence["heartbeats"] + 1,
                maximum_event_gap_seconds=max(
                    evidence.get("maximum_event_gap_seconds", 0), now - last_tick
                ),
            )
            last_tick = now

        timer.timeout.connect(heartbeat)
        timer.start()
        for width, height in ((1440, 900), (1280, 720), (800, 600), (640, 360)):
            available = QRect(0, 0, width, height)
            splash.fit_to_available(available)
            name = f"splash-{width}x{height}.png"
            assert splash.grab().save(str(output / name))
            assert available.contains(splash.geometry())
            evidence["captures"].append(
                dict(
                    file=name,
                    width=splash.width(),
                    height=splash.height(),
                    dpr=splash.devicePixelRatioF(),
                )
            )
        splash.fit_to_available(splash.screen().availableGeometry())
        assert splash.grab().save(str(output / "splash-available.png"))
        last_tick = time.monotonic()  # Exclude diagnostic screenshot work from heartbeat gaps.
        controller.worker.stage.connect(lambda text: evidence["stages"].append(text))

        def ready():
            try:
                heartbeat()
                assert not splash.isVisible() and not splash.loading
                assert controller.window.isVisible()
                assert controller.window.grab().save(str(output / "main-window.png"))
                evidence.update(
                    status="passed",
                    handover_seconds=time.monotonic() - started,
                    main_title=controller.window.windowTitle(),
                    artificial_delay=False,
                )
            except Exception as exc:
                evidence.update(status="failed", error=str(exc))
            timer.stop()
            controller.window.close()
            QApplication.instance().quit()

        controller.ready.connect(ready)

    result = run_desktop(
        local_root=output / "local",
        observe=observe,
        noninteractive_failure=lambda detail: evidence.update(status="failed", error=detail),
    )
    (output / "startup-test.json").write_text(json.dumps(evidence, indent=2), encoding="utf-8")
    return result if result else (0 if evidence["status"] == "passed" else 1)
