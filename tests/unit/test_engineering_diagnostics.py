"""Deployment evidence only; these are not engineering benchmark tests."""

import json
import multiprocessing
import os
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import FrozenInstanceError
from pathlib import Path

import pytest

from geopy_lepro.engineering.contracts import NumericalProbeResult
from geopy_lepro.engineering.diagnostics import run_numerical_probe
from geopy_lepro.engineering.registry import supported_capabilities, unsupported_capabilities


def test_synthetic_probe_is_deterministic_and_json_serializable() -> None:
    result = run_numerical_probe()
    assert result["numpy_sum"] == 10.0
    assert result["scipy_solution"] == pytest.approx([2.0, 3.0], abs=1e-12)
    assert result["residual_max"] < 1e-12
    assert result["supports_geotechnical_design"] is False
    assert "SYNTHETIC" in result["label"]
    assert "NOT AN ENGINEERING RESULT" in result["label"]
    assert result["warnings"]
    assert json.loads(json.dumps(result, allow_nan=False)) == result
    assert run_numerical_probe() == result


def test_result_snapshot_is_frozen_and_returns_detached_json_values() -> None:
    result = NumericalProbeResult("test", "test", (1.0,), ((1.0,),), (1.0,), 1.0, (1.0,), 0.0)
    with pytest.raises(FrozenInstanceError):
        result.numpy_sum = 2.0
    exported = result.to_dict()
    exported["input_values"].append(2.0)
    assert result.input_values == (1.0,)
    with pytest.raises(ValueError, match="finite"):
        NumericalProbeResult("test", "test", (float("nan"),), ((1.0,),), (1.0,), 1.0, (1.0,), 0.0)


def test_bootstrap_does_not_enable_any_engineering_method() -> None:
    assert supported_capabilities() == ()
    assert unsupported_capabilities()
    assert all(isinstance(value, str) and value for value in unsupported_capabilities())


def test_probe_runs_in_fresh_headless_interpreter_without_qt() -> None:
    source_root = str(Path(__file__).resolve().parents[2] / "src")
    environment = os.environ.copy()
    environment["PYTHONPATH"] = os.pathsep.join(
        filter(None, [source_root, environment.get("PYTHONPATH")])
    )
    script = """
import json
import sys
from geopy_lepro.engineering.diagnostics import run_numerical_probe
result = run_numerical_probe()
for prefix in (
    "PySide6", "PySide2", "PyQt5", "PyQt6", "sqlalchemy", "sqlite3",
    "geopy_lepro.presentation", "geopy_lepro.infrastructure",
):
    assert not any(
        name == prefix or name.startswith(prefix + ".") for name in sys.modules
    ), prefix
print(json.dumps(result, allow_nan=False))
"""
    completed = subprocess.run(
        [sys.executable, "-c", script],
        env=environment,
        capture_output=True,
        text=True,
        check=True,
        timeout=60,
    )
    assert json.loads(completed.stdout)["numpy_sum"] == 10.0


def test_probe_can_cross_spawned_process_boundary() -> None:
    context = multiprocessing.get_context("spawn")
    with ProcessPoolExecutor(max_workers=1, mp_context=context) as executor:
        result = executor.submit(run_numerical_probe).result(timeout=60)
    assert result["numpy_sum"] == 10.0
    assert result["scipy_solution"] == pytest.approx([2.0, 3.0], abs=1e-12)
    assert result["supports_geotechnical_design"] is False
