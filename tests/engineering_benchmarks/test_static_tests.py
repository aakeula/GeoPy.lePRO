"""Predeclared static method identities, evidence controls and invalid windows."""

import copy
from datetime import datetime, timedelta
from types import SimpleNamespace

import pytest

from geopy_lepro.application.static_tests import demo
from geopy_lepro.engineering.piletest_py.static.interpretation import interpret
from geopy_lepro.engineering.piletest_py.static.processing import process


def request():
    return dict(
        synthetic=True,
        setup=demo.setup(
            SimpleNamespace(key="I", revision=1), SimpleNamespace(key="D", revision=1), "CAL"
        ),
        settings=demo.settings("T"),
        readings=demo.readings(),
        requirements=demo.requirements("T"),
    )


def points(loads, movements):
    origin = datetime.fromisoformat("2026-10-19T10:00:00+01:00")
    return [
        dict(
            id=str(i),
            load_kN=q,
            settlement_mm=s,
            timestamp=(origin + timedelta(minutes=i)).isoformat(),
            event="loading",
            branch="B",
        )
        for i, (q, s) in enumerate(zip(loads, movements, strict=True))
    ]


def config(method, rows):
    return dict(
        method=method,
        window_ids=[p["id"] for p in rows],
        source="SYN benchmark ledger",
        applicability_confirmed=True,
        applicability_notes="SYN arithmetic only; no engineering acceptance",
        quality=dict(
            minimum_r2=0.99,
            minimum_x_span=1e-8,
            minimum_positive_slope=1e-12,
            max_loo_relative_change=0.1,
            source="SYN numerical controls only",
        ),
        time_increment_tolerance_seconds=0.001,
    )


def test_gauge_processing_branches_creep_and_configured_checks():
    q = request()
    before = copy.deepcopy(q)
    r = process(q)
    assert q == before and r["execution_completeness"] == "complete_observations", r["findings"]
    assert r["observed"] == dict(
        maximum_applied_load_kN=150, maximum_movement_mm=31.5, residual_movement_mm=2
    )
    assert r["creep"][0]["rate_mm_per_min"] == pytest.approx(0.5, rel=0, abs=1e-10)
    assert r["creep"][0]["log_cycle_mm"] == pytest.approx(1.660964047443681, rel=0, abs=1e-8)
    assert r["acceptance_outcome"] == "within_configured_requirements_pending_review"
    assert r["engineering_acceptance"] == "pending_engineering_review"
    assert r["interpretations"][0]["load_kN"] == pytest.approx(90, rel=0, abs=1e-7)
    assert r["interpretations"][1]["load_kN"] == pytest.approx(30, rel=0, abs=1e-7)
    assert len(r["plots"]) == 6 and len(r["stage_plots"]["S2"]) == 4


def test_davisson_metric_customary_unit_profiles_and_not_reached():
    p = points([0, 50, 100, 150], [0, 10, 20, 30])
    c = config("davisson", p)
    c.update(
        diameter=0.6,
        axial_length=10,
        length_unit="m",
        area=0.2,
        area_unit="m2",
        modulus=500000,
        modulus_unit="kPa",
        stiffness_source="SYN EA100000",
        profile="fhwa_gec8_customary",
    )
    r = interpret(p, c)
    assert r["load_kN"] == pytest.approx(88.1, rel=0, abs=1e-7)
    assert r["settlement_mm"] == pytest.approx(17.62, rel=0, abs=1e-8)
    c.update(
        length_unit="in",
        diameter=0.6 / 0.0254,
        axial_length=10 / 0.0254,
        area_unit="in2",
        area=0.2 / 0.00064516,
        modulus_unit="ksi",
        modulus=500000 / 6894.757293168361,
    )
    assert interpret(p, c)["load_kN"] == pytest.approx(88.1, rel=0, abs=1e-7)
    c["profile"] = "fhwa2006_metric"
    assert interpret(p, c)["load_kN"] == pytest.approx(90, rel=0, abs=1e-7)
    r = interpret(points([0, 50, 100, 150], [0, 0.5, 1, 1.5]), c)
    assert r["outcome"] == "criterion_not_reached" and "load_kN" not in r


