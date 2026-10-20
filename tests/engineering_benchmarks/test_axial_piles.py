"""Predeclared arithmetic/reference benchmarks, not implementation-derived expected values."""

import json
import subprocess
import sys
from types import SimpleNamespace

import pytest

from geopy_lepro.application.designs.demo import coefficient, synthetic_design, synthetic_pile_model
from geopy_lepro.application.investigation.demo import synthetic_water
from geopy_lepro.engineering.foundationdesign_py.axial import comparison_requests, run_axial


def request(kind="mixed"):
    model = synthetic_pile_model({"model_evidence": "entity:soil_intervals:syn-i01"})
    water = synthetic_water("ground:model:fixture")
    if kind != "mixed":
        model["layers"] = [model["layers"][0 if kind == "clay" else 1]]
        layer = model["layers"][0]
        layer.update(top=0, bottom=8)
        if kind == "sand":
            for p in layer["parameters"]:
                if p.get("stress_role") in {"gamma_moist", "gamma_sat"}:
                    p["value"] = 20
            water["depth"] = 0
    design = (
        synthetic_design(
            SimpleNamespace(key="ground:model:fixture", payload=model),
            SimpleNamespace(key="ground:water:fixture"),
        )
        if kind == "mixed"
        else None
    )
    if design is None:
        # Supply the explicit uniform benchmark configuration.
        template_model = synthetic_pile_model({"model_evidence": "entity:soil_intervals:syn-i01"})
        design = synthetic_design(
            SimpleNamespace(key="ground:model:fixture", payload=template_model),
            SimpleNamespace(key="ground:water:fixture"),
        )
        layer = model["layers"][0]
        name = "su" if kind == "clay" else "N60"
        config = dict(
            coefficient(0.5 if kind == "clay" else 0.25, 100),
            layer_id=layer["id"],
            soil_type=kind,
            method="alpha-explicit-v1" if kind == "clay" else "beta-explicit-v1",
            parameter_id=next(p["id"] for p in layer["parameters"] if p["name"] == name),
        )
        design["layer_methods"] = [config]
        design["pile"].update(diameter=1, length=4, toe_level=6)
        if kind == "clay":
            design["base"] = dict(
                coefficient(9, 1000),
                method="base-clay-nc-explicit-v1",
                uniform_bearing_zone_confirmed=True,
                zone_assumptions="SYNTHETIC uniform clay0-8m, explicit Nc9 arithmetic only",
            )
    return {
        "design": design,
        "ground_model": model,
        "water": water,
        "review_state": "approved",
        "freshness": "current",
        "verification_context": "synthetic",
    }


def test_uniform_clay_independent_pi_identity():
    r = run_axial(request("clay"))
    assert r["status"] == "succeeded", r["diagnostics"]
    assert r["resistance"]["shaft_unfactored_kN"] == pytest.approx(
        314.1592653589793, rel=0, abs=1e-7
    )
    assert r["resistance"]["base_unfactored_kN"] == pytest.approx(
        353.4291735288517, rel=0, abs=1e-7
    )
    assert r["resistance"]["total_unfactored_kN"] == pytest.approx(
        667.5884388878311, rel=0, abs=1e-7
    )
    assert r["overall_assessment"] == "incomplete" and r["formal_verification"] == "blocked"
    assert r["serviceability"] == "Settlement assessment not implemented"


def test_uniform_sand_and_exact_cap_crossing():
    req = request("sand")
    result = run_axial(req)
    assert result["status"] == "succeeded", result["diagnostics"]
    assert result["resistance"]["shaft_unfactored_kN"] == pytest.approx(
        62.83185307179586, rel=0, abs=1e-7
    )
    assert result["resistance"]["base_unfactored_kN"] == pytest.approx(
        902.5216191875988, rel=0, abs=1e-7
    )
    req["design"]["layer_methods"][0]["limit"] = 5
    capped = run_axial(req)
    assert capped["resistance"]["shaft_unfactored_kN"] == pytest.approx(
        47.1238898038469, rel=0, abs=1e-7
    )
    assert any(s["cap_crossing_split"] for s in capped["segments"])


