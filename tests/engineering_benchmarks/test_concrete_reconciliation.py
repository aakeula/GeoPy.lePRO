"""Predeclared Decimal identities and bounded quantity applicability."""

import copy
import json
import subprocess
import sys

import pytest

from geopy_lepro.application.construction.demo import configuration, ticket
from geopy_lepro.domain.construction import ticket_ledger
from geopy_lepro.engineering.pilebuild_py.concrete_reconciliation import reconcile


def request():
    g = configuration()
    g.update(
        diameter=1, toe_level=0, cutoff_level=9, placement_top_level=10, datum="SYN datum", unit="m"
    )
    return dict(
        synthetic=True, pile_uuid="P1", geometry=g, tickets=[ticket("P1")], tickets_complete=True
    )


def test_independent_volume_and_deduction_identities():
    r = reconcile(request())
    assert r["comparison"]
    assert r["volumes"]["body_m3"] == pytest.approx(7.0685834705770347865, abs=1e-9, rel=0)
    assert r["volumes"]["above_cutoff_m3"] == pytest.approx(0.7853981633974483, abs=1e-9, rel=0)
    assert r["volumes"]["theoretical_m3"] == pytest.approx(8.0539816339744831, abs=1e-9, rel=0)
    assert r["volumes"]["placed_m3"] == 8
    assert r["comparison"]["difference_m3"] == pytest.approx(-0.0539816339744831, abs=1e-9, rel=0)
    assert r["comparison"]["actual_to_theoretical_ratio"] == pytest.approx(
        0.9932975220918347, abs=1e-10, rel=0
    )
    assert r["comparison"]["percent_excess_deficit"] == pytest.approx(
        -0.6702477908165307, abs=1e-8, rel=0
    )
    assert not r["curve"] and "Unavailable" in r["depth_plot_status"]


def test_units_split_and_cutoff_extents():
    q = request()
    g = q["geometry"]
    g.update(diameter=1000, cutoff_level=9000, placement_top_level=10000, unit="mm")
    t = q["tickets"][0]
    t.update(unit="L", delivered=10000, rejected=1000, returned=500, unplaced=500)
    assert reconcile(q)["volumes"]["placed_m3"] == 8
    a = t["allocations"][0]
    a.update(quantity=5)
    other = copy.deepcopy(a)
    other.update(allocation_id="OTHER", pile_uuid="P2", quantity=3)
    t["allocations"].append(other)
    assert reconcile(q)["volumes"]["placed_m3"] == 5
    assert ticket_ledger(t)["unallocated_m3"] == 0
    q["geometry"]["extent"] = "cutoff_to_toe"
    r = reconcile(q)
    assert "comparison" not in r and any("extent" in v for v in r["diagnostics"])
    t["allocations"][0]["extent"]["top_level"] = 9
    r = reconcile(q)
    assert r["comparison"] and r["volumes"]["above_cutoff_m3"] > 0


@pytest.mark.parametrize(
    "mutation",
    [
        lambda q: q.update(synthetic=False),
        lambda q: q["geometry"].update(diameter=0),
        lambda q: q["geometry"].update(diameter=True),
        lambda q: q["geometry"].update(toe_level=11),
        lambda q: q["geometry"].update(unit="unresolved"),
        lambda q: q["geometry"].update(allowance_m3=None),
        lambda q: q["geometry"].update(allowance_source=""),
        lambda q: q["tickets"][0].update(returned=20),
        lambda q: q["tickets"][0]["allocations"][0].update(quantity=9),
        lambda q: q["tickets"].append(copy.deepcopy(q["tickets"][0])),
        lambda q: q["tickets"][0]["allocations"][0]["extent"].update(datum="different"),
        lambda q: q["tickets"][0]["allocations"][0].update(placement_end="2026-10-19T11:00:00"),
    ],
)
def test_invalid_inputs_never_issue_comparable_results(mutation):
    q = request()
    mutation(q)
    r = reconcile(q)
    assert "comparison" not in r and r["diagnostics"]


def test_synchronized_curves_only_from_recorded_pairs():
    q = request()
    q["synchronized"] = True
    q["measurements"] = [
        dict(
            time="2026-10-19T10:00:00+01:00",
            level=0,
            unit="m",
            datum="SYN datum",
            cumulative_m3=0,
            source="SYN level/volume readings",
            measurement_reference="SYN toe reference",
        ),
        dict(
            time="2026-10-19T11:00:00+01:00",
            level=10,
            unit="m",
            datum="SYN datum",
            cumulative_m3=8,
            source="SYN level/volume readings",
            measurement_reference="SYN common reference",
        ),
    ]
    assert len(reconcile(q)["curve"]) == 2
    for field, value in [
        ("time", "2026-10-19T09:00:00+01:00"),
        ("cumulative_m3", -1),
        ("level", 11),
        ("datum", "different"),
    ]:
        changed = copy.deepcopy(q)
        changed["measurements"][1][field] = value
        r = reconcile(changed)
        assert r["comparison"] and not r["curve"] and r["diagnostics"]
    q["synchronized"] = False
    assert not reconcile(q)["curve"]


def test_headless_serializable_service():
    code = """import sys,json
from geopy_lepro.engineering.pilebuild_py.concrete_reconciliation import reconcile
assert not any(n.startswith(("PySide6","sqlite3","reportlab")) for n in sys.modules)
print(json.dumps(reconcile({})))"""
    completed = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, check=True
    )
    assert json.loads(completed.stdout)["status"] == "incomplete"