def test_chin_independent_hyperbola_and_quality_diagnostics():
    p = points([50, 200 / 3, 75, 80], [1, 2, 3, 4])
    c = config("chin_kondner", p)
    r = interpret(p, c)
    assert r["outcome"] == "extrapolated_estimate", r
    assert r["load_kN"] == pytest.approx(100, rel=0, abs=1e-7)
    assert r["regression"]["intercept"] == pytest.approx(0.01, rel=0, abs=1e-10)
    assert r["regression"]["slope"] == pytest.approx(0.01, rel=0, abs=1e-10)
    assert r["extrapolation_ratio"] == pytest.approx(1.25, rel=0, abs=1e-9)
    assert max(r["leave_one_out_kN"]) == pytest.approx(100, rel=0, abs=1e-7)
    broken = copy.deepcopy(p)
    broken[2]["timestamp"] = "2026-10-19T10:02:30+01:00"
    assert interpret(broken, c)["outcome"] == "inconclusive"
    broken = copy.deepcopy(p)
    broken[2]["branch"] = "other"
    assert "load_kN" not in interpret(broken, c)
    broken = copy.deepcopy(p)
    broken[0]["load_kN"] = 0
    assert "load_kN" not in interpret(broken, c)
    poor = points([50, 55, 75, 80], [1, 2, 3, 4])
    assert interpret(poor, c)["outcome"] == "inconclusive"


def test_de_beer_explicit_log_windows_and_parallel_failure():
    loads = [10, 20, 40, 50, 200, 300, 400, 800]
    p = points(loads, [q / 100 if i < 4 else q * q / 10000 for i, q in enumerate(loads)])
    c = config("de_beer", p[:4])
    c["second_window_ids"] = [p["id"] for p in p[4:]]
    r = interpret(p, c)
    assert r["outcome"] == "fitted_yield", r
    assert r["load_kN"] == pytest.approx(100, rel=0, abs=1e-7)
    assert r["regressions"][0]["slope"] == pytest.approx(1, rel=0, abs=1e-10)
    assert r["regressions"][1]["slope"] == pytest.approx(2, rel=0, abs=1e-10)
    assert interpret(points(loads, [q / 100 for q in loads]), c)["outcome"] == "inconclusive"


def test_diameter_criterion_no_universal_fraction_and_intersection():
    p = points([0, 100, 200], [0, 5, 15])
    c = config("diameter_fraction", p)
    c.update(diameter=1000, length_unit="mm", fraction=0.01)
    assert interpret(p, c)["load_kN"] == pytest.approx(150, rel=0, abs=1e-7)
    c["fraction"] = 1
    assert interpret(p, c)["outcome"] == "criterion_not_reached"
    c.pop("fraction")
    assert interpret(p, c)["outcome"] == "insufficient_data"


@pytest.mark.parametrize(
    "mutation",
    [
        lambda q: q.update(synthetic=False),
        lambda q: q["setup"].update(test_type="uplift"),
        lambda q: q["setup"]["instruments"][0].update(calibration_status="expired"),
        lambda q: q["setup"]["instruments"][1].update(valid_until="2025-01-01"),
        lambda q: q["readings"][2]["gauges"].update(G2=""),
        lambda q: q["readings"][2]["gauges"].update(G2=100),
        lambda q: q["readings"][2].update(reference="new unresolved reference"),
        lambda q: q["readings"][2].update(interruption="SYN interruption"),
        lambda q: q["readings"][2].update(timestamp=q["readings"][1]["timestamp"]),
        lambda q: q["readings"][2].update(timestamp="ambiguous"),
        lambda q: q["setup"]["schedule"][1].update(minimum_hold_seconds=121),
        lambda q: q["readings"][2].update(branch="B1", load=1),
        lambda q: q["settings"].update(gauge_disagreement_source=""),
        lambda q: q["settings"]["zero_adjustments"].pop("G1"),
    ],
)
def test_incomplete_inputs_never_become_capacity_or_acceptance(mutation):
    q = request()
    mutation(q)
    r = process(q)
    assert r["execution_completeness"] == "incomplete" and r["findings"]
    assert not any(i.get("load_kN") for i in r["interpretations"])
    assert r["engineering_acceptance"] == "pending_engineering_review"


