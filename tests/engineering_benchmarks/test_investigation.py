"""Expected values declared in the preimplementation benchmark ledger, not solver mirrors."""

import copy
import json
import subprocess
import sys

import pytest

from geopy_lepro.engineering.geoprobe_py.spt import correct_spt
from geopy_lepro.engineering.geoprobe_py.stress_profiles import stress_profile


def spt():
    return {
        "drive_convention": "3x150mm",
        "energy_value": 80,
        "energy_unit": "percent",
        "energy_source": "Published FHWA GEC6 p.33 example (synthetic drive decomposition)",
        "increments": [
            {
                "increment": i,
                "penetration": 0.15,
                "length_unit": "m",
                "blows": b,
                "status": "measured",
            }
            for i, b in enumerate([5, 14, 16], 1)
        ],
        "factors": {
            name: {
                "value": 1,
                "source": "Explicit unity in published example",
                "assumption": "Synthetic decomposition, no automatic factor choice",
            }
            for name in ("CB", "CR", "CS")
        },
    }


def stress():
    return {
        "review_state": "approved",
        "freshness": "current",
        "vertical_datum": "Synthetic datum",
        "ground_elevation": 10,
        "length_unit": "m",
        "depths": [0, 1, 2, 5],
        "water": {
            "model": "hydrostatic",
            "depth": 1,
            "length_unit": "m",
            "unit_weight": 10,
            "unit_weight_unit": "kN/m3",
            "vertical_datum": "Synthetic datum",
            "reference_ground_elevation": 10,
            "source": "Synthetic hand balance B5",
            "assumption": "Single no-flow table; no capillarity/perched/artesian conditions",
        },
        "layers": [
            {
                "id": "L1",
                "top": 0,
                "bottom": 2,
                "gamma_moist": 18,
                "gamma_sat": 20,
                "unit_weight_unit": "kN/m3",
                "source": "Synthetic benchmark B5",
            },
            {
                "id": "L2",
                "top": 2,
                "bottom": 5,
                "gamma_moist": 19,
                "gamma_sat": 21,
                "unit_weight_unit": "kN/m3",
                "source": "Synthetic benchmark B5",
            },
        ],
    }


def test_published_spt_benchmark_percent_fraction_and_independent_factor_balance():
    request = spt()
    saved = copy.deepcopy(request)
    assert correct_spt(request)["n60"] == pytest.approx(40, abs=1e-9)
    request.update(energy_value=0.8, energy_unit="fraction")
    assert correct_spt(request)["n60"] == pytest.approx(40, abs=1e-9)
    assert saved["increments"] == request["increments"]
    request.update(energy_value=75, energy_unit="percent")
    for name, value in zip(("CB", "CR", "CS"), (1.1, 0.8, 1.2), strict=True):
        request["factors"][name]["value"] = value
    result = correct_spt(request)
    assert result["n60"] == pytest.approx(39.6, abs=1e-9)
    assert result["raw_n"] == 30
    assert json.loads(json.dumps(result, allow_nan=False))["raw"] == request


@pytest.mark.parametrize("mutation", ["refusal", "partial", "missing", "factor", "energy", "unit"])
def test_incomplete_inputs_never_invent_results(mutation):
    request = spt()
    if mutation == "refusal":
        request["increments"][2]["status"] = "refusal"
    elif mutation == "partial":
        request["increments"][2]["penetration"] = 0.1
    elif mutation == "missing":
        request["increments"].pop()
    elif mutation == "factor":
        del request["factors"]["CB"]
    elif mutation == "energy":
        request["energy_value"] = 80
        request["energy_unit"] = "fraction"
    else:
        request["energy_unit"] = "ambiguous"
    result = correct_spt(request)
    assert result["status"] == "incomplete"
    assert result["n60"] is None and result["n1_60"] is None
    assert result["diagnostics"]


def test_overburden_explicit_bounds_and_sand_only():
    request = spt()
    config = {
        "method": "spt-cn-sand-sqrt-v1",
        "soil_type": "sand",
        "pressure_unit": "kPa",
        "reference_pressure": 100,
        "effective_stress": 25,
        "stress_min": 10,
        "stress_max": 400,
        "cap": 1.7,
        "source": "Synthetic benchmark B3; cap/range not standard factors",
        "assumptions": "Sand only; example applicability explicitly chosen",
    }
    request["overburden"] = config
    assert correct_spt(request)["n1_60"] == pytest.approx(68, abs=1e-9)
    config["effective_stress"] = 100
    assert correct_spt(request)["n1_60"] == pytest.approx(40, abs=1e-9)
    config["effective_stress"] = 400
    assert correct_spt(request)["n1_60"] == pytest.approx(20, abs=1e-9)
    config["effective_stress"] = 0
    result = correct_spt(request)
    assert (
        result["n60"] == pytest.approx(40, abs=1e-9)
        and result["n1_60"] is None
        and result["status"] == "incomplete"
    )
    config.update(effective_stress=100, soil_type="clay")
    assert correct_spt(request)["n1_60"] is None


