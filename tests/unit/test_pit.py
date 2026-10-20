"""Independent signal identities; no claim of field interpretation accuracy."""

import copy
import math

import numpy as np
import pytest

from geopy_lepro.application.pit import demo
from geopy_lepro.engineering.piletest_py.integrity.pulse_echo import (
    normalize,
    pipeline,
    reflectors,
    run,
)


def impact():
    metadata = demo.setup(
        type("Record", (), dict(key="construction:1", revision=1, payload={"pile_uuid": "SYN"}))(),
        "SYN-cal",
    )
    i = metadata["impacts"][0]
    i.update(
        time=[j * 0.1 for j in range(256)],
        value=[1.0 for j in range(256)],
        sample_index=list(range(256)),
    )
    return i, metadata["quality"]


def test_acceleration_trapezoid_linear_exact():
    i, q = impact()
    i.update(
        time_unit="s",
        signal_type="acceleration",
        signal_unit="m/s2",
        time=[j * 0.0001 for j in range(256)],
    )
    i["value"] = [2 + 3 * t for t in i["time"]]
    s = demo.profile("SYN")["per_impact"]["SYN-I1"]
    s.update(
        baseline={"method": "none"},
        integration=dict(method="trapezoid", initial_velocity_m_s=0.2),
        filter={"type": "none"},
        amplification={"enabled": False},
    )
    p = pipeline(i, s, q)
    assert p["unamplified_velocity_m_s"] == pytest.approx(
        [0.2 + 2 * t + 1.5 * t * t for t in i["time"]], abs=1e-12
    )
    j = copy.deepcopy(i)
    j["signal_unit"] = "g"
    j["value"] = [v / 9.80665 for v in i["value"]]
    assert pipeline(j, s, q)["unamplified_velocity_m_s"] == pytest.approx(
        p["unamplified_velocity_m_s"], rel=1e-12
    )


def test_filter_response_and_edges_independent_half_amplitude():
    i, q = impact()
    i.update(
        time_unit="s",
        signal_unit="m/s",
        time=[j * 0.0001 for j in range(10000)],
        value=[math.sin(2 * math.pi * 100 * j * 0.0001) for j in range(10000)],
        sample_index=list(range(10000)),
    )
    s = demo.profile("SYN")["per_impact"]["SYN-I1"]
    s.update(time_zero_sample=0, baseline={"method": "none"}, amplification={"enabled": False})
    s["filter"].update(cutoff_Hz=[100.0], pad_samples=300)
    p = pipeline(i, s, q)
    assert max(p["unamplified_velocity_m_s"][1000:-1000]) == pytest.approx(0.5, abs=0.01)
    assert any(f["code"] == "filter_boundary_uncertainty" for f in p["findings"])
    s["filter"]["cutoff_Hz"] = [5000.0]
    with pytest.raises(ValueError):
        pipeline(i, s, q)


def test_wave_speed_timezero_and_uncertainty():
    i, q = impact()
    s = demo.profile("SYN")["per_impact"]["SYN-I1"]
    p = pipeline(i, s, q)
    v = demo.interpretation()
    v["timing_uncertainty_s"] = 0
    r = reflectors([p], v)[0]
    assert (r["candidate_depth_m"], r["lower_m"], r["upper_m"]) == pytest.approx(
        (10, 9, 11), abs=1e-10
    )
    s["time_zero_sample"] = 30
    assert reflectors([pipeline(i, s, q)], v)[0]["candidate_depth_m"] == pytest.approx(8, abs=1e-10)


@pytest.mark.parametrize("problem", ["nonuniform", "duplicate", "missing", "reverse", "unit"])
def test_malformed_samples(problem):
    i, q = impact()
    if problem == "nonuniform":
        i["time"][5] += 0.02
    if problem == "duplicate":
        i["sample_index"][5] = 4
    if problem == "missing":
        i["value"][4] = None
    if problem == "reverse":
        i["time"].reverse()
    if problem == "unit":
        i["signal_unit"] = "unknown"
    with pytest.raises((ValueError, KeyError)):
        normalize(i, q)


def test_clipped_short_noise_explicit_exclusions_and_reproducibility():
    i, q = impact()
    i["value"][20] = 1000.0
    q["minimum_duration_s"] = 1.0
    p = demo.profile("SYN")
    p["selected_impacts"] = ["SYN-I1"]
    p["exclusions"] = {}
    req = dict(impacts=[i], profile=p, quality=q, interpretation=demo.interpretation())
    req["interpretation"]["unobservable_intervals"] = req["interpretation"][
        "unobservable_intervals"
    ][:1]
    a = run(req)
    b = run(req)
    assert a == b and a["status"] == "processed"
    flags = a["impacts"][0]["findings"]
    assert {f["code"] for f in flags} >= {"clipping_or_saturation", "record_too_short"}
    assert run(req, lambda: True)["status"] == "cancelled"
    req["profile"]["selected_impacts"] = []
    assert run(req)["status"] == "failed"


def test_baseline_polarity_no_speed_and_record_coverage():
    from geopy_lepro.engineering.piletest_py.integrity.pulse_echo import baseline_correct

    t = np.arange(100) * 0.001
    x = 2 + 3 * t
    corrected, coeff, _ = baseline_correct(t, x, dict(method="linear", window=[0, 30]), 40)
    assert np.max(np.abs(corrected)) < 1e-10
    assert coeff == pytest.approx([2, 3], abs=1e-10)
    i, q = impact()
    s = demo.profile("SYN")["per_impact"]["SYN-I1"]
    a = pipeline(i, s, q)
    j = copy.deepcopy(i)
    j["positive_direction"] = "up"
    assert pipeline(j, s, q)["raw_si"] == pytest.approx([-v for v in a["raw_si"]], abs=1e-12)
    profile = demo.profile("SYN")
    profile.update(selected_impacts=["SYN-I1"], exclusions={})
    interpretation = demo.interpretation()
    interpretation["unobservable_intervals"] = interpretation["unobservable_intervals"][:1]
    req = dict(
        impacts=[i],
        profile=profile,
        quality=q,
        interpretation=interpretation,
        geometry_length_m=100.0,
    )
    response = run(req)
    assert any(
        f["code"] == "known_geometry_return_outside_record"
        for f in response["impacts"][0]["findings"]
    )
    interpretation.update(wave_speed=None, reflections=[])
    no_speed = run(req)
    assert no_speed["status"] == "processed" and "estimated_depth_m" not in no_speed["impacts"][0]


def test_null_exclusion_reason_is_not_an_intentional_exclusion():
    i, q = impact()
    profile = demo.profile("SYN")
    j = copy.deepcopy(i)
    j["id"] = "SYN-I2"
    profile.update(selected_impacts=["SYN-I1"], exclusions={"SYN-I2": None})
    assert (
        run(dict(impacts=[i, j], profile=profile, quality=q, interpretation=demo.interpretation()))[
            "status"
        ]
        == "failed"
    )


def test_explicit_counts_scaling_preserves_raw_values():
    i, q = impact()
    i.update(raw_unit="counts", signal_unit="m/s", scale=0.002, value=[2.0] * 256)
    original = list(i["value"])
    _, scaled, _ = normalize(i, q)
    assert scaled.tolist() == pytest.approx([0.004] * 256, abs=1e-12)
    assert i["value"] == original
