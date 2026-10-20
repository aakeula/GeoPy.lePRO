"""Predeclared hand arithmetic, units, missingness and reference boundaries."""

import pytest

from geopy_lepro.application.monitoring.demo import point
from geopy_lepro.domain.monitoring import normalized, observation_valid, timestamp
from geopy_lepro.engineering.geomonitor_py.movements import crosses, process


@pytest.mark.parametrize(
    "value", ["03/10/26", "2026-10-01", "2026-10-01T00:00:00", "2026-10-01T00:00:00-00:00"]
)
def test_ambiguous_times_rejected(value):
    with pytest.raises(ValueError):
        timestamp(value)


def test_units_and_groundwater_sign():
    p = point("SYN", "A")
    assert normalized(1, "ft", p) == pytest.approx(normalized(304.8, "mm", p), abs=1e-12)
    assert normalized(9750, "mm", p) - normalized(10, "m", p) == pytest.approx(-0.25, abs=1e-12)
    with pytest.raises(ValueError):
        normalized("1,234", "mm", p)
    scalar = dict(
        p,
        quantity="scalar",
        unit="kPa",
        scalar_quantity="pore pressure",
        sign="positive_increasing",
    )
    with pytest.raises(ValueError):
        normalized(10, "MPa", scalar)
    assert normalized(0, "kPa", scalar) == 0


@pytest.mark.parametrize("inclusive,expected", [(True, True), (False, False)])
@pytest.mark.parametrize(
    "direction,value,limit",
    [("greater", 0.006, 0.006), ("less", -0.006, -0.006), ("absolute_greater", -0.006, 0.006)],
)
def test_threshold_boundary(inclusive, expected, direction, value, limit):
    assert crosses(value, dict(value=limit, direction=direction, inclusive=inclusive)) is expected


def test_blank_not_zero_and_series_reference():
    p = point("SYN", "A")
    d = dict(
        point_key="SYN-A",
        series_id=p["series_id"],
        timestamp="2026-10-01T00:00:00Z",
        unit="mm",
        observer="SYN",
        source="SYN",
        quality="missing",
        reference_datum=p["datum"],
        reading="",
    )
    assert observation_valid(d, p) is None
    assert observation_valid(dict(d, quality="good", reading=0), p) == 0
    for changes in (
        dict(unit="unknown"),
        dict(quality="good"),
        dict(series_id="replacement"),
        dict(reference_datum="other"),
    ):
        with pytest.raises(ValueError):
            observation_valid(dict(d, **changes), p)


def model():
    a, b = point("SYN", "A"), point("SYN", "B")
    baseline = dict(series_id=a["series_id"], timestamp="2026-10-01T00:00:00Z", value=0.1)
    return dict(
        as_of="2026-10-04T00:00:00Z",
        points={"A": dict(a, revision=1), "B": dict(b, revision=1)},
        baselines={"A": baseline, "B": dict(baseline, series_id=b["series_id"], value=0.02)},
        observations=[
            dict(
                key=k + str(i),
                revision=1,
                point_key=k,
                series_id=p["series_id"],
                timestamp=t,
                value=v,
                quality=q,
                unit="mm",
            )
            for k, p, i, t, v, q in [
                ("A", a, 1, "2026-10-03T00:00:00Z", 0.106, "good"),
                ("B", b, 1, "2026-10-03T00:00:01Z", 0.022, "good"),
            ]
        ],
        comparisons=[dict(a="A", b="B")],
        thresholds=[],
    )


def test_time_alignment_and_incompatible_references():
    m = model()
    result = process(m)
    assert not result["differences"]
    assert any("unaligned" in d for d in result["diagnostics"])
    assert result["threshold_status"] == "not configured"
    m["points"]["B"]["datum"] = "different"
    with pytest.raises(ValueError, match="compatible"):
        process(m)


def test_groundwater_kernel_retains_elevation_sign_and_explicit_interval():
    m = model()
    m["comparisons"] = []
    m["points"] = {"A": dict(m["points"]["A"], quantity="groundwater_level", sign="positive_up")}
    m["baselines"] = {"A": dict(m["baselines"]["A"], value=10)}
    template = m["observations"][0]
    m["observations"] = [
        dict(template, key="SYN-baseline", timestamp="2026-10-01T00:00:00Z", value=10),
        dict(template, key="SYN-lowered-water", value=9.75),
    ]
    rows = process(m)["rows"]
    assert rows[-1]["change"] == pytest.approx(-0.25, abs=1e-12)
    assert rows[-1]["rate"] == pytest.approx(-0.125, abs=1e-12)
    assert rows[-1]["interval_days"] == 2
    assert rows[-1]["sign"] == "positive_up"