def test_published_fhwa_stress_benchmark_with_independent_imperial_conversion():
    request = stress()
    request.update(length_unit="ft", ground_elevation=0, depths=[0, 10, 20])
    request["water"].update(
        depth=10,
        length_unit="ft",
        reference_ground_elevation=0,
        unit_weight=62.4,
        unit_weight_unit="pcf",
    )
    request["layers"] = [
        {
            "id": "Published",
            "top": 0,
            "bottom": 20,
            "gamma_moist": 110,
            "gamma_sat": 110,
            "unit_weight_unit": "pcf",
            "source": "FHWA NHI-06-088 Example 2-1",
        }
    ]
    result = stress_profile(request)
    assert result["status"] == "succeeded"
    last = result["rows"][-1]
    assert last["total_kPa"] == pytest.approx(105.33656975673885, abs=1e-8)
    assert last["pore_kPa"] == pytest.approx(29.877281603729564, abs=1e-8)
    assert last["effective_kPa"] == pytest.approx(75.45928815300928, abs=1e-8)
    assert last["depth_m"] == pytest.approx(6.096, abs=1e-10)


@pytest.mark.parametrize(
    "water_depth,expected",
    [(1, (101, 40, 61)), (0, (103, 50, 53)), (10, (93, 0, 93)), (2, (99, 30, 69))],
)
def test_piecewise_independent_balance_and_water_boundaries(water_depth, expected):
    request = stress()
    request["water"]["depth"] = water_depth
    result = stress_profile(request)
    assert result["status"] == "succeeded"
    row = result["rows"][-1]
    assert [row["total_kPa"], row["pore_kPa"], row["effective_kPa"]] == pytest.approx(
        expected, abs=1e-8
    )
    assert len({r["depth_m"] for r in result["rows"]}) == len(result["rows"])


@pytest.mark.parametrize(
    "mutation",
    [
        "overlap",
        "gap",
        "missing",
        "perched",
        "artesian",
        "datum",
        "reference",
        "draft",
        "stale",
        "outside",
    ],
)
def test_invalid_stress_models_return_diagnostics_without_partial_values(mutation):
    request = stress()
    if mutation == "overlap":
        request["layers"][1]["top"] = 1
    if mutation == "gap":
        request["layers"][1]["top"] = 3
    if mutation == "missing":
        request["layers"][1]["gamma_sat"] = None
    if mutation in {"perched", "artesian"}:
        request["water"]["model"] = mutation
    if mutation == "datum":
        request["water"]["vertical_datum"] = "Different datum"
    if mutation == "reference":
        request["water"]["reference_ground_elevation"] = 11
    if mutation == "draft":
        request["review_state"] = "draft"
    if mutation == "stale":
        request["freshness"] = "stale"
    if mutation == "outside":
        request["depths"] = [6]
    result = stress_profile(request)
    assert result["status"] == "incomplete" and not result["rows"] and result["diagnostics"]


def test_kernels_run_in_clean_headless_process_without_external_adapters():
    script = """import sys
from geopy_lepro.engineering.geoprobe_py.spt import correct_spt
from geopy_lepro.engineering.geoprobe_py.stress_profiles import stress_profile
assert correct_spt({})['status']=='incomplete'
assert stress_profile({})['status']=='incomplete'
prefixes=['PySide6','sqlite3','matplotlib','reportlab',
          'geopy_lepro.infrastructure','geopy_lepro.presentation']
for prefix in prefixes:
 assert not any(n==prefix or n.startswith(prefix+'.') for n in sys.modules), prefix
"""
    subprocess.run([sys.executable, "-c", script], check=True, timeout=30)


def test_raw_energy_equivalence_requires_no_false_override():
    request = spt()
    request.update(energy_value=0.8, energy_unit="fraction")
    for row in request["increments"]:
        row.update(energy_value=80, energy_unit="percent")
    assert correct_spt(request)["n60"] == pytest.approx(40, abs=1e-9)
    request["increments"][0]["energy_value"] = 75
    result = correct_spt(request)
    assert result["raw_n"] == 30 and result["n60"] is None
    request["energy_override_reason"] = "Explicit synthetic alternative calibration"
    assert correct_spt(request)["n60"] == pytest.approx(40, abs=1e-9)