def test_zeroes_units_missing_policy_and_exclusions_preserve_raw():
    q = request()
    q["setup"]["instruments"][2]["unit"] = "m"
    for row in q["readings"]:
        row["gauges"]["G2"] /= 1000
    q["readings"][2]["gauges"] = {"G1": 12, "G2": 0.014}
    q["settings"]["zero_adjustments"].update(
        G1=dict(value=2, unit="mm", source="SYN"), G2=dict(value=0.004, unit="m", source="SYN")
    )
    q["settings"]["gauge_disagreement_mm"] = 3
    r = process(q)
    assert r["processed"][2]["settlement_mm"] == 10
    assert q["readings"][2]["gauges"]["G2"] == 0.014
    q["readings"][2]["gauges"]["G2"] = ""
    q["settings"].update(missing_channel_policy="available_mean", minimum_channels=1)
    r = process(q)
    assert r["processed"][2]["settlement_mm"] == 10
    assert any("available-mean" in str(f) for f in r["findings"])
    q = request()
    q["settings"]["exclusions"] = {"R9": "SYN omit unloading zero; preserve original"}
    r = process(q)
    assert r["observed"]["residual_movement_mm"] is None
    assert r["excluded_readings"][0]["reading"]["id"] == "R9"


def test_stored_prediction_compatibility_is_reference_only():
    from geopy_lepro.engineering.piletest_py.static.comparison import compare_prediction

    setup = dict(
        design_uuid="D",
        design_key="design:input:D",
        design_revision=2,
        datum="SYN",
        diameter=600,
        length=10000,
        pile_head_level=10000,
        pile_toe_level=0,
        geometry_unit="mm",
    )
    prediction = dict(
        uuid="J",
        revision=3,
        freshness="current",
        review="draft",
        payload=dict(
            source_input_id="D",
            dependencies={"design:input:D": 2},
            scenario="SYN-ground",
            input=dict(design=dict(pile=dict(datum="SYN"))),
            result=dict(
                cases=[
                    dict(
                        candidate="C",
                        result=dict(
                            geometry=dict(
                                diameter_m=0.6, length_m=10, head_level_m=10, toe_level_m=0
                            ),
                            resistance=dict(total_kN=900),
                            methods={},
                        ),
                    )
                ]
            ),
        ),
    )
    result = compare_prediction(setup, prediction)
    assert result["status"] == "compatible_reference_only"
    assert "not implemented" in result["settlement_prediction"]
    prediction["freshness"] = "stale"
    assert compare_prediction(setup, prediction)["status"] == "stale_historical_reference_only"
    prediction["freshness"] = "current"
    setup["datum"] = "other"
    assert compare_prediction(setup, prediction)["status"] == "incompatible_or_missing_results"


@pytest.mark.parametrize(
    "change",
    [
        lambda s: s.pop("pile_toe_level"),
        lambda s: s.update(pile_toe_level=1),
        lambda s: s["instruments"][0].update(kind="unknown"),
    ],
)
def test_unresolved_levels_and_instrument_types_block_processing(change):
    q = request()
    change(q["setup"])
    result = process(q)
    assert result["execution_completeness"] == "incomplete"
    assert not any(m.get("load_kN") for m in result["interpretations"])
