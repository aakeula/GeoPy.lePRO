"""Explicit action preparation, units and moment reference transfer. No code factors."""

import copy
import math

METHOD = "structural-action-preparation/1"
FACTORS = {
    "force": {"N": 0.001, "kN": 1, "kip": 4.4482216152605},
    "moment": {
        "N mm": 1e-6,
        "N m": 0.001,
        "kN mm": 0.001,
        "kN m": 1,
        "kip ft": 4.4482216152605 * 0.3048,
    },
    "length": {"mm": 0.001, "m": 1, "in": 0.0254, "ft": 0.3048},
    "stress": {"kPa": 1, "MPa": 1000, "N/mm2": 1000},
}


def number(value):
    if type(value) not in (int, float) or not math.isfinite(value) or abs(value) > 1e12:
        raise ValueError("Explicit finite numeric value within numerical guard required")
    return float(value)


def convert(value, unit, dimension):
    if unit not in FACTORS[dimension]:
        raise ValueError("Explicit supported unit required for " + dimension)
    return number(number(value) * FACTORS[dimension][unit])


def text(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Explicit nonblank source/reference/identifier required")
    return value


def prepare_action(request):
    """Mechanical transformation only; successful preparation is not structural adequacy."""
    text(request["id"])
    if request["axes"] != "right_handed_z_down_bending_x":
        raise ValueError("Only declared local x bending in a right-handed z-down system")
    if request["source_eccentricities_complete"] is not True:
        raise ValueError("Explicit source eccentricity accounting declaration required")
    included = request["included_eccentricity_ids"]
    if not isinstance(included, list) or len(set(included)) != len(included):
        raise ValueError("Distinct source eccentricity IDs required")
    for item in included:
        text(item)
    mode = request["factoring_state"]
    if mode not in {"characteristic", "already_factored"}:
        raise ValueError("Explicit characteristic/already_factored classification required")
    components = request["components"]
    if not 1 <= len(components) <= 100:
        raise ValueError("1..100 explicit action components required")
    if len({c["id"] for c in components}) != len(components):
        raise ValueError("Duplicate action component IDs")
    steps = []
    n, moment = 0.0, 0.0
    for component in components:
        for key in ("id", "source", "bending_source"):
            text(component[key])
        raw_n = convert(component["N"], component["force_unit"], "force")
        raw_m = convert(component["M"], component["moment_unit"], "moment")
        if mode == "already_factored":
            if "factor" in component or "factor_source" in component:
                raise ValueError("Already factored actions prohibit another action factor")
            factor = 1.0  # Identity operation, not an assumed engineering factor.
            source = "Already factored: no factor applied"
        else:
            factor = number(component["factor"])
            if factor <= 0:
                raise ValueError("Explicit positive action factor required")
            source = text(component["factor_source"])
        nn, mm = number(raw_n * factor), number(raw_m * factor)
        n, moment = number(n + nn), number(moment + mm)
        steps.append(
            dict(
                component=component["id"],
                N_normalized_kN=raw_n,
                M_normalized_kNm=raw_m,
                factor_applied=factor if mode == "characteristic" else None,
                factor_source=source,
                N_after_kN=nn,
                M_after_kNm=mm,
            )
        )
    if n < 0:
        raise ValueError("Net tensile action is outside initial section scope")
    old, target = request["source_reference"], request["target_reference"]
    for reference in (old, target):
        text(reference["id"])
        text(reference["system"])
    if old["system"] != target["system"]:
        raise ValueError("Reference systems differ; transformations are not inferred")
    x_old, y_old = (convert(old[k], old["unit"], "length") for k in ("x", "y"))
    x_new, y_new = (convert(target[k], target["unit"], "length") for k in ("x", "y"))
    if x_old != x_new:
        raise ValueError("Second-axis reference offset would require unsupported biaxial bending")
    transferred = number(n * (y_old - y_new))
    moment = number(moment + transferred)
    steps.append(
        dict(
            operation="Reference transfer",
            delta_y_m=y_old - y_new,
            delta_M_kNm=transferred,
            M_after_kNm=moment,
        )
    )
    additions = request["eccentricity_additions"]
    if not isinstance(additions, list) or len(additions) > 20:
        raise ValueError("Explicit bounded eccentricity adjustment list required")
    used = set(included)
    for adjustment in additions:
        identifier = text(adjustment["id"])
        text(adjustment["source"])
        if identifier in used or adjustment["already_in_source"] is not False:
            raise ValueError(
                "Same eccentricity already included; a second Pe addition is prohibited"
            )
        if convert(adjustment["x"], adjustment["unit"], "length") != 0:
            raise ValueError(
                "Biaxial eccentricity is unsupported; do not discard the other component"
            )
        eccentricity = convert(adjustment["y"], adjustment["unit"], "length")
        delta = number(n * eccentricity)
        moment = number(moment + delta)
        used.add(identifier)
        steps.append(
            dict(
                operation="Explicit eccentricity",
                id=identifier,
                e_y_m=eccentricity,
                delta_M_kNm=delta,
                M_after_kNm=moment,
            )
        )
    return dict(
        method=METHOD,
        status="prepared",
        overall_assessment="incomplete",
        N_kN=n,
        Mx_kNm=moment,
        axes=request["axes"],
        original=copy.deepcopy(request),
        steps=steps,
        included_eccentricity_ids=sorted(used),
        warning="Action preparation only; no section/member/cap or code adequacy assessment",
    )
