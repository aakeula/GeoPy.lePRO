"""Generic plane-section mechanics. No adopted code factors or acceptance decisions."""

import copy
import math

import numpy as np
from scipy.optimize import minimize, root

from .actions import convert, prepare_action, text
from .actions import number as strict_number

METHOD = "circular-explicit-strain-section/1"
MISSING = (
    "Adopted standard edition, National Annex/project provisions and licensed clauses",
    "Independent structural validation and authorized review",
    "Member stability, second-order effects and soil restraint",
    "Serviceability, durability, detailing and pile-cap checks",
    "Biaxial, cyclic, confinement and time-dependent effects",
)


def number(value, name):
    try:
        return strict_number(value)
    except ValueError as error:
        raise ValueError(name + ": " + str(error)) from error


def positive(value, name):
    v = number(value, name)
    if v <= 0:
        raise ValueError(name + " must be positive")
    return v


def validate(m):
    if m["scope"] != "circular_rc_static_uniaxial" or m["units"] != "m_kN_kPa":
        raise ValueError("Only circular RC static uniaxial analysis in m/kN/kPa supported")
    text(m["name"])
    text(m["geometry_source"])
    r = positive(m["diameter_m"], "diameter") / 2
    if not 0.01 <= r <= 10:
        raise ValueError("Radius outside numerical guard .01–10m")
    for key in ("concrete", "steel"):
        p = m[key]
        if p["model"] != "elastic_perfectly_plastic":
            raise ValueError("Only explicit elastic-perfectly-plastic laws implemented")
        if p["category"] not in {"measured", "assumed", "correlated", "calibrated"}:
            raise ValueError("Explicit material provenance category required")
        for field in ("source", "uncertainty", "applicability"):
            if not isinstance(p[field], str) or not p[field].strip():
                raise ValueError("Material " + field + " required")
        e = positive(p["E_kPa"], key + " modulus")
        f = positive(p["plateau_kPa"], key + " plateau stress")
        limit = positive(p["limit_strain"], key + " limit strain")
        if not f / e <= limit <= 0.1:
            raise ValueError("Limit must be >= yield strain and <= .1 numerical guard")
    bars = m["bars"]
    if not isinstance(bars, list) or not 2 <= len(bars) <= 100:
        raise ValueError("2–100 explicit bars required")
    ids = set()
    for i, b in enumerate(bars):
        if not isinstance(b["id"], str) or not b["id"].strip() or b["id"] in ids:
            raise ValueError("Unique nonblank bar IDs required")
        ids.add(b["id"])
        x, y = number(b["x_m"], "bar x"), number(b["y_m"], "bar y")
        rb = positive(b["diameter_m"], "bar diameter") / 2
        if math.hypot(x, y) + rb >= r:
            raise ValueError("Bar circle must be strictly inside concrete circle")
        for other in bars[:i]:
            if math.hypot(x - other["x_m"], y - other["y_m"]) <= (rb + other["diameter_m"] / 2):
                raise ValueError("Overlapping or touching bars unsupported")
    if max(b["y_m"] for b in bars) - min(b["y_m"] for b in bars) < r * 1e-6:
        raise ValueError("At least two distinct reinforcement y-levels required")
    for bar in bars:
        if not any(
            abs(other["x_m"] + bar["x_m"]) < 1e-10
            and abs(other["y_m"] - bar["y_m"]) < 1e-10
            and abs(other["diameter_m"] - bar["diameter_m"]) < 1e-10
            for other in bars
        ):
            raise ValueError(
                "Reinforcement must be mirror symmetric about the y-axis; biaxial "
                "response unsupported"
            )
    settings = m["settings"]
    for field, lo, hi in (("edge_subdivisions", 4, 200), ("max_iterations", 10, 1000)):
        v = settings[field]
        if type(v) is not int or not lo <= v <= hi:
            raise ValueError(f"{field} must be integer {lo}–{hi}")
    for field in ("optimizer_tolerance", "N_tolerance_kN", "M_tolerance_kNm"):
        positive(settings[field], field)
    if max(settings["N_tolerance_kN"], settings["M_tolerance_kNm"]) > 0.1:
        raise ValueError("Equilibrium tolerance numerical guard: maximum0.1kN /0.1kNm")
    if settings["optimizer_tolerance"] > 1e-6:
        raise ValueError("Optimizer tolerance too loose; maximum1e-6")
    if not isinstance(m["actions"], list) or not 1 <= len(m["actions"]) <= 20:
        raise ValueError("1–20 fully attributed action pairs required")
    actions = [dict(prepare_action(a), id=a["id"]) for a in m["actions"]]
    ref = m["section_reference"]
    text(ref["id"])
    text(ref["system"])
    for action in m["actions"]:
        target = action["target_reference"]
        if target["system"] != ref["system"] or any(
            convert(target[k], target["unit"], "length") != convert(ref[k], ref["unit"], "length")
            for k in ("x", "y")
        ):
            raise ValueError(
                "Actions must be transferred to the explicitly identified section centroid"
            )
    if len({a["id"] for a in actions}) != len(actions):
        raise ValueError("Duplicate action identifiers")
    return actions


