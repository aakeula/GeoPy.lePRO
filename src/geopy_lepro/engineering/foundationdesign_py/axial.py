"""Pure explicit-coefficient resistance services. No interface, storage or worker code."""

import copy
import math

from geopy_lepro.engineering.geoprobe_py.stress_profiles import stress_profile
from geopy_lepro.engineering.geoprobe_py.units import convert, finite

METHOD = "bored-pile-axial-v1"
VERSION = "1"
TSF_KPA = 95.76051796067168
FORCE = {"kN": 1.0, "N": 0.001, "lbf": 0.0044482216152605, "kip": 4.4482216152605}
UNSUPPORTED = [
    "Settlement assessment not implemented",
    "Structural resistance not implemented",
    "Shaft/base displacement compatibility not assessed",
    "Long-term drained clay not assessed",
    "Groups, lateral/moment loading, uplift, downdrag and rock sockets not supported",
    "Scour, casing/slurry effects, post-grouting, cyclic/seismic and buckling not supported",
    "Formal code verification unavailable: no independently accepted profile is shipped",
]
REFERENCES = [
    "FHWA-NHI-18-024 (2018), section10.3.5, eqs10-3,10-4,10-7,10-16,10-19,10-14",
    "MoDOT EPG751.37.3.6/.7 (checked2026-10-18): parameterized expressions only",
    "docs/engineering/methods/Axial_Piles_v1.md; independent engineering acceptance PENDING",
]
EQUATIONS = [
    "As=pi*D*h; Ab=pi*D^2/4; Rs=sum(pi*D*integral(qs dz)); R=Rs+Rb",
    "Clay qs=min(alpha*su, explicit cap); sand qs(z)=min(beta*sigma_effective(z), cap)",
    "Clay qb=min(Nc*su, cap); sand qb=min(0.60*N60 tsf, explicit cap<=30tsf)",
    "Synthetic factoring only: Rd=Rsk/gamma_s+Rbk/gamma_b; Ed=sum(gamma_i*action_i)",
]


def required(value, name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"Explicit {name} is required")
    return value.strip()


def nonnegative(value, name):
    number = finite(value, name)
    if number < 0:
        raise ValueError(f"{name} must be nonnegative; uplift is unsupported")
    return number


def pressure(value, unit, name):
    if unit == "tsf":
        return finite(value, name) * TSF_KPA
    return convert(value, unit, "pressure", name)


def force(value, unit, name):
    if unit not in FORCE:
        raise ValueError(f"Unsupported force unit {unit!r}")
    return nonnegative(value, name) * FORCE[unit]


def bounded(config, diameter, top, bottom, unit):
    required(config.get("source"), "coefficient source")
    required(config.get("assumptions"), "coefficient applicability/construction assumptions")
    value = finite(config.get("coefficient"), "coefficient")
    lower, upper = (
        finite(config.get("coefficient_min"), "coefficient minimum"),
        finite(config.get("coefficient_max"), "coefficient maximum"),
    )
    if not 0 < lower <= value <= upper:
        raise ValueError("Coefficient outside explicit positive bounds")
    dmin = convert(config.get("diameter_min"), unit, "length", "minimum diameter")
    dmax = convert(config.get("diameter_max"), unit, "length", "maximum diameter")
    zmin = convert(config.get("depth_min"), unit, "length", "minimum depth")
    zmax = convert(config.get("depth_max"), unit, "length", "maximum depth")
    if not (0 < dmin <= diameter <= dmax and 0 <= zmin <= top <= bottom <= zmax):
        raise ValueError("Diameter/depth outside supplied method applicability")
    return value


def limit(config):
    required(config.get("limit_source"), "unit-resistance limit source")
    cap = pressure(config.get("limit"), config.get("limit_unit"), "unit-resistance cap")
    if cap < 0:
        raise ValueError("Unit-resistance cap must be nonnegative")
    return cap


