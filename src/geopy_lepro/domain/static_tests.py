"""Raw static-test contracts and validation. No storage, Qt or acceptance formulas."""

import math
from datetime import date, datetime

EVENTS = ("loading", "holding", "unloading", "reloading", "recovery")
LOAD_UNITS = {"kN": 1.0, "N": 0.001, "kip": 4.4482216152605}
MOVEMENT_UNITS = {"mm": 1.0, "m": 1000.0, "in": 25.4}
LENGTH_UNITS = {"m": 1.0, "mm": 0.001, "ft": 0.3048, "in": 0.0254}
MODULUS_UNITS = {"kPa": 1.0, "MPa": 1000.0, "GPa": 1000000.0, "ksi": 6894.757293168361}
AREA_UNITS = {"m2": 1.0, "mm2": 1e-6, "in2": 0.00064516}


def finite(value, label="value"):
    if isinstance(value, bool) or value in (None, ""):
        raise ValueError(label + ": explicit number required")
    try:
        result = float(value)
    except (ValueError, TypeError):
        raise ValueError(label + ": unambiguous decimal number required") from None
    if not math.isfinite(result):
        raise ValueError(label + ": finite number required")
    return result


def converted(value, unit, factors):
    if unit not in factors:
        raise ValueError("Unsupported or unresolved unit: " + str(unit))
    result = finite(value) * factors[unit]
    if not math.isfinite(result):
        raise ValueError("Unit conversion produced nonfinite value")
    return result


def instant(value):
    try:
        result = datetime.fromisoformat(str(value))
    except ValueError:
        raise ValueError("ISO timestamp with explicit UTC offset required") from None
    if result.tzinfo is None:
        raise ValueError("Explicit timestamp UTC offset required")
    return result


def setup_findings(data):
    findings = []
    for name in (
        "test_id",
        "test_date",
        "classification",
        "pile_age_days",
        "procedure",
        "procedure_edition",
        "reaction_system",
        "reference_frame",
        "reference_id",
        "datum",
        "geometry_source",
    ):
        if data.get(name) in (None, ""):
            findings.append("Missing setup " + name)
    if data.get("test_type") != "top_down_compression":
        findings.append("Unsupported test type; only top-down axial compression")
    if data.get("classification") not in {"trial_preliminary", "working"}:
        findings.append("Explicit trial/preliminary or working classification required")
    try:
        date.fromisoformat(data.get("test_date", ""))
        if finite(data.get("pile_age_days")) < 0:
            raise ValueError("Negative pile age")
        for field in ("diameter", "length"):
            if converted(data[field], data["geometry_unit"], LENGTH_UNITS) <= 0:
                raise ValueError("Positive diameter/length required")
        converted(data["reference_level"], data["geometry_unit"], LENGTH_UNITS)
        head = converted(data["pile_head_level"], data["geometry_unit"], LENGTH_UNITS)
        toe = converted(data["pile_toe_level"], data["geometry_unit"], LENGTH_UNITS)
        length = converted(data["length"], data["geometry_unit"], LENGTH_UNITS)
        if abs(head - toe - length) > 1e-8:
            raise ValueError("Pile head/toe levels and length are inconsistent")
    except (KeyError, ValueError, TypeError) as error:
        findings.append(str(error))
    instruments = data.get("instruments", [])
    ids = [i.get("id") for i in instruments]
    if not ids or any(not i for i in ids) or len(ids) != len(set(ids)):
        findings.append("Unique instrument IDs required")
    if not any(i.get("kind") == "load" for i in instruments):
        findings.append("Missing load instrument")
    if not any(i.get("kind") == "displacement" for i in instruments):
        findings.append("Missing displacement channels")
    for item in instruments:
        try:
            if item.get("kind") not in {"load", "displacement"}:
                raise ValueError("Unsupported instrument kind")
            if item["calibration_status"] != "verified" or not item["calibration_attachment_id"]:
                raise ValueError("Calibration evidence not verified")
            test_date = date.fromisoformat(data["test_date"])
            if (
                not date.fromisoformat(item["valid_from"])
                <= test_date
                <= date.fromisoformat(item["valid_until"])
            ):
                raise ValueError("Calibration does not cover test date")
            if item["kind"] == "load":
                if item["unit"] not in LOAD_UNITS or item["positive"] not in {
                    "compression",
                    "tension",
                }:
                    raise ValueError("Explicit load unit/sign convention required")
            elif item["kind"] == "displacement":
                if item["unit"] not in MOVEMENT_UNITS or item["positive"] not in {"down", "up"}:
                    raise ValueError("Explicit gauge unit/sign convention required")
        except (KeyError, TypeError, ValueError) as error:
            findings.append(f"Instrument {item.get('id')}: {error}")
    schedule = data.get("schedule", [])
    if not schedule or data.get("schedule_review") != "approved":
        findings.append("Missing explicitly approved project loading schedule")
    stage_ids = []
    for stage in schedule:
        try:
            stage_ids.append(stage["id"])
            if not stage["id"] or stage["event"] not in EVENTS or not stage["source"]:
                raise ValueError("Stage ID/event/source required")
            if (
                converted(stage["target_load"], stage["load_unit"], LOAD_UNITS) < 0
                or converted(stage["load_tolerance"], stage["load_unit"], LOAD_UNITS) < 0
                or finite(stage["minimum_hold_seconds"]) < 0
            ):
                raise ValueError("Nonnegative explicit schedule values required")
        except (KeyError, TypeError, ValueError) as error:
            findings.append("Invalid schedule: " + str(error))
    if len(stage_ids) != len(set(stage_ids)):
        findings.append("Duplicate schedule stage IDs")
    return findings


