"""Experimental user-supplied load-transfer curves. Pure SI numerical kernel."""

import math

import numpy as np
from scipy.linalg import solve_banded

METHOD = "axial-piecewise-load-transfer/1"
EXCLUDED = (
    "groups",
    "cyclic",
    "consolidation",
    "downdrag",
    "lateral",
    "time_dependent",
    "rock_socket",
    "cracking",
    "body_force",
)
SCOPE = "EXPERIMENTAL preliminary model; single circular bored pile, monotonic compression"


def _number(value, positive=False):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("Finite numeric SI values required")
    if not math.isfinite(value) or (positive and value <= 0):
        raise ValueError("Invalid numeric value")
    return float(value)


def _curve(curve):
    for field in ("source", "uncertainty", "applicability"):
        if not isinstance(curve.get(field), str) or not curve[field].strip():
            raise ValueError("Curve provenance missing: " + field)
    if curve.get("category") not in {"measured", "assumed", "correlated", "calibrated"}:
        raise ValueError("Explicit parameter category required")
    for pair in curve["points"]:
        for value in pair:
            _number(value)
    points = np.asarray(curve["points"], dtype=float)
    if points.ndim != 2 or points.shape[1] != 2 or not 2 <= len(points) <= 100:
        raise ValueError("Curve requires 2 to 100 movement/resistance pairs")
    if not np.isfinite(points).all() or np.any(points < 0) or np.any(points[0] != 0):
        raise ValueError("Curve must be finite, nonnegative and start at zero")
    if np.any(np.diff(points[:, 0]) <= 0) or np.any(np.diff(points[:, 1]) < 0):
        raise ValueError("Increasing movement and nondecreasing resistance required")
    if points[-1, 1] > 0 and points[1, 1] == 0:
        raise ValueError("Positive initial stiffness required for a resisting curve")
    return points


def validate(model):
    """Raise on incomplete/unsupported inputs; never assign engineering defaults."""
    if model["units"] != {"length": "m", "force": "kN", "stress": "kPa"}:
        raise ValueError("Only explicitly declared m/kN/kPa supported")
    if model["pile_type"] != "circular_bored" or model["loading"] != "monotonic_compression":
        raise ValueError("Unsupported pile or loading type")
    if set(model["excluded_conditions_absent"]) != set(EXCLUDED) or not all(
        v is True for v in model["excluded_conditions_absent"].values()
    ):
        raise ValueError("Explicit absence of all unsupported conditions must be confirmed")
    for key in ("diameter_m", "length_m", "elastic_modulus_kPa"):
        _number(model[key], True)
    _number(model["head_elevation_m"])
    if not str(model["datum"]).strip():
        raise ValueError("Explicit vertical datum required")
    if not isinstance(model["pile_id"], str) or not model["pile_id"].strip():
        raise ValueError("Explicit pile ID required")
    _curve(dict(model["geometry_provenance"], points=[[0, 0], [1, 1]]))
    _curve(dict(model["stiffness_provenance"], points=[[0, 0], [1, 1]]))
    _curve(model["base"])
    bottom = 0.0
    for layer in model["layers"]:
        if abs(_number(layer["top_m"]) - bottom) > 1e-10:
            raise ValueError("Layers must cover the pile without gaps or overlaps")
        bottom = _number(layer["bottom_m"], True)
        if bottom <= layer["top_m"]:
            raise ValueError("Invalid layer interval")
        _curve(layer["curve"])
    if abs(bottom - model["length_m"]) > 1e-10:
        raise ValueError("Layer coverage must end at toe")
    settings = model["settings"]
    for key in ("mesh_m", "force_absolute_kN", "force_relative", "movement_m"):
        _number(settings[key], True)
    if type(settings["max_iterations"]) is not int or not 1 <= settings["max_iterations"] <= 100:
        raise ValueError("Iteration bound 1..100 required")
    loads = model["loads_kN"]
    if not 2 <= len(loads) <= 100 or loads[0] != 0:
        raise ValueError("2..100 load steps starting at zero required")
    for value in loads:
        _number(value)
    if any(b <= a for a, b in zip(loads, loads[1:], strict=False)):
        raise ValueError("Loads must strictly increase")