def parameter(layer, identifier, kind):
    found = [p for p in layer.get("parameters", []) if p.get("id") == identifier]
    if len(found) != 1:
        raise ValueError(f"Select one existing {kind} parameter UUID in layer {layer.get('id')}")
    item = found[0]
    required(item.get("source"), "parameter source")
    required(item.get("uncertainty"), "parameter uncertainty")
    required(item.get("notes"), "parameter interpretation")
    if kind == "N60":
        if (
            str(item.get("name", "")).replace(" ", "").casefold() != "n60"
            or item.get("unit") != "blows/0.30m"
        ):
            raise ValueError(
                "Sand base needs explicitly identified N60 (blows/0.30m), not raw N or N1_60"
            )
        number = finite(item.get("value"), "N60")
        if not 0 < number <= 50 or item.get("category") == "measured":
            raise ValueError(
                "N60 must be a sourced interpreted/corrected value >0 and <=50; no"
                " refusal conversion"
            )
    else:
        if str(item.get("name", "")).casefold() not in {"su", "cu", "undrained shear strength"}:
            raise ValueError(
                "Clay needs an explicitly identified undrained shear-strength parameter"
            )
        number = pressure(item.get("value"), item.get("unit"), "su")
        if number <= 0:
            raise ValueError("su must be positive")
    return number, item