def test_mixed_boundary_and_partial_penetration():
    req = request()
    result = run_axial(req)
    assert result["resistance"]["shaft_unfactored_kN"] == pytest.approx(
        109.17034471224532, rel=0, abs=1e-7
    )
    assert result["resistance"]["base_unfactored_kN"] == pytest.approx(
        225.6304047968997, rel=0, abs=1e-7
    )
    candidates = comparison_requests(req, {"diameters": [0.5], "toe_depths": [2, 3, 4]})
    boundary = run_axial(candidates[0][1])
    assert boundary["status"] == "succeeded", boundary["diagnostics"]
    assert boundary["base"]["soil"] == "sand"  # soil immediately below boundary
    assert len(candidates) == 3
    req["design"]["pile"]["diameter"] = 0.75
    insufficient = run_axial(req)
    assert insufficient["status"] == "incomplete" and not insufficient["resistance"]


def test_exclusions_are_traced_and_not_silently_dropped():
    req = request("clay")
    req["design"]["construction"].update(top_exclusion=1, toe_exclusion=0.5)
    result = run_axial(req)
    assert result["resistance"]["shaft_unfactored_kN"] == pytest.approx(
        196.3495408493621, rel=0, abs=1e-7
    )
    assert sum(s["height_m"] for s in result["segments"]) == 4
    assert len([s for s in result["segments"] if s["excluded"]]) == 2


def test_independent_characteristic_inputs_and_governing_factor_arithmetic():
    result = run_axial(request())
    f = result["factor_arithmetic"]
    assert f["characteristic_shaft_kN"] == 300 and f["characteristic_base_kN"] == 200
    assert f["design_resistance_kN"] == 300
    assert [c["demand_kN"] for c in f["cases"]] == [215, 315]
    assert f["governing"]["ratio"] == pytest.approx(1.05, rel=0, abs=1e-10)
    assert f["formal_verification"] == "blocked"


@pytest.mark.parametrize(
    "mutation",
    [
        "length",
        "unit",
        "unapproved",
        "stale",
        "missing_parameter",
        "soil",
        "coefficient",
        "range",
        "limit",
        "water",
        "reference",
        "action",
        "construction",
        "n60",
        "base_coefficient",
        "base_cap",
        "zone",
    ],
)
def test_invalid_inputs_have_no_resistance(mutation):
    req = request()
    d = req["design"]
    if mutation == "length":
        d["pile"]["length"] = 10
    elif mutation == "unit":
        d["length_unit"] = "inches"
    elif mutation == "unapproved":
        req["review_state"] = "draft"
    elif mutation == "stale":
        req["freshness"] = "stale"
    elif mutation == "missing_parameter":
        d["layer_methods"][0]["parameter_id"] = "missing"
    elif mutation == "soil":
        d["layer_methods"][0]["soil_type"] = "rock"
    elif mutation == "coefficient":
        d["layer_methods"][0]["coefficient"] = ""
    elif mutation == "range":
        d["layer_methods"][0]["diameter_min"] = 1
    elif mutation == "limit":
        d["layer_methods"][0]["limit_unit"] = "unknown"
    elif mutation == "water":
        req["water"]["model"] = "artesian"
    elif mutation == "reference":
        d["pile"]["vertical_datum"] = "other"
    elif mutation == "action":
        d["actions"][0]["permanent"] = -1
    elif mutation == "construction":
        d["construction"]["condition"] = "permanent_casing"
    elif mutation == "n60":
        next(p for p in req["ground_model"]["layers"][1]["parameters"] if p["name"] == "N60")[
            "value"
        ] = 51
    elif mutation == "base_coefficient":
        d["base"]["coefficient"] = 0.5
    elif mutation == "base_cap":
        d["base"]["limit"] = 31
    elif mutation == "zone":
        d["base"]["uniform_bearing_zone_confirmed"] = False
    r = run_axial(req)
    assert r["status"] == "incomplete", mutation
    assert not r["resistance"] and not r["segments"]