def normalize_row(row, setup):
    """Unit/sign normalization only. Never changes originals or applies zero decisions."""
    for field in ("id", "timestamp", "stage", "event", "branch", "load_source", "reference"):
        if not str(row.get(field, "")).strip():
            raise ValueError("Missing reading " + field)
    if row["event"] not in EVENTS:
        raise ValueError("Unsupported reading event")
    instant(row["timestamp"])
    declared = {i["id"]: i for i in setup.get("instruments", [])}
    instruments = row.get("instrument_basis", declared)
    if any(key not in declared for key in instruments):
        raise ValueError("Original instrument ID missing from current register")
    load = instruments.get(row["load_source"])
    if not load or load.get("kind") != "load":
        raise ValueError("Unknown load instrument/source")
    if load.get("positive") not in {"compression", "tension"}:
        raise ValueError("Unresolved load sign convention")
    if row.get("load_unit") != load.get("unit"):
        raise ValueError("Load unit disagrees with selected instrument")
    q = converted(row["load"], row["load_unit"], LOAD_UNITS) * (
        1 if load.get("positive") == "compression" else -1
    )
    if q < 0:
        raise ValueError("Negative normalized compression load is unsupported")
    gauges = {}
    for key, value in row.get("gauges", {}).items():
        instrument = instruments.get(key)
        if not instrument or instrument.get("kind") != "displacement":
            raise ValueError("Unknown displacement channel " + key)
        if instrument.get("positive") not in {"down", "up"}:
            raise ValueError("Unresolved gauge sign convention")
        if value in (None, ""):
            gauges[key] = None
        else:
            gauges[key] = converted(value, instrument["unit"], MOVEMENT_UNITS) * (
                1 if instrument.get("positive") == "down" else -1
            )
    return dict(row, load_kN=q, raw_gauges_mm=gauges)


def validate_readings(rows, setup):
    findings = []
    normalized = []
    ids = set()
    times = set()
    previous = None
    for index, row in enumerate(rows, 1):
        errors = []
        try:
            value = normalize_row(row, setup)
            t = instant(row["timestamp"])
            if row["id"] in ids:
                errors.append("Duplicate reading ID")
            if t in times:
                errors.append("Duplicate reading timestamp")
            if previous is not None and t <= previous:
                errors.append("Timestamps not strictly ordered; no automatic sorting")
            ids.add(row["id"])
            times.add(t)
            previous = t
        except (ValueError, KeyError, TypeError) as error:
            value = None
            errors.append(str(error))
        normalized.append(value)
        for message in errors:
            findings.append(
                dict(row=index, reading_id=row.get("id"), severity="error", message=message)
            )
    if not rows:
        findings.append(dict(row=0, severity="error", message="No readings recorded"))
    return dict(normalized=normalized, findings=findings)
