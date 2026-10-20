import copy
import math

import pytest

from geopy_lepro.application.settlement.demo import synthetic_model
from geopy_lepro.engineering.foundationdesign_py.settlement import solve


def linear(toe=True):
    m = synthetic_model()
    m["layers"] = [dict(m["layers"][0], top_m=0, bottom_m=4)]
    m["layers"][0]["curve"]["points"] = [[0, 0], [1, 0 if toe else 10000]]
    m["base"]["points"] = [[0, 0], [1, 100000 if toe else 0]]
    m["loads_kN"] = [0, 100]
    return m


def test_toe_only_independent_elastic_bar():
    m = linear()
    r = solve(m)
    assert r["status"] == "converged", r
    a = math.pi * m["diameter_m"] ** 2 / 4
    expected = 100 / (100000 * a) + 100 * 4 / (a * m["elastic_modulus_kPa"])
    s = r["steps"][-1]
    assert s["head_m"] == pytest.approx(expected, abs=1e-10)
    assert s["toe_kN"] == pytest.approx(100, abs=1e-6)
    for force, w0, w1, z0, z1 in zip(
        s["element_force_kN"],
        s["displacement_m"],
        s["displacement_m"][1:],
        r["depth_m"],
        r["depth_m"][1:],
        strict=False,
    ):
        assert w0 - w1 == pytest.approx(
            force * (z1 - z0) / (a * m["elastic_modulus_kPa"]), abs=1e-10
        )


def test_shaft_continuum_mesh_and_step_sensitivity():
    m = linear(False)
    a = math.pi * m["diameter_m"] ** 2 / 4
    ea = a * m["elastic_modulus_kPa"]
    lam = math.sqrt(math.pi * m["diameter_m"] * 10000 / ea)
    exact = 100 / (ea * lam * math.tanh(lam * 4))
    coarse = solve(m)
    m["settings"]["mesh_m"] = 0.05
    fine = solve(m)
    assert fine["status"] == "converged", fine
    assert fine["steps"][-1]["head_m"] == pytest.approx(exact, rel=0.002)
    assert fine["steps"][-1]["head_m"] == pytest.approx(coarse["steps"][-1]["head_m"], rel=0.002)
    m["loads_kN"] = [0, 20, 40, 60, 80, 100]
    assert solve(m)["steps"][-1]["head_m"] == pytest.approx(fine["steps"][-1]["head_m"], abs=1e-7)


def test_nonlinear_equilibrium_limits_and_cancel():
    m = synthetic_model()
    r = solve(m)
    assert r["status"] == "converged", r
    for s in r["steps"]:
        assert abs(s["equilibrium_error_kN"]) <= 1e-6 + 1e-9 * s["load_kN"]
        assert s["head_m"] >= s["toe_m"] >= 0
    assert solve(m, lambda: True)["status"] == "cancelled"
    m["loads_kN"] = [0, 1e8]
    assert solve(m)["status"] == "failed"


@pytest.mark.parametrize("change", ["units", "gap", "curve", "missing", "iterations"])
def test_invalid_inputs(change):
    m = copy.deepcopy(synthetic_model())
    if change == "units":
        m["units"]["length"] = "mm"
    if change == "gap":
        m["layers"][1]["top_m"] = 3
    if change == "curve":
        m["base"]["points"] = [[0, 0], [1, 2], [2, 1]]
    if change == "missing":
        del m["elastic_modulus_kPa"]
    if change == "iterations":
        m["settings"]["max_iterations"] = 0
    assert solve(m)["status"] == "failed"


def test_published_plateau_mechanics_comparator():
    m = linear()
    m.update(diameter_m=1.0, length_m=40, elastic_modulus_kPa=12320000 / (math.pi / 4))
    m["layers"] = [
        dict(m["layers"][0], top_m=0, bottom_m=20),
        dict(m["layers"][0], top_m=20, bottom_m=40),
    ]
    for layer, t in zip(m["layers"], [1.075, 1.625], strict=False):
        layer["curve"] = dict(layer["curve"], points=[[0, 0], [0.001, t]])
    m["base"]["points"] = [[0, 0], [0.03, 180 / (math.pi / 4)]]
    load = 90 + math.pi * 20 * (1.075 + 1.625)
    m["loads_kN"] = [0, load]
    r = solve(m)
    assert r["status"] == "converged", r
    assert load == pytest.approx(259.6, abs=0.2)
    assert r["steps"][-1]["head_m"] * 1000 == pytest.approx(15.600, abs=0.01)


def test_nonlinear_steps_caps_and_nonconvergence_diagnostics():
    m = synthetic_model()
    base = solve(m)
    assert base["status"] == "converged"
    m["loads_kN"] = list(range(0, 701, 50))
    fine = solve(m)
    assert fine["steps"][-1]["head_m"] == pytest.approx(base["steps"][-1]["head_m"], abs=1e-7)
    for step in fine["steps"]:
        assert abs(step["compatibility_error_m"]) <= 1e-10
        for t in step["shaft_transfer"]:
            assert t["stress_kPa"] <= t["limit_kPa"] + 1e-8
        assert (
            step["toe_kN"] <= math.pi * m["diameter_m"] ** 2 / 4 * m["base"]["points"][-1][1] + 1e-8
        )
    m["settings"]["max_iterations"] = 1
    failed = solve(m)
    assert failed["status"] == "failed" and failed["diagnostics"]
    assert failed["diagnostics"][-1]["history"]
