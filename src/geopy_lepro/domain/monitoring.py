"""Monitoring identities, explicit references and input invariants; no I/O."""

import re
from datetime import UTC, date, datetime
from decimal import Decimal
from math import isfinite

METHOD = "monitoring-differences/1"
VERSION = "1"
TEMPLATE = "monitoring-observations-1"
FIELDS = (
    "point_id",
    "series_id",
    "timestamp",
    "reading",
    "unit",
    "observer",
    "source",
    "quality",
    "notes",
    "reference_datum",
    "attachment_ids",
)
QUALITY = {"good", "suspect", "invalid", "missing"}
LENGTH = {"m": 1.0, "mm": 0.001, "cm": 0.01, "ft": 0.3048}
SIGNS = {
    "settlement": "positive_down",
    "level": "positive_up",
    "groundwater_level": "positive_up",
    "groundwater_depth": "positive_down",
    "scalar": "positive_increasing",
}


def number(value):
    if isinstance(value, bool) or not re.fullmatch(
        r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?", str(value)
    ):
        raise ValueError("Finite dot-decimal number required; blank is not zero")
    result = float(value)
    if not isfinite(result):
        raise ValueError("Finite numeric reading required")
    return result


def timestamp(value):
    if not re.fullmatch(
        r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{1,6})?(?:Z|[+-]\d\d:\d\d)", str(value)
    ) or str(value).endswith("-00:00"):
        raise ValueError("ISO timestamp with seconds and a known UTC offset required")
    return datetime.fromisoformat(str(value).replace("Z", "+00:00")).astimezone(UTC)


def required(data, fields):
    for name in fields:
        if data.get(name) is None or not str(data[name]).strip():
            raise ValueError("Missing explicit " + name)


def point_valid(data):
    required(
        data,
        (
            "point_id",
            "linked_type",
            "linked_id",
            "location",
            "crs",
            "datum",
            "benchmark",
            "benchmark_stability",
            "instrument_type",
            "quantity",
            "unit",
            "sign",
            "precision",
            "state",
            "series_id",
            "responsible_person",
            "purpose",
            "calibration_status",
        ),
    )
    if data["linked_type"] not in {"project", "pile", "cap", "structure"}:
        raise ValueError("Explicit project/pile/cap/structure link required")
    if data["quantity"] not in SIGNS or data["sign"] != SIGNS[data["quantity"]]:
        raise ValueError("Unsupported quantity/sign convention")
    if data["quantity"] != "scalar" and data["unit"] not in LENGTH:
        raise ValueError("Explicit supported length unit required")
    if data["quantity"] == "scalar":
        required(data, ("scalar_quantity",))
    if number(data["precision"]) < 0:
        raise ValueError("Precision must be nonnegative, in the instrument unit")
    if data["state"] not in {"planned", "installed", "retired"}:
        raise ValueError("Planned/installed/retired instrument state required")
    if data["state"] == "installed":
        date.fromisoformat(data.get("installation_date", ""))
        for field in ("crs", "datum", "benchmark"):
            if data[field].strip().casefold() in {"unknown", "unresolved", "not established"}:
                raise ValueError("Installed measurement reference must be resolved: " + field)
    if data["calibration_status"] not in {"evidence_attached", "pending", "not_applicable"}:
        raise ValueError("Explicit calibration evidence/status required")
    if data["calibration_status"] == "evidence_attached" and not data.get("attachment_ids"):
        raise ValueError("Calibration evidence attachment required")
    if data["benchmark_stability"] not in {"unverified", "evidence_attached"}:
        raise ValueError("Explicit benchmark stability status required")
    if data["benchmark_stability"] == "evidence_attached" and not data.get(
        "benchmark_attachment_ids"
    ):
        raise ValueError("Benchmark stability evidence required")
    schedule = data.get("schedule")
    if schedule:
        start = timestamp(schedule["start_at"])
        if data["state"] == "installed" and start.date() < date.fromisoformat(
            data["installation_date"]
        ):
            raise ValueError("Schedule cannot start before installation")
        if data.get("series_started_at") and start < timestamp(data["series_started_at"]):
            raise ValueError(
                "New series requires an explicit schedule starting at/after its change event, "
                "or no schedule"
            )
        interval, tolerance = (
            number(schedule["interval_hours"]),
            number(schedule["tolerance_hours"]),
        )
        if interval <= 0 or tolerance < 0 or 2 * tolerance >= interval:
            raise ValueError(
                "Positive schedule interval; nonoverlapping explicit tolerance required"
            )


def canonical_unit(point):
    return point["unit"] if point["quantity"] == "scalar" else "m"


def normalized(value, unit, point):
    value = number(value)
    if point["quantity"] == "scalar":
        if unit != point["unit"]:
            raise ValueError("Scalar units must match exactly; no implicit conversion")
        return value
    if unit not in LENGTH:
        raise ValueError("Unsupported length unit")
    return number(float(Decimal(str(value)) * Decimal(str(LENGTH[unit]))))


def observation_valid(data, point):
    required(
        data,
        (
            "point_key",
            "series_id",
            "timestamp",
            "unit",
            "observer",
            "source",
            "quality",
            "reference_datum",
        ),
    )
    moment = timestamp(data["timestamp"])
    if point["state"] != "installed" or data["series_id"] != point["series_id"]:
        raise ValueError("Installed current instrument series required; do not join replacements")
    if moment.date() < date.fromisoformat(point["installation_date"]):
        raise ValueError("Observation precedes installation")
    if data["reference_datum"] != point["datum"]:
        raise ValueError("Reference changed; record a series event and new baseline")
    if data["quality"] not in QUALITY:
        raise ValueError("Explicit good/suspect/invalid/missing quality required")
    if (point["quantity"] == "scalar" and data["unit"] != point["unit"]) or (
        point["quantity"] != "scalar" and data["unit"] not in LENGTH
    ):
        raise ValueError(
            "Explicit compatible reading units required, including missing observations"
        )
    if data.get("reading") in (None, ""):
        if data["quality"] != "missing":
            raise ValueError("Blank reading must be explicitly flagged missing")
        return None
    if data["quality"] == "missing":
        raise ValueError("Missing quality cannot carry an invented numeric reading")
    return normalized(data["reading"], data["unit"], point)


def compatible(a, b):
    fields = ("quantity", "sign", "crs", "datum", "benchmark")
    return (
        all(a.get(f) == b.get(f) for f in fields)
        and canonical_unit(a) == canonical_unit(b)
        and a.get("scalar_quantity") == b.get("scalar_quantity")
    )