def prepare(request):
    design, model, water = request["design"], request["ground_model"], request["water"]
    if request.get("review_state") != "approved" or request.get("freshness") != "current":
        raise ValueError("Current locally approved ground model and water scenario required")
    if request.get("verification_context") not in {"synthetic", "experimental_preliminary"}:
        raise ValueError(
            "Explicit synthetic or experimental preliminary execution context required"
        )
    if design.get("scope_confirmed") is not True or design.get("unsupported_conditions") != []:
        raise ValueError(
            "Confirm single-pile axial compression scope; declared unsupported"
            " conditions block execution"
        )
    construction = design.get("construction", {})
    if construction.get("condition") != "conventional_uncased_clean_base":
        raise ValueError(
            "Only explicitly confirmed conventional uncased clean-base construction is supported"
        )
    required(construction.get("source"), "construction basis")
    required(construction.get("assumptions"), "construction assumptions")
    required(design.get("notes"), "design interpretation notes")
    required(design.get("material", {}).get("name"), "pile material")
    required(design.get("material", {}).get("source"), "material source")
    basis = design.get("basis", {})
    required(basis.get("adoption"), "adopted/preliminary basis status")
    required(
        basis.get("profile_version"), "standard/profile version or explicit unavailable status"
    )
    unit = design.get("length_unit")
    pile = design.get("pile", {})
    required(pile.get("id"), "pile ID")
    if pile.get("type") != "circular_bored":
        raise ValueError("Only single circular bored piles are supported")
    diameter = convert(pile.get("diameter"), unit, "length", "diameter")
    length = convert(pile.get("length"), unit, "length", "pile length")
    head = convert(pile.get("head_level"), unit, "length", "head level")
    toe = convert(pile.get("toe_level"), unit, "length", "toe level")
    ground = convert(
        model.get("ground_elevation"), model.get("length_unit"), "length", "ground elevation"
    )
    if pile.get("vertical_datum") != model.get("vertical_datum"):
        raise ValueError("Pile/model vertical datums differ")
    if (
        diameter <= 0
        or length <= 0
        or head > ground + 1e-10
        or toe >= head
        or not math.isclose(head - toe, length, rel_tol=0, abs_tol=1e-10)
    ):
        raise ValueError(
            "Positive diameter/length, head at/below ground and consistent head/toe levels required"
        )
    top, bottom = ground - head, ground - toe
    configs = design.get("layer_methods", [])
    config_by_id = {c.get("layer_id"): c for c in configs}
    if len(config_by_id) != len(configs):
        raise ValueError("Duplicate layer method IDs")
    layers, stress_layers = [], []
    for layer in model.get("layers", []):
        c = config_by_id.get(layer.get("id"))
        if c is None or c.get("soil_type") not in {"clay", "sand"}:
            raise ValueError(
                "Every interpreted layer requires an explicit supported soil/method configuration"
            )
        expected = "alpha-explicit-v1" if c["soil_type"] == "clay" else "beta-explicit-v1"
        if c.get("method") != expected:
            raise ValueError("Shaft method does not support this soil classification")
        ltop = convert(layer.get("top"), model.get("length_unit"), "length", "layer top")
        lbottom = convert(layer.get("bottom"), model.get("length_unit"), "length", "layer bottom")
        roles = {
            role: [p for p in layer.get("parameters", []) if p.get("stress_role") == role]
            for role in ("gamma_moist", "gamma_sat")
        }
        if any(len(items) != 1 for items in roles.values()):
            raise ValueError(
                "Exactly one moist and saturated unit-weight parameter per layer required"
            )
        moist, sat = roles["gamma_moist"][0], roles["gamma_sat"][0]
        gm = convert(moist.get("value"), moist.get("unit"), "unit_weight", "moist gamma")
        gs = convert(sat.get("value"), sat.get("unit"), "unit_weight", "saturated gamma")
        required(moist.get("source"), "moist weight source")
        required(sat.get("source"), "saturated weight source")
        strength = (
            parameter(layer, c.get("parameter_id"), "su") if c["soil_type"] == "clay" else None
        )
        layers.append(
            {
                "id": layer["id"],
                "top": ltop,
                "bottom": lbottom,
                "config": c,
                "layer": layer,
                "strength": strength,
            }
        )
        stress_layers.append(
            {
                "id": layer["id"],
                "top": ltop,
                "bottom": lbottom,
                "gamma_moist": gm,
                "gamma_sat": gs,
                "unit_weight_unit": "kN/m3",
                "source": moist["source"] + "; " + sat["source"],
            }
        )
    if not layers or set(config_by_id) != {entry["id"] for entry in layers}:
        raise ValueError("Layer-method configuration must match the selected model exactly")
    if bottom + 2 * diameter > layers[-1]["bottom"] + 1e-10:
        raise ValueError(
            "Insufficient investigation/model depth: toe plus 2D bearing zone is not covered"
        )
    top_ex = convert(construction.get("top_exclusion"), unit, "length", "top shaft exclusion")
    toe_ex = convert(construction.get("toe_exclusion"), unit, "length", "near-toe shaft exclusion")
    if top_ex < 0 or toe_ex < 0 or toe_ex > length:
        raise ValueError("Invalid shaft exclusions")
    required(construction.get("exclusion_source"), "shaft exclusion justification")
    actions = design.get("actions", [])
    if not 1 <= len(actions) <= 50 or len({a.get("id") for a in actions}) != len(actions):
        raise ValueError("Supply 1-50 uniquely identified action cases")
    normalized_actions = []
    for action in actions:
        required(action.get("id"), "action ID")
        required(action.get("source"), "action source and self-weight/buoyancy basis")
        if action.get("convention") != "compression_positive_including_effective_pile_weight":
            raise ValueError("Explicit gross compression/self-weight action convention required")
        normalized_actions.append(
            {
                "id": action["id"],
                **{
                    key: force(action.get(key), action.get("unit"), key)
                    for key in ("permanent", "variable", "other")
                },
                "source": action["source"],
            }
        )
    # Check explicit coefficient/cap completeness before requesting stress arithmetic.
    for entry in layers:
        a, b = max(top, entry["top"]), min(bottom, entry["bottom"])
        if b > a:
            bounded(entry["config"], diameter, a, b, unit)
            limit(entry["config"])
    base_config = design.get("base", {})
    bounded(base_config, diameter, bottom, bottom, unit)
    limit(base_config)
    return {
        "design": design,
        "model": model,
        "water": water,
        "diameter": diameter,
        "length": length,
        "head": head,
        "toe": toe,
        "ground": ground,
        "top": top,
        "bottom": bottom,
        "layers": layers,
        "stress_layers": stress_layers,
        "active_top": max(top, top_ex),
        "active_bottom": bottom - toe_ex,
        "actions": normalized_actions,
        "unit": unit,
    }


