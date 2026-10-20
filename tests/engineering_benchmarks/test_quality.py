"""Predeclared Cartesian algebra identities and explicit unsupported conditions."""

import copy

import pytest

from geopy_lepro.engineering.pileqaqc_py.survey_deviations import inclination, reconcile


def point(role="design", **changes):
    data = dict(
        point_id=role,
        pile_id="SYN-P1",
        pile_uuid="UUID",
        role=role,
        point_kind="head",
        easting=100,
        northing=200,
        level=10,
        unit="m",
        crs="SYN local",
        horizontal_datum="SYN origin",
        vertical_datum="SYN bench",
        reference_level="cutoff",
        survey_date="2026-10-19",
        surveyor="SYN operator",
        uncertainty=0,
        source="SYN arithmetic",
        coordinate_type="projected_cartesian",
    )
    return dict(data, **changes)


def request():
    return dict(
        synthetic=True,
        design=point(),
        measured=point("surveyed", easting=100.03, northing=200.04, level=9.98),
        profile=dict(
            version="SYN-1",
            source="SYN explicit limit",
            applicability="SYN pile only",
            limits=dict(radial_m=0.04, absolute_level_m=0.03),
        ),
        profile_review="approved",
    )


def test_cartesian_three_four_five_and_units():
    q = request()
    r = reconcile(q)
    assert r["measurements"]["dE_m"] == pytest.approx(0.03, rel=0, abs=1e-9)
    assert r["measurements"]["dN_m"] == pytest.approx(0.04, rel=0, abs=1e-9)
    assert r["measurements"]["radial_m"] == pytest.approx(0.05, rel=0, abs=1e-9)
    assert r["measurements"]["dZ_m"] == pytest.approx(-0.02, rel=0, abs=1e-9)
    assert r["checks"][0]["outcome"] == "exceeds_review_required"
    assert r["engineering_disposition"] == "pending_accountable_review"
    q["measured"].update(easting=100030, northing=200040, level=9980, unit="mm")
    assert reconcile(q)["measurements"] == pytest.approx(r["measurements"], rel=0, abs=1e-9)
    q["design"].update(easting=0, northing=0, level=0, unit="ft")
    q["measured"].update(easting=3, northing=4, level=1, unit="ft")
    assert reconcile(q)["measurements"]["radial_m"] == pytest.approx(1.524, rel=0, abs=1e-9)


def test_explicit_shaft_measurements_and_head_only_unavailable():
    q = request()
    assert reconcile(q)["inclination"]["status"] == "unavailable"
    top = point("surveyed", point_kind="shaft", easting=0, northing=0, level=10)
    bottom = point("surveyed", point_kind="shaft", easting=0.03, northing=0.04, level=0)
    result = inclination(top, bottom, "SYN measured shaft centres", True)
    assert result["ratio"] == pytest.approx(0.005, rel=0, abs=1e-12)
    assert result["angle_degrees"] == pytest.approx(0.2864765102770745, rel=0, abs=1e-10)
    with pytest.raises(ValueError):
        inclination(point("surveyed"), bottom, "SYN", True)
    with pytest.raises(ValueError):
        inclination(top, dict(bottom, level=10), "SYN", True)


@pytest.mark.parametrize(
    "field,value",
    [
        ("crs", "other"),
        ("vertical_datum", "other"),
        ("horizontal_datum", "unresolved"),
        ("reference_level", "other"),
        ("unit", "degrees"),
        ("pile_uuid", "other"),
        ("survey_date", "19/10/26"),
        ("uncertainty", -1),
        ("coordinate_type", "geographic"),
        ("easting", float("nan")),
    ],
)
def test_mismatches_and_invalid_points_block_comparison(field, value):
    q = request()
    q["measured"][field] = value
    result = reconcile(q)
    assert result["status"] == "incomplete" and not result["measurements"]


def test_uncertainty_missing_profile_live_gate_and_unknown_inclination():
    q = request()
    q["profile"]["limits"]["radial_m"] = 0.05
    q["measured"]["uncertainty"] = 0.001
    assert reconcile(q)["checks"][0]["outcome"] == "inconclusive"
    q["profile_review"] = "draft"
    assert not reconcile(q)["checks"]
    q["synthetic"] = False
    assert reconcile(q)["status"] == "incomplete" and not reconcile(q)["measurements"]
    assert copy.deepcopy(q) == q
