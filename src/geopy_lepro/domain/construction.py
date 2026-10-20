"""Construction record invariants; no persistence, rendering or engineering acceptance."""

import math
from datetime import date, datetime

PILE_ROLES = ("production", "trial", "test", "replacement")
EVIDENCE_KINDS = (
    "inspection",
    "concrete_sample",
    "strength_certificate",
    "photograph",
    "site_instruction",
)
VOLUME_FACTORS = {"m3": 1.0, "L": 0.001, "ft3": 0.028316846592}


def number(value, label, minimum=0):
    if isinstance(value, bool):
        raise ValueError(f"{label}: boolean is not a quantity")
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"{label}: explicit number required") from None
    if not math.isfinite(parsed) or parsed < minimum:
        raise ValueError(f"{label}: finite value >= {minimum} required")
    return parsed


def volume(value, unit):
    if unit not in VOLUME_FACTORS:
        raise ValueError("Volume unit must explicitly be m3, L or ft3")
    return number(value, "volume") * VOLUME_FACTORS[unit]


def timestamp(value):
    try:
        parsed = datetime.fromisoformat(str(value))
    except ValueError:
        raise ValueError("Unambiguous ISO timestamp with UTC offset required") from None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("Timestamp requires an explicit UTC offset")
    return parsed


def ticket_ledger(data):
    """Reject contradictions; do not repair or discard allocations."""
    unit = data.get("unit")
    quantities = {
        k: volume(data.get(k), unit) for k in ("delivered", "rejected", "returned", "unplaced")
    }
    available = quantities["delivered"] - sum(
        quantities[k] for k in ("rejected", "returned", "unplaced")
    )
    if available < -1e-9:
        raise ValueError("Ticket deductions exceed delivered volume")
    allocated, ids, rows = 0.0, set(), []
    for item in data.get("allocations", []):
        aid = str(item.get("allocation_id", "")).strip().casefold()
        if not aid or aid in ids:
            raise ValueError("Unique nonblank allocation IDs required")
        ids.add(aid)
        if not item.get("pile_uuid") or not str(item.get("reason", "")).strip():
            raise ValueError("Every allocation needs a pile UUID and documented allocation reason")
        amount = volume(item.get("quantity"), item.get("unit"))
        allocated += amount
        rows.append(dict(item, placed_m3=amount))
    if allocated > available + 1e-9:
        raise ValueError(
            "Allocations exceed net available ticket quantity (double-counting blocked)"
        )
    return dict(
        quantities,
        available_m3=available,
        allocated_m3=allocated,
        unallocated_m3=max(0, available - allocated),
        allocations=rows,
    )


def installation_findings(data):
    findings = []
    for field in (
        "date",
        "shift",
        "contractor",
        "rig",
        "personnel",
        "boring_start",
        "boring_end",
        "encountered_strata",
        "base_cleaning",
        "base_inspection_evidence",
        "cage_details",
        "cage_checks",
        "cover_observations",
        "tremie",
        "placement_start",
        "placement_end",
        "founding_decision",
        "founding_reviewer",
        "reviewer_instructions",
    ):
        if not data.get(field):
            findings.append(f"Missing {field}")
    actual = data.get("actual", {})
    if data.get("date"):
        try:
            date.fromisoformat(data["date"])
        except ValueError:
            findings.append("Contradictory installation date: ISO YYYY-MM-DD required")
    for field in ("boring_start_depth", "boring_end_depth"):
        try:
            number(data.get(field), field)
        except ValueError as error:
            findings.append("Missing/contradictory " + str(error))
    try:
        if float(data["boring_end_depth"]) < float(data["boring_start_depth"]):
            findings.append("Contradictory boring depth progression")
    except (KeyError, ValueError, TypeError):
        pass
    for field in (
        "diameter",
        "ground_level",
        "platform_level",
        "cutoff_level",
        "founding_level",
        "placement_top_level",
        "datum",
        "unit",
        "coordinates",
        "coordinate_reference",
    ):
        if actual.get(field) in (None, "", {}):
            findings.append(f"Missing actual {field}")
    for field in ("casing", "support_fluid"):
        if (
            not isinstance(data.get(field), dict)
            or data[field].get("applicability") not in {"applicable", "not_applicable"}
            or not data[field].get("observations")
        ):
            findings.append(f"Missing explicit {field} applicability/observations")
    for field in (
        "diameter",
        "ground_level",
        "platform_level",
        "cutoff_level",
        "founding_level",
        "placement_top_level",
    ):
        try:
            value = number(actual.get(field), field, minimum=-math.inf)
            if field == "diameter" and value <= 0:
                findings.append("Contradictory nonpositive diameter")
        except ValueError as error:
            findings.append("Missing/contradictory actual " + str(error))
    for first, last in (("boring_start", "boring_end"), ("placement_start", "placement_end")):
        if data.get(first) and data.get(last):
            try:
                if timestamp(data[first]) > timestamp(data[last]):
                    findings.append(f"Contradictory {first}/{last} chronology")
            except ValueError as error:
                findings.append(str(error))
    if data.get("departures"):
        findings.append("Recorded departure requires review: " + str(data["departures"]))
    return list(dict.fromkeys(findings))