def validate_design(request):
    try:
        prepare(request)
        return []
    except (ValueError, TypeError, KeyError) as error:
        return [str(error)]


def factor_arithmetic(config, actions, geometry):
    result = {
        "status": "unavailable",
        "formal_verification": "blocked",
        "diagnostics": [],
        "design_resistance_kN": None,
        "characteristic_shaft_kN": None,
        "characteristic_base_kN": None,
        "cases": [],
        "governing": None,
    }
    if not config:
        result["diagnostics"].append(
            "No independent characteristic resistances or reviewed factor profile supplied"
        )
        return result
    try:
        if config.get("framework") != "synthetic_partial_factor_arithmetic":
            raise ValueError(
                "Only synthetic partial-factor arithmetic is supported; no "
                "ASD/code-generation mixing"
            )
        for field in ("id", "version", "source", "characteristic_source", "assumptions"):
            required(config.get(field), field)
        basis = config.get("geometry_basis", {})
        for name, target in (
            ("diameter", "diameter_m"),
            ("length", "length_m"),
            ("head_level", "head_level_m"),
            ("toe_level", "toe_level_m"),
        ):
            value = convert(basis.get(name), basis.get("length_unit"), "length", name)
            if not math.isclose(value, geometry[target], rel_tol=0, abs_tol=1e-10):
                raise ValueError(
                    "Characteristic resistance basis is for different geometry; supply"
                    " separate values"
                )
        if basis.get("vertical_datum") != geometry["vertical_datum"]:
            raise ValueError("Characteristic resistance geometry datum differs")
        rs = force(
            config.get("characteristic_shaft"), config.get("force_unit"), "characteristic shaft"
        )
        rb = force(
            config.get("characteristic_base"), config.get("force_unit"), "characteristic base"
        )
        gs, gb = (
            finite(config.get("gamma_shaft"), "shaft factor"),
            finite(config.get("gamma_base"), "base factor"),
        )
        if gs <= 0 or gb <= 0:
            raise ValueError("Resistance factors must be explicit positive divisors")
        rd = rs / gs + rb / gb
        if rd <= 0:
            raise ValueError("Positive supplied characteristic/design resistance required")
        combinations = config.get("combinations", [])
        if not 1 <= len(combinations) <= 50 or len({c.get("id") for c in combinations}) != len(
            combinations
        ):
            raise ValueError("Supply 1-50 unique explicit factor combinations")
        cases = []
        for action in actions:
            for combination in combinations:
                required(combination.get("id"), "combination ID")
                required(combination.get("source"), "combination factor source")
                factors = {
                    k: finite(combination.get(k), k) for k in ("permanent", "variable", "other")
                }
                if any(v <= 0 for v in factors.values()):
                    raise ValueError("Action factors must be positive")
                terms = {k: action[k] * factors[k] for k in factors}
                demand = sum(terms.values())
                cases.append(
                    {
                        "action": action["id"],
                        "combination": combination["id"],
                        "terms_kN": terms,
                        "demand_kN": demand,
                        "resistance_kN": rd,
                        "ratio": demand / rd,
                        "arithmetic_only": "within supplied resistance"
                        if demand <= rd
                        else "exceeds supplied resistance",
                    }
                )
        result.update(
            status="preliminary arithmetic only",
            characteristic_shaft_kN=rs,
            characteristic_base_kN=rb,
            design_resistance_kN=rd,
            cases=cases,
            governing=max(cases, key=lambda c: c["ratio"]),
        )
        result["diagnostics"].append(
            "No formal code profile is independently accepted; numerical "
            "comparison is not code verification"
        )
    except (ValueError, TypeError, KeyError) as error:
        result["status"] = "incomplete"
        result["diagnostics"].append(str(error))
    return result


