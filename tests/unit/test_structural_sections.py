import copy
import math

import pytest

from geopy_lepro.application.structural.demo import synthetic_model
from geopy_lepro.engineering.foundationdesign_py.structural.sections import (
    response,
    solve,
    validate,
)


@pytest.mark.parametrize(
    "e,k,n,m",
    [
        (0.0005, 0.0, 7967.078969503715, 0.0),
        (0.002, 0.0, 15934.15793900743, 0.0),
        (0.0, 0.001, 1664.755044407846, 501.6177848394169),
        (0.0, -0.001, 1664.755044407846, -501.6177848394169),
        (-0.002, 0.0, -251.32741228718345, 0.0),
    ],
)
def test_independent_closed_forms(e, k, n, m):
    value = response(synthetic_model(), e, k)
    assert value["N_kN"] == pytest.approx(n, abs=1e-7, rel=1e-10)
    assert value["Mx_kNm"] == pytest.approx(m, abs=1e-7, rel=1e-10)


def test_action_match_and_refinement():
    value = synthetic_model()
    original = copy.deepcopy(value)
    result = solve(value)
    assert value == original
    assert result["status"] == "converged"
    assert result["overall_assessment"] == "incomplete"
    assert result["actions"][0]["response"]["epsilon0"] == pytest.approx(0.0005, abs=1e-9)
    value["settings"]["edge_subdivisions"] *= 2
    refined = solve(value)
    assert refined["strain_vertices"] == result["strain_vertices"]
    assert len(refined["locus"]) == 2 * (len(result["locus"]) - 1) + 1
    for old, new in zip(result["locus"][:-1], refined["locus"][::2][:-1], strict=True):
        assert old == new


def test_combined_linear_composite_stiffness_and_json():
    import json

    value = synthetic_model()
    area = math.pi * 0.01**2
    inertia = math.pi * 0.5**4 / 4
    # Closed-form linear composite rigidity, independently of segment integration.
    expected_m = 0.0002 * (
        20000000 * (inertia - 2 * area * 0.3**2 - 4 * math.pi * 0.01**4 / 4)
        + 200000000 * 2 * area * 0.3**2
    )
    q = response(value, 0.0005, 0.0002)
    assert q["N_kN"] == pytest.approx(7967.078969503715, abs=1e-7)
    assert q["Mx_kNm"] == pytest.approx(expected_m, abs=1e-7)
    value["actions"][0]["components"][0]["M"] = expected_m
    result = solve(value)
    assert result["status"] == "converged"
    assert result["actions"][0]["response"]["curvature_per_m"] == pytest.approx(0.0002, abs=1e-9)
    json.dumps(result, allow_nan=False)


def test_pure_bending_equilibrium_and_cancellation():
    value = synthetic_model()
    value["actions"][0]["components"][0].update(N=0.0, M=20.0)
    q = solve(value)
    assert q["status"] == "converged"
    assert abs(q["actions"][0]["residual_N_kN"]) <= value["settings"]["N_tolerance_kN"]
    assert abs(q["actions"][0]["residual_M_kNm"]) <= value["settings"]["M_tolerance_kNm"]
    with pytest.raises(RuntimeError, match="cancelled"):
        solve(value, lambda: True)


def test_unmatched_not_success_and_limits():
    value = synthetic_model()
    value["actions"][0]["components"][0]["N"] = 1e7
    result = solve(value)
    assert result["status"] == "unresolved"
    assert not result["actions"][0]["matched"]
    assert max(p["N_kN"] for p in result["locus"]) <= 15934.15793900743 + 1e-7


@pytest.mark.parametrize(
    "change",
    [
        lambda m: m["concrete"].pop("limit_strain"),
        lambda m: m["steel"].update(source=""),
        lambda m: m["bars"][1].update(x_m=0.3),
        lambda m: m["bars"][1].update(x_m=1.0),
        lambda m: m["settings"].update(edge_subdivisions=True),
        lambda m: m["actions"][0]["components"][0].update(M=None),
    ],
)
def test_invalid_models(change):
    value = synthetic_model()
    change(value)
    with pytest.raises((ValueError, KeyError)):
        validate(value)


def test_exact_segment_against_independent_quadrature():
    # Independent Gauss integration of b(y)*stress, with law boundaries split.
    import numpy as np

    m = synthetic_model()
    e0, k = 0.0003, 0.004
    nodes, weights = np.polynomial.legendre.leggauss(160)
    total = np.zeros(2)
    circles = [(0.5, 0.0, 1.0)] + [(b["diameter_m"] / 2, b["y_m"], -1.0) for b in m["bars"]]
    for r, cy, sign in circles:
        cuts = sorted(
            [cy - r, cy + r] + [y for y in ((0 - e0) / k, (0.001 - e0) / k) if cy - r < y < cy + r]
        )
        for lo, hi in zip(cuts[:-1], cuts[1:], strict=True):
            y = (lo + hi) / 2 + (hi - lo) / 2 * nodes
            area = 2 * np.sqrt(np.maximum(0.0, r * r - (y - cy) ** 2)) * (hi - lo) / 2 * weights
            stress = np.clip(20000000 * (e0 + k * y), 0.0, 20000.0)
            total += sign * np.array([sum(area * stress), sum(area * stress * y)])
    for b in m["bars"]:
        f = (
            math.pi
            * (b["diameter_m"] / 2) ** 2
            * max(-200000.0, min(200000.0, 200000000 * (e0 + k * b["y_m"])))
        )
        total += [f, f * b["y_m"]]
    actual = response(m, e0, k)
    assert actual["N_kN"] == pytest.approx(total[0], rel=1e-5)
    assert actual["Mx_kNm"] == pytest.approx(total[1], rel=1e-5)
