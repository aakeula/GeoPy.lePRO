"""Explicit dimensional normalization; no database, filesystem or interface code."""

import math

FACTORS = {
    "length": {"m": 1.0, "mm": 0.001, "ft": 0.3048},
    "pressure": {"kPa": 1.0, "Pa": 0.001, "MPa": 1000.0, "psf": 0.04788025898033584},
    "unit_weight": {"kN/m3": 1.0, "N/m3": 0.001, "pcf": 0.1570874638462462},
}


def finite(value, name):
    if value is None or isinstance(value, bool) or str(value).strip() == "":
        raise ValueError(f"{name} is missing")
    try:
        result = float(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(f"{name} must be numeric") from exc
    if not math.isfinite(result) or abs(result) > 1e12:
        raise ValueError(f"{name} must be finite and within the numerical guard")
    return result


def convert(value, unit, dimension, name):
    if unit not in FACTORS[dimension]:
        raise ValueError(f"Unsupported {dimension} unit {unit!r}")
    return finite(value, name) * FACTORS[dimension][unit]