def capped_integral(q0, q1, cap, height):
    if (q0 - cap) * (q1 - cap) < 0:
        fraction = (cap - q0) / (q1 - q0)
        return height * (
            fraction * (min(q0, cap) + cap) / 2 + (1 - fraction) * (cap + min(q1, cap)) / 2
        ), True
    return height * (min(q0, cap) + min(q1, cap)) / 2, False


def run_axial(request):
    result = {
        "method": METHOD,
        "method_version": VERSION,
        "status": "incomplete",
        "overall_assessment": "incomplete",
        "serviceability": "Settlement assessment not implemented",
        "structural": "Structural assessment not implemented",
        "formal_verification": "blocked",
        "segments": [],
        "base": {},
        "resistance": {},
        "geometry": {},
        "diagnostics": [],
        "references": REFERENCES[:],
        "equations": EQUATIONS[:],
        "unsupported_checks": UNSUPPORTED[:],
        "warnings": [
            "EXPERIMENTAL / PRELIMINARY: named independent engineering acceptance pending",
            "Unfactored estimate is not automatically characteristic or design resistance",
            "Shaft/base mobilization compatibility and settlement have not been assessed",
        ],
        "methods": [(METHOD, VERSION)],
    }
    try:
        p = prepare(request)
        d, top, bottom = p["diameter"], p["top"], p["bottom"]
        result["geometry"] = {
            "pile_id": p["design"]["pile"]["id"],
            "diameter_m": d,
            "length_m": p["length"],
            "head_level_m": p["head"],
            "toe_level_m": p["toe"],
            "toe_depth_m": bottom,
            "ground_level_m": p["ground"],
            "vertical_datum": p["model"]["vertical_datum"],
        }
        result["geometry"]["head_depth_m"] = top
        result["profile"] = [
            {
                "id": item["id"],
                "top_m": item["top"],
                "bottom_m": item["bottom"],
                "height_m": item["bottom"] - item["top"],
                "label_depth_m": (item["top"] + item["bottom"]) / 2,
                "soil": item["config"]["soil_type"],
                "boundary_kind": item["layer"].get("boundary_kind", "Unspecified"),
            }
            for item in p["layers"]
        ]
        cuts = {
            top,
            bottom,
            max(top, min(bottom, p["active_top"])),
            max(top, min(bottom, p["active_bottom"])),
        }
        cuts.update(
            v for entry in p["layers"] for v in (entry["top"], entry["bottom"]) if top < v < bottom
        )
        zw = convert(
            p["water"].get("depth"), p["water"].get("length_unit"), "length", "groundwater depth"
        )
        if top < zw < bottom:
            cuts.add(zw)
        cuts = sorted(cuts)
        stress = stress_profile(
            {
                "layers": p["stress_layers"],
                "water": p["water"],
                "ground_elevation": p["ground"],
                "vertical_datum": p["model"]["vertical_datum"],
                "length_unit": "m",
                "depths": cuts,
                "review_state": "approved",
                "freshness": "current",
            }
        )
        if stress["status"] != "succeeded":
            raise ValueError("; ".join(stress["diagnostics"]))
        by_depth = {round(row["depth_m"], 10): row for row in stress["rows"]}
        segments = []
        for a, b in zip(cuts, cuts[1:], strict=False):
            layer = next(
                entry
                for entry in p["layers"]
                if entry["top"] <= a + 1e-10 and b <= entry["bottom"] + 1e-10
            )
            c = layer["config"]
            sigma0, sigma1 = by_depth[round(a, 10)], by_depth[round(b, 10)]
            excluded = a < p["active_top"] - 1e-10 or b > p["active_bottom"] + 1e-10
            reason = p["design"]["construction"]["exclusion_source"] if excluded else "Included"
            area = math.pi * d * (b - a)
            coefficient = bounded(c, d, a, b, p["unit"])
            cap = limit(c)
            if c["soil_type"] == "clay":
                value = layer["strength"][0]
                q0 = q1 = coefficient * value
                value0 = value1 = value
            else:
                value0, value1 = sigma0["effective_kPa"], sigma1["effective_kPa"]
                q0, q1 = coefficient * value0, coefficient * value1
            lower, upper = (
                finite(c.get("parameter_min"), "parameter minimum"),
                finite(c.get("parameter_max"), "parameter maximum"),
            )
            if not 0 <= lower <= min(value0, value1) <= max(value0, value1) <= upper:
                raise ValueError(
                    f"Layer {layer['id']} strength/effective stress outside supplied bounds"
                )
            integral, crossing = capped_integral(q0, q1, cap, b - a)
            resistance = 0 if excluded else math.pi * d * integral
            segments.append(
                {
                    "layer": layer["id"],
                    "soil": c["soil_type"],
                    "method": c["method"],
                    "top_m": a,
                    "bottom_m": b,
                    "top_level_m": p["ground"] - a,
                    "bottom_level_m": p["ground"] - b,
                    "height_m": b - a,
                    "area_m2": area,
                    "coefficient": coefficient,
                    "coefficient_source": c["source"],
                    "assumptions": c["assumptions"],
                    "parameter_id": c.get("parameter_id"),
                    "effective_top_kPa": sigma0["effective_kPa"],
                    "effective_bottom_kPa": sigma1["effective_kPa"],
                    "total_top_kPa": sigma0["total_kPa"],
                    "total_bottom_kPa": sigma1["total_kPa"],
                    "pore_top_kPa": sigma0["pore_kPa"],
                    "pore_bottom_kPa": sigma1["pore_kPa"],
                    "raw_q_top_kPa": q0,
                    "raw_q_bottom_kPa": q1,
                    "limit_kPa": cap,
                    "integrated_q_kPa_m": integral,
                    "mean_q_kPa": integral / (b - a),
                    "cap_crossing_split": crossing,
                    "cap_active": max(q0, q1) > cap,
                    "excluded": excluded,
                    "disposition": reason,
                    "shaft_kN": resistance,
                }
            )
        cumulative = 0.0
        for segment in segments:
            cumulative += segment["shaft_kN"]
            segment["cumulative_shaft_kN"] = cumulative
        zone = [
            entry
            for entry in p["layers"]
            if entry["bottom"] > bottom + 1e-10 and entry["top"] < bottom + 2 * d - 1e-10
        ]
        if not zone:
            raise ValueError("Bearing zone not covered")
        soil = zone[0]["config"]["soil_type"]
        if any(entry["config"]["soil_type"] != soil for entry in zone):
            raise ValueError("Mixed bearing zone: layered/weak-layer base analysis unavailable")
        base_config = p["design"].get("base", {})
        if base_config.get("uniform_bearing_zone_confirmed") is not True:
            raise ValueError("Explicit uniform 2D bearing-zone confirmation required")
        required(base_config.get("zone_assumptions"), "bearing-zone interpretation/source")
        coefficient = bounded(base_config, d, bottom, bottom, p["unit"])
        cap = limit(base_config)
        kind = "su" if soil == "clay" else "N60"
        bearing = [
            parameter(entry["layer"], entry["config"].get("parameter_id"), kind) for entry in zone
        ]
        value = bearing[0][0]
        if any(not math.isclose(v, value, rel_tol=0, abs_tol=1e-9) for v, _ in bearing):
            raise ValueError(
                "Nonuniform bearing parameter within 2D: layered base analysis unsupported"
            )
        lo, hi = (
            finite(base_config.get("parameter_min"), "base parameter minimum"),
            finite(base_config.get("parameter_max"), "base parameter maximum"),
        )
        if not 0 <= lo <= value <= hi:
            raise ValueError("Bearing parameter outside configured applicability")
        method = base_config.get("method")
        if soil == "clay" and method == "base-clay-nc-explicit-v1":
            raw = coefficient * value
        elif soil == "sand" and method == "base-sand-n60-fhwa2018-v1":
            if (
                not math.isclose(coefficient, 0.60, rel_tol=0, abs_tol=1e-12)
                or cap > 30 * TSF_KPA + 1e-8
            ):
                raise ValueError(
                    "FHWA2018 sand base requires explicitly supplied0.60 tsf/blow and cap<=30tsf"
                )
            raw = coefficient * value * TSF_KPA
            result["warnings"].append(
                "Sand base resistance is mobilized at5% diameter displacement; not"
                " settlement acceptance"
            )
        else:
            raise ValueError("Base method does not support bearing soil; no automatic substitution")
        qb = min(raw, cap)
        area = math.pi * d * d / 4
        rs = sum(s["shaft_kN"] for s in segments)
        rb = area * qb
        result.update(
            status="succeeded",
            segments=segments,
            base={
                "method": method,
                "soil": soil,
                "bearing_parameter": kind,
                "parameter_value": value,
                "parameter_ids": [item["id"] for _, item in bearing],
                "coefficient": coefficient,
                "coefficient_source": base_config["source"],
                "assumptions": base_config["assumptions"],
                "zone_top_m": bottom,
                "zone_bottom_m": bottom + 2 * d,
                "zone_assumptions": base_config["zone_assumptions"],
                "effective_stress_at_toe_kPa": by_depth[round(bottom, 10)]["effective_kPa"],
                "raw_q_kPa": raw,
                "limit_kPa": cap,
                "q_kPa": qb,
                "cap_active": raw > cap,
                "area_m2": area,
                "base_kN": rb,
            },
            resistance={
                "shaft_unfactored_kN": rs,
                "base_unfactored_kN": rb,
                "total_unfactored_kN": rs + rb,
            },
            actions=p["actions"],
            factor_arithmetic=factor_arithmetic(
                p["design"].get("factor_profile"), p["actions"], result["geometry"]
            ),
        )
        result["methods"] += list(dict.fromkeys((s["method"], "1") for s in segments)) + [
            (method, "1"),
            ("stress-hydrostatic-1d-v1", "1"),
        ]
    except (ValueError, TypeError, KeyError, StopIteration, OverflowError) as error:
        result.update(status="incomplete", segments=[], base={}, resistance={})
        result["diagnostics"].append(str(error))
    return result