def solve(model, cancelled=lambda: False):
    """Incremental force-controlled Newton solution; failed steps are diagnostics."""
    result = {
        "method": METHOD,
        "scope": SCOPE,
        "validation": "engineering acceptance pending",
        "status": "failed",
        "steps": [],
        "diagnostics": [],
    }
    try:
        validate(model)
        settings = model["settings"]
        depth, contributions = [0.0], []
        for layer in model["layers"]:
            count = math.ceil((layer["bottom_m"] - layer["top_m"]) / settings["mesh_m"])
            if len(depth) + count > 601:
                raise ValueError("Resource limit: 600 elements")
            curve = _curve(layer["curve"])
            for end in np.linspace(layer["top_m"], layer["bottom_m"], count + 1)[1:]:
                h = end - depth[-1]
                index = len(depth) - 1
                contributions.append((index, curve, math.pi * model["diameter_m"] * h / 2))
                depth.append(float(end))
        n = len(depth)
        area = math.pi * model["diameter_m"] ** 2 / 4
        ea = area * model["elastic_modulus_kPa"]
        stiffness = ea / np.diff(depth)
        if not np.isfinite(stiffness).all():
            raise ValueError("Nonfinite axial stiffness; revise numerical scale")
        diagonal = np.r_[stiffness, 0] + np.r_[0, stiffness]
        base = _curve(model["base"])
        capacity = sum(2 * weight * curve[-1, 1] for _, curve, weight in contributions)
        capacity += area * base[-1, 1]
        result.update(depth_m=depth, capacity_limit_kN=float(capacity))

        def spring(w, curve):
            j = min(int(np.searchsorted(curve[:, 0], w, side="right")) - 1, len(curve) - 1)
            j = max(j, 0)
            if j == len(curve) - 1:
                return curve[-1, 1], 0.0
            slope = (curve[j + 1, 1] - curve[j, 1]) / (curve[j + 1, 0] - curve[j, 0])
            return curve[j, 1] + slope * (w - curve[j, 0]), slope

        def evaluate(w, load):
            shaft, tangent = np.zeros(n), np.zeros(n)
            for index, curve, weight in contributions:
                for node in (index, index + 1):
                    resistance, slope = spring(w[node], curve)
                    shaft[node] += weight * resistance
                    tangent[node] += weight * slope
            toe, slope = spring(w[-1], base)
            toe *= area
            tangent[-1] += area * slope
            force = stiffness * (w[:-1] - w[1:])
            residual = np.r_[force, 0] - np.r_[0, force] + shaft
            residual[-1] += toe
            residual[0] -= load
            return residual, tangent, shaft, toe, force

        w = np.zeros(n)
        for load in model["loads_kN"]:
            if cancelled():
                result["status"] = "cancelled"
                return result
            if load >= capacity and load > 0:
                result["diagnostics"].append(
                    "Resistance exhausted; no unique force-controlled solution"
                )
                return result
            increment, history = 0.0, []
            tolerance = settings["force_absolute_kN"] + settings["force_relative"] * load
            converged = False
            for iteration in range(settings["max_iterations"]):
                if cancelled():
                    result["status"] = "cancelled"
                    return result
                residual, tangent, shaft, toe, force = evaluate(w, load)
                norm = float(np.max(np.abs(residual)))
                history.append(
                    {"iteration": iteration, "residual_kN": norm, "increment_m": increment}
                )
                if (
                    norm <= tolerance
                    and increment <= settings["movement_m"]
                    and abs(float(sum(shaft) + toe - load)) <= tolerance
                ):
                    converged = True
                    break
                band = np.zeros((3, n))
                band[0, 1:] = -stiffness
                band[1] = diagonal + tangent
                band[2, :-1] = -stiffness
                delta = solve_banded((1, 1), band, -residual)
                if not np.isfinite(delta).all():
                    raise ValueError("Nonfinite Newton increment")
                accepted = False
                for backtrack in range(30):
                    scale = 0.5**backtrack
                    trial = w + scale * delta
                    if np.min(trial) < -1e-12:
                        continue
                    trial = np.maximum(trial, 0)
                    trial_norm = float(np.max(np.abs(evaluate(trial, load)[0])))
                    if trial_norm < norm or trial_norm <= tolerance:
                        increment = float(np.max(np.abs(trial - w)))
                        w, accepted = trial, True
                        break
                if not accepted:
                    break
            if not converged:
                result["diagnostics"].append(
                    {"load_kN": load, "reason": "Newton did not converge", "history": history}
                )
                return result
            transfer = []
            for index, curve, weight in contributions:
                for node in (index, index + 1):
                    t, _ = spring(w[node], curve)
                    transfer.append(
                        dict(
                            node=node,
                            depth_m=depth[node],
                            stress_kPa=float(t),
                            limit_kPa=float(curve[-1, 1]),
                            tributary_area_m2=float(weight),
                            mobilized_fraction=float(t / curve[-1, 1]) if curve[-1, 1] else None,
                        )
                    )
            result["steps"].append(
                {
                    "load_kN": load,
                    "head_m": float(w[0]),
                    "head_mm": float(w[0] * 1000),
                    "toe_m": float(w[-1]),
                    "toe_kN": float(toe),
                    "shaft_kN": float(sum(shaft)),
                    "equilibrium_error_kN": float(sum(shaft) + toe - load),
                    "displacement_m": w.tolist(),
                    "element_force_kN": force.tolist(),
                    "shaft_node_kN": shaft.tolist(),
                    "shaft_transfer": transfer,
                    "compatibility_error_m": float(np.max(np.abs(np.diff(w) + force / stiffness))),
                    "iterations": iteration,
                    "history": history,
                }
            )
        result["status"] = "converged"
    except (ValueError, KeyError, TypeError, ArithmeticError, np.linalg.LinAlgError) as error:
        result["diagnostics"].append(str(error))
    return result
