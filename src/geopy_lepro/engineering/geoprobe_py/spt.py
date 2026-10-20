"""Explicit-factor SPT correction, following the predeclared investigation dossier."""

import copy
import math

from .units import convert, finite

METHOD = "spt-explicit-v1"
CN_METHOD = "spt-cn-sand-sqrt-v1"
REFERENCES = (
    "FHWA-IF-03-017 (2003), section 3.4.2, equations 3.1-3.3, p.28",
    "FHWA GEC 6, section 4.3.1, equation 4-1 and published N=30/ER=80% example, p.33",
)


def correct_spt(request):
    """Return raw evidence and separate N/N60/normalization completeness states."""
    result = {
        "method": METHOD,
        "method_version": "1",
        "status": "incomplete",
        "raw": copy.deepcopy(request),
        "raw_n": None,
        "n60": None,
        "n1_60": None,
        "steps": [],
        "diagnostics": [],
        "references": list(REFERENCES),
        "equations": [
            "N = b2 + b3 after seating increment b1",
            "CE = ER_fraction / 0.60; N60 = N * CE * CB * CR * CS",
            "CN = min(sqrt(Pa / sigma_effective), explicit cap); N1_60 = CN * N60",
        ],
        "warnings": [
            "PRELIMINARY: independent engineering reviewer/acceptance pending.",
            "No test-standard compliance, soil property or foundation acceptance is assessed.",
        ],
    }
    try:
        rows = request.get("increments", [])
        if len(rows) != 3:
            raise ValueError("Exactly three consecutive increments are required; no inferred N")
        if request.get("drive_convention") != "3x150mm":
            raise ValueError(
                "Explicitly select supported 3x150mm convention; other drives unavailable"
            )
        numbers = []
        for index, row in enumerate(rows, 1):
            if finite(row.get("increment"), "increment") != index:
                raise ValueError("Increment numbers must be unique and consecutive 1,2,3")
            if row.get("status") != "measured":
                raise ValueError(
                    "Refusal/not-tested/incomplete drive: raw records preserved; N unavailable"
                )
            penetration = convert(
                row.get("penetration"), row.get("length_unit"), "length", "penetration"
            )
            if not math.isclose(penetration, 0.15, abs_tol=1e-10, rel_tol=0):
                raise ValueError("Incomplete/nonstandard penetration: N is not extrapolated")
            blows = finite(row.get("blows"), "blows")
            if blows < 0 or blows != int(blows):
                raise ValueError("Blow counts must be nonnegative integers")
            numbers.append(blows)
        result["raw_n"] = numbers[1] + numbers[2]
        result["steps"].append(
            {
                "step": "Raw N (blows/0.30 m)",
                "value": result["raw_n"],
                "basis": f"b2={numbers[1]} + b3={numbers[2]}; b1 seating excluded",
            }
        )
        energy = finite(request.get("energy_value"), "energy ratio")
        unit = request.get("energy_unit")
        if unit not in {"percent", "fraction"}:
            raise ValueError("Energy unit must be explicitly percent or fraction")
        fraction = energy / 100 if unit == "percent" else energy
        if not 0 < fraction <= 1:
            raise ValueError("Energy ratio must be >0 and <=100 percent / <=1 fraction")
        if not str(request.get("energy_source", "")).strip():
            raise ValueError("Energy calibration/source is required; no assumed hammer efficiency")
        for row in rows:
            if row.get("energy_value") is not None:
                raw_energy = finite(row["energy_value"], "recorded energy")
                raw_unit = row.get("energy_unit")
                if raw_unit not in {"percent", "fraction"}:
                    raise ValueError("Recorded energy unit is ambiguous")
                raw_fraction = raw_energy / 100 if raw_unit == "percent" else raw_energy
                if (
                    not math.isclose(raw_fraction, fraction, rel_tol=0, abs_tol=1e-12)
                    and not str(request.get("energy_override_reason", "")).strip()
                ):
                    raise ValueError(
                        "Energy differs from raw evidence: explicit override reason required"
                    )
        product = fraction / 0.60
        result["steps"].append(
            {"step": "Energy fraction", "value": fraction, "basis": request["energy_source"]}
        )
        result["steps"].append({"step": "CE", "value": product, "basis": "ER_fraction / 0.60"})
        for name in ("CB", "CR", "CS"):
            factor = request.get("factors", {}).get(name, {})
            value = finite(factor.get("value"), name)
            if (
                value <= 0
                or not factor.get("source", "").strip()
                or not factor.get("assumption", "").strip()
            ):
                raise ValueError(
                    f"{name} requires a positive value, source and explicit assumptions"
                )
            product *= value
            result["steps"].append(
                {
                    "step": name,
                    "value": value,
                    "basis": factor["source"] + "; " + factor["assumption"],
                }
            )
        result["n60"] = result["raw_n"] * product
        result["steps"].append(
            {"step": "Combined factor", "value": product, "basis": "CE*CB*CR*CS"}
        )
        result["steps"].append(
            {"step": "N60", "value": result["n60"], "basis": "N * combined factor"}
        )
        result["status"] = "succeeded"
    except ValueError as exc:
        result["diagnostics"].append(str(exc))
        return result
    config = request.get("overburden")
    if config is not None:
        try:
            if config.get("method") != CN_METHOD or config.get("soil_type") != "sand":
                raise ValueError(
                    "Only explicitly documented sand square-root normalization is supported"
                )
            if not config.get("source", "").strip() or not config.get("assumptions", "").strip():
                raise ValueError("Normalization source and applicability assumptions are required")
            pressure_unit = config.get("pressure_unit")
            pa = convert(
                config.get("reference_pressure"), pressure_unit, "pressure", "Pa reference"
            )
            stress = convert(
                config.get("effective_stress"), pressure_unit, "pressure", "effective stress"
            )
            lower = convert(config.get("stress_min"), pressure_unit, "pressure", "minimum stress")
            upper = convert(config.get("stress_max"), pressure_unit, "pressure", "maximum stress")
            cap = finite(config.get("cap"), "CN cap")
            if not (0 < lower <= stress <= upper and pa > 0 and cap > 0):
                raise ValueError(
                    "Positive reference/stress/cap and explicit applicability bounds required"
                )
            uncapped = math.sqrt(pa / stress)
            cn = min(uncapped, cap)
            result["n1_60"] = cn * result["n60"]
            result["steps"] += [
                {"step": "CN uncapped", "value": uncapped, "basis": "sqrt(Pa/sigma_effective)"},
                {
                    "step": "CN capped",
                    "value": cn,
                    "basis": f"Explicit cap {cap}; {config['source']}",
                },
                {"step": "N1_60", "value": result["n1_60"], "basis": "CN * N60"},
            ]
        except ValueError as exc:
            result["status"] = "incomplete"
            result["diagnostics"].append("Normalization incomplete; N60 retained: " + str(exc))
    return result