def comparison_requests(request, comparison=None):
    if comparison is None:
        return [("Selected geometry", copy.deepcopy(request))]
    diameters, depths = comparison.get("diameters", []), comparison.get("toe_depths", [])
    if not diameters or not depths or len(diameters) * len(depths) > 100:
        raise ValueError("Choose1-100 diameter/depth candidates")
    if len({finite(v, "candidate diameter") for v in diameters}) != len(diameters) or len(
        {finite(v, "candidate toe depth") for v in depths}
    ) != len(depths):
        raise ValueError("Duplicate candidate values must be resolved explicitly")
    unit = request["design"]["length_unit"]
    factor = convert(1, unit, "length", "comparison unit")
    ground = (
        convert(
            request["ground_model"]["ground_elevation"],
            request["ground_model"]["length_unit"],
            "length",
            "ground elevation",
        )
        / factor
    )
    head = finite(request["design"]["pile"]["head_level"], "head level")
    candidates = []
    for diameter in diameters:
        for depth in depths:
            candidate = copy.deepcopy(request)
            z = finite(depth, "candidate toe depth")
            candidate["design"]["pile"].update(
                diameter=diameter, toe_level=ground - z, length=head - ground + z
            )
            candidates.append((f"D={diameter} {unit}; toe depth={depth} {unit}", candidate))
    return candidates