def test_units_and_missing_characteristic_basis():
    req = request("clay")
    reference = run_axial(req)["resistance"]
    req["design"]["length_unit"] = "mm"
    for field in ("diameter", "length", "head_level", "toe_level"):
        req["design"]["pile"][field] *= 1000
    for config in [*req["design"]["layer_methods"], req["design"]["base"]]:
        for field in ("diameter_min", "diameter_max", "depth_min", "depth_max"):
            config[field] *= 1000
    req["design"]["actions"][0].update(permanent=100000, variable=50000, other=20000, unit="N")
    for layer in req["ground_model"]["layers"]:
        for p in layer["parameters"]:
            if p["name"] == "su":
                p.update(value=0.05, unit="MPa")
    req["design"].pop("factor_profile")
    result = run_axial(req)
    assert result["resistance"] == pytest.approx(reference, rel=0, abs=1e-7)
    assert result["factor_arithmetic"]["design_resistance_kN"] is None


def test_headless_and_roundtrippable():
    req = request()
    assert json.loads(json.dumps(run_axial(req)))["status"] == "succeeded"
    code = """
from geopy_lepro.engineering.foundationdesign_py.axial import run_axial
import sys
assert run_axial({})["status"]=="incomplete"
for prefix in ("PySide6","sqlite3","matplotlib","reportlab","geopy_lepro.infrastructure"):
    assert not any(n.startswith(prefix) for n in sys.modules)
"""

    subprocess.run([sys.executable, "-c", code], check=True, capture_output=True, text=True)


def test_published_clay_base_unit_value_and_documented_rounding():
    req = request("clay")
    req["design"]["length_unit"] = "ft"
    req["ground_model"]["length_unit"] = "ft"
    req["ground_model"]["layers"][0]["bottom"] = 80
    req["water"].update(length_unit="ft", reference_ground_elevation=10, depth=0)
    req["design"]["pile"].update(diameter=5, length=60, head_level=10, toe_level=-50)
    for item in req["ground_model"]["layers"][0]["parameters"]:
        if item["name"] == "su":
            item.update(value=2571, unit="psf")
    for config in [*req["design"]["layer_methods"], req["design"]["base"]]:
        config.update(diameter_max=10, depth_max=100)
    req["design"]["base"].update(limit=100000, limit_unit="psf")
    result = run_axial(req)
    assert result["status"] == "succeeded", result["diagnostics"]
    assert result["base"]["q_kPa"] == pytest.approx(1107.901312545991, rel=0, abs=1e-8)
    assert result["base"]["base_kN"] == pytest.approx(2020.974772208357, rel=0, abs=1e-7)
    # Published final total uses rounded23.1ksf; tolerance1kip is explicitly separate.
    assert result["base"]["base_kN"] == pytest.approx(
        453.6 * 4.4482216152605, rel=0, abs=4.4482216152605
    )


def test_mixed_bearing_zone_and_wrong_spt_basis_are_unavailable():
    req = request()
    req["design"]["pile"].update(length=1.8, toe_level=8.2)
    assert "Mixed bearing zone" in "; ".join(run_axial(req)["diagnostics"])
    req = request()
    next(p for p in req["ground_model"]["layers"][1]["parameters"] if p["name"] == "N60")[
        "name"
    ] = "N1_60"
    assert run_axial(req)["resistance"] == {}


def test_formal_profile_metadata_cannot_spoof_enablement_or_mix_asd():
    from geopy_lepro.engineering.registry import accepted_code_profiles

    req = request()
    req["design"]["basis"].update(
        standard_edition="Typed edition",
        annex="Typed annex",
        clauses="Typed clauses",
        reviewer="Typed name",
        review_evidence="Typed evidence",
    )
    assert run_axial(req)["formal_verification"] == "blocked" and accepted_code_profiles() == ()
    req["design"]["factor_profile"]["framework"] = "ASD_safety_factor"
    result = run_axial(req)
    assert result["status"] == "succeeded"  # transparent unfactored estimate remains available
    assert result["factor_arithmetic"]["status"] == "incomplete"
    assert result["factor_arithmetic"]["design_resistance_kN"] is None


def test_duplicate_comparison_values_require_resolution_and_force_conversions():
    with pytest.raises(ValueError, match="Duplicate"):
        comparison_requests(request(), {"diameters": ["0.5", ".50"], "toe_depths": [4]})
    req = request()
    req["design"]["actions"][0].update(permanent=1, variable=0, other=0, unit="kip")
    result = run_axial(req)
    assert result["actions"][0]["permanent"] == pytest.approx(4.4482216152605, rel=0, abs=1e-10)
