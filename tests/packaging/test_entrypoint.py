"""Fast startup/import checks; frozen CLI self-test is a separate build proof."""

import json
import os
import subprocess
import sys
from pathlib import Path
from types import ModuleType

import pytest


def test_fresh_entrypoint_import_creates_no_gui_or_worker(tmp_path) -> None:
    source_root = str(Path(__file__).resolve().parents[2] / "src")
    environment = os.environ.copy()
    environment["PYTHONPATH"] = os.pathsep.join(
        filter(None, [source_root, environment.get("PYTHONPATH")])
    )
    script = """
import json
import multiprocessing
import pathlib
import sys
sys.argv = ["import-verification", "--not-a-bootstrap-option"]
before = set(pathlib.Path.cwd().iterdir())
import geopy_lepro
import geopy_lepro.__main__
import geopy_lepro.bootstrap
import geopy_lepro.desktop_startup
for prefix in ("PySide6", "PySide2", "PyQt5", "PyQt6", "numpy", "scipy", "reportlab"):
    assert not any(
        name == prefix or name.startswith(prefix + ".") for name in sys.modules
    ), prefix
assert not multiprocessing.active_children()
assert set(pathlib.Path.cwd().iterdir()) == before
assert callable(geopy_lepro.__main__.main)
print(json.dumps({"product": geopy_lepro.PRODUCT_NAME, "import_side_effects": False}))
"""
    completed = subprocess.run(
        [sys.executable, "-B", "-c", script],
        cwd=tmp_path,
        env=environment,
        capture_output=True,
        text=True,
        check=True,
        timeout=30,
    )
    assert json.loads(completed.stdout) == {"product": "GeoPy.lePRO", "import_side_effects": False}
    assert not list(tmp_path.iterdir())


def test_entrypoint_runs_freeze_support_before_bootstrap(monkeypatch) -> None:
    from geopy_lepro import __main__ as entrypoint

    events = []
    bootstrap = ModuleType("geopy_lepro.bootstrap")

    def bootstrap_main():
        events.append("bootstrap")
        return 7

    bootstrap.main = bootstrap_main
    monkeypatch.setattr(entrypoint, "freeze_support", lambda: events.append("freeze_support"))
    monkeypatch.setitem(sys.modules, "geopy_lepro.bootstrap", bootstrap)
    assert entrypoint.main() == 7
    assert events == ["freeze_support", "bootstrap"]


@pytest.mark.parametrize(
    "flag,module,function",
    [
        ("self", "bootstrap", "run_self_test"),
        ("shell", "bootstrap", "run_shell_test"),
        ("storage", "bootstrap", "run_storage_test"),
        ("import", "bootstrap", "run_import_test"),
        ("investigation", "investigation_proof", "run"),
        ("quality", "quality_proof", "run"),
        ("static", "static_test_proof", "run"),
        ("construction", "construction_proof", "run"),
        ("pile", "pile_proof", "run"),
        ("validation", "validation_proof", "run"),
        ("pit", "pit_proof", "run"),
        ("group", "group_proof", "run"),
        ("structural", "structural_proof", "run"),
        ("settlement", "settlement_proof", "run"),
        ("release", "release_proof", "run"),
        ("monitoring", "monitoring_proof", "run"),
    ],
)
def test_existing_diagnostics_never_enter_desktop_startup(
    monkeypatch, tmp_path, flag, module, function
):
    from geopy_lepro import bootstrap, desktop_startup

    monkeypatch.setattr(desktop_startup, "run_desktop", lambda: pytest.fail("Unwanted splash"))
    if module == "bootstrap":
        monkeypatch.setattr(bootstrap, function, lambda output: 17)
    else:
        proof = ModuleType(f"geopy_lepro.{module}")
        setattr(proof, function, lambda output: 17)
        monkeypatch.setitem(sys.modules, proof.__name__, proof)
    monkeypatch.setattr(sys, "argv", ["geopy_lepro", f"--{flag}-test", str(tmp_path)])
    assert bootstrap.main() == 17