def _primitives(u, r):
    t = max(-1.0, min(1.0, u / r))
    root = math.sqrt(max(0.0, 1 - t * t))
    return np.array(
        (
            r * r * (t * root + math.asin(t)),
            -2 * r**3 * root**3 / 3,
            r**4 * (math.asin(t) - t * (1 - 2 * t * t) * root) / 4,
        )
    )


def _concrete_circle(r, cy, e0, k, material):
    """Exact moments of a piecewise-linear stress law over a circular region."""
    lo, hi = cy - r, cy + r
    limits = [lo, hi]
    e, f = material["E_kPa"], material["plateau_kPa"]
    if k != 0:
        limits += [(strain - e0) / k for strain in (0.0, f / e) if lo < (strain - e0) / k < hi]
    limits.sort()
    n, moment = 0.0, 0.0
    for a, b in zip(limits[:-1], limits[1:], strict=True):
        strain = e0 + k * (a + b) / 2
        if strain <= 0:
            continue
        intercept, slope = (f, 0.0) if strain >= f / e else (e * e0, e * k)
        area, q, inertia = _primitives(b - cy, r) - _primitives(a - cy, r)
        local_intercept = intercept + slope * cy
        force = local_intercept * area + slope * q
        n += force
        moment += cy * force + local_intercept * q + slope * inertia
    return n, moment


def response(m, epsilon0, curvature_per_m):
    """Signed resultants at a supplied strain plane; validation belongs at entry."""
    e0, k = number(epsilon0, "epsilon0"), number(curvature_per_m, "curvature")
    r = m["diameter_m"] / 2
    n, moment = _concrete_circle(r, 0.0, e0, k, m["concrete"])
    steel = []
    s = m["steel"]
    for b in m["bars"]:
        rb, y = b["diameter_m"] / 2, b["y_m"]
        cn, cm = _concrete_circle(rb, y, e0, k, m["concrete"])
        strain = e0 + k * y
        stress = max(-s["plateau_kPa"], min(s["plateau_kPa"], s["E_kPa"] * strain))
        force = math.pi * rb**2 * stress
        n += force - cn
        moment += y * force - cm
        steel.append(
            dict(
                id=b["id"],
                y_m=y,
                strain=strain,
                stress_kPa=stress,
                force_kN=force,
                yielded=abs(strain) >= s["plateau_kPa"] / s["E_kPa"],
            )
        )
    concrete_max = e0 + abs(k) * r
    admissible = concrete_max <= m["concrete"]["limit_strain"] + 1e-10 and all(
        abs(b["strain"]) <= s["limit_strain"] + 1e-10 for b in steel
    )
    return dict(
        N_kN=float(n),
        Mx_kNm=float(moment),
        epsilon0=e0,
        curvature_per_m=k,
        concrete_extreme_strains=[e0 - k * r, e0 + k * r],
        bars=steel,
        admissible_strains=admissible,
    )


def _domain(m):
    r, ec, es = m["diameter_m"] / 2, m["concrete"]["limit_strain"], m["steel"]["limit_strain"]
    a, b = [[1.0, -1.0], [1.0, 1.0]], [ec, ec]
    for bar in m["bars"]:
        y = bar["y_m"] / r
        a.extend(([1.0, y], [-1.0, -y]))
        b.extend((es, es))
    a, b = np.array(a), np.array(b)
    vertices = []
    for i in range(len(b)):
        for j in range(i):
            matrix = a[[i, j]]
            if abs(np.linalg.det(matrix)) < 1e-12:
                continue
            x = np.linalg.solve(matrix, b[[i, j]])
            if np.max(a @ x - b) <= 1e-12 and all(np.linalg.norm(x - v) > 1e-10 for v in vertices):
                vertices.append(x)
    if len(vertices) < 3:
        raise ValueError("Unbounded or degenerate strain domain")
    centre = np.mean(vertices, axis=0)
    vertices.sort(key=lambda v: math.atan2(v[1] - centre[1], v[0] - centre[0]))
    return a, b, vertices


def solve(m, cancelled=lambda: False):
    actions = validate(m)
    a, b, vertices = _domain(m)
    r, settings = m["diameter_m"] / 2, m["settings"]
    locus = []
    for i, v in enumerate(vertices):
        nxt = vertices[(i + 1) % len(vertices)]
        for j in range(settings["edge_subdivisions"]):
            if cancelled():
                raise RuntimeError("Section calculation cancelled")
            x = v + (nxt - v) * j / settings["edge_subdivisions"]
            q = response(m, float(x[0]), float(x[1] / r))
            locus.append({k: v for k, v in q.items() if k != "bars"})
    locus.append(copy.deepcopy(locus[0]))
    ec = m["concrete"]["limit_strain"]
    # Scaling is numerical conditioning only, never a resistance/utilization formula.
    ns = max(1.0, max(abs(p["N_kN"]) for p in locus))
    ms = max(1.0, max(abs(p["Mx_kNm"]) for p in locus))
    centre = np.mean(vertices, axis=0)
    matches = []
    for action in actions:
        target = np.array([action["N_kN"], action["Mx_kNm"]])

        def residual(x, target=target):
            if cancelled():
                raise RuntimeError("Section calculation cancelled")
            q = response(m, float(x[0] * ec), float(x[1] * ec / r))
            return (np.array([q["N_kN"], q["Mx_kNm"]]) - target) / [ns, ms]

        attempts = []
        best, best_error = None, float("inf")
        for seed in [np.zeros(2), centre, *[(v + centre) / 2 for v in vertices]]:
            opt = minimize(
                lambda x: float(residual(x) @ residual(x)),
                seed / ec,
                method="SLSQP",
                constraints=[dict(type="ineq", fun=lambda x: b / ec - a @ x)],
                options=dict(
                    maxiter=settings["max_iterations"], ftol=settings["optimizer_tolerance"]
                ),
            )
            error = float(np.linalg.norm(residual(opt.x)))
            attempts.append(
                dict(
                    iterations=int(opt.nit),
                    optimizer_success=bool(opt.success),
                    message=str(opt.message),
                    normalized_residual=error,
                )
            )
            if error < best_error:
                best, best_error = opt, error
            q = response(m, float(best.x[0] * ec), float(best.x[1] * ec / r))
            if (
                q["admissible_strains"]
                and abs(q["N_kN"] - target[0]) <= settings["N_tolerance_kN"]
                and abs(q["Mx_kNm"] - target[1]) <= settings["M_tolerance_kNm"]
            ):
                break
        # Refine equilibrium after constrained minimization. An unconstrained root
        # is retained only when its strain plane lies in the declared domain.
        try:
            refined = root(
                residual,
                best.x,
                method="hybr",
                options=dict(
                    xtol=settings["optimizer_tolerance"], maxfev=settings["max_iterations"]
                ),
            )
            refined_error = float(np.linalg.norm(residual(refined.x)))
            trial = response(m, float(refined.x[0] * ec), float(refined.x[1] * ec / r))
            attempts.append(
                dict(
                    algorithm="hybr equilibrium refinement",
                    evaluations=int(refined.nfev),
                    optimizer_success=bool(refined.success),
                    message=str(refined.message),
                    normalized_residual=refined_error,
                    admissible_strains=trial["admissible_strains"],
                )
            )
            if trial["admissible_strains"] and refined_error < best_error:
                best = refined
        except ValueError as error:
            attempts.append(dict(algorithm="hybr equilibrium refinement", error=str(error)))
        q = response(m, float(best.x[0] * ec), float(best.x[1] * ec / r))
        q["concrete_profile"] = [
            dict(
                y_m=float(y),
                strain=float(q["epsilon0"] + q["curvature_per_m"] * y),
                stress_kPa=float(
                    max(
                        0.0,
                        min(
                            m["concrete"]["plateau_kPa"],
                            m["concrete"]["E_kPa"] * (q["epsilon0"] + q["curvature_per_m"] * y),
                        ),
                    )
                ),
            )
            for y in np.linspace(-r, r, 31)
        ]
        dn, dm = q["N_kN"] - target[0], q["Mx_kNm"] - target[1]
        matched = (
            q["admissible_strains"]
            and abs(dn) <= settings["N_tolerance_kN"]
            and abs(dm) <= settings["M_tolerance_kNm"]
        )
        matches.append(
            dict(
                action=action,
                response=q,
                residual_N_kN=dn,
                residual_M_kNm=dm,
                matched=bool(matched),
                attempts=attempts,
                interpretation="Numerical equilibrium only; no structural pass/fail",
            )
        )
    return dict(
        method=METHOD,
        method_version="1",
        status="converged" if all(q["matched"] for q in matches) else "unresolved",
        overall_assessment="incomplete",
        locus=locus,
        strain_vertices=[v.tolist() for v in vertices],
        actions=matches,
        missing_checks=list(MISSING),
        code_specific_verification="blocked pending approved basis",
        diagnostics=[
            "EXPERIMENTAL strain-boundary response locus, not a certified envelope",
            "Analytical circle-segment integration; concentrated steel areas",
            "No material or action factors supplied by this method",
        ],
    )
