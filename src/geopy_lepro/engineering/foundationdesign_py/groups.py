"""Elastic head-flexibility interaction and rigid-cap compatibility. Pure SI data."""

import math

import numpy as np

METHOD = "elastic-group-interaction/1"
SCOPE = "EXPERIMENTAL immediate elastic group response; identical vertical bored piles"
EXCLUDED = (
    "lateral",
    "battered",
    "flexible_cap",
    "cyclic",
    "consolidation",
    "downdrag",
    "raft_contact",
    "time_dependent",
    "yielding",
    "layered_elasticity",
    "finite_boundary",
)
MISSING = (
    "Individual geotechnical resistance not assessed by this method",
    "Group/block resistance mechanisms not assessed; no efficiency factor supplied",
    "Structural pile and cap reinforcement/shear/punching/bending checks unavailable",
    "Serviceability acceptance criteria not assessed",
    "Consolidation and other time-dependent settlement omitted",
    "Independent validation and review required for reviewed use; see validation status",
)
REFERENCE = "Poulos & Mattes (1971), equations5–9; Elastic_Group_Interaction_v1.md"


def number(value, positive=False):
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError("Explicit finite numeric SI input required")
    if positive and value <= 0:
        raise ValueError("Positive value required")
    return float(value)


def provenance(value):
    if value.get("category") not in {"measured", "assumed", "correlated", "calibrated"}:
        raise ValueError("Explicit parameter provenance category required")
    for key in ("source", "uncertainty", "applicability"):
        if not isinstance(value.get(key), str) or not value[key].strip():
            raise ValueError("Parameter provenance missing: " + key)


def interaction_basis(m):
    """Exact factor applicability basis; comparison detects edits, does not infer factors."""
    return dict(
        piles=[
            {k: p[k] for k in ("uuid", "x_m", "y_m", "diameter_m", "length_m", "EA_kN")}
            for p in m["piles"]
        ],
        ground=m["ground"],
        model_key=m["model_key"],
        model_revision=m["model_revision"],
        water_key=m["water_key"],
        water_revision=m["water_revision"],
        reference=m["reference"],
    )


def validate(m):
    if m["units"] != dict(length="m", force="kN", stress="kPa", moment="kN m", rotation="rad"):
        raise ValueError("Explicit m/kN/kPa/kN m/rad required; no implicit conversion")
    for field in ("name", "group_id", "cap_id"):
        if not isinstance(m.get(field), str) or not m[field].strip():
            raise ValueError("Group name/ID and cap ID required")
    if m["cap_model"] != "rigid_free_standing" or m["pile_type"] != "circular_bored":
        raise ValueError("Only free-standing rigid cap with vertical circular bored piles")
    if set(m["excluded_conditions_absent"]) != set(EXCLUDED) or not all(
        v is True for v in m["excluded_conditions_absent"].values()
    ):
        raise ValueError("Confirm absence of every unsupported condition")
    r = m["reference"]
    for key in ("crs", "datum", "axes", "load_basis"):
        if not isinstance(r.get(key), str) or not r[key].strip() or r[key] == "unresolved":
            raise ValueError("Explicit reference declaration required: " + key)
    if r["axes"] != "right_handed_z_down" or r["coordinate_kind"] != "design":
        raise ValueError("Design Cartesian coordinates, right-handed z down required")
    for key in ("x_m", "y_m", "head_level_m"):
        number(r[key])
    g = m["ground"]
    if g["model"] != "homogeneous_elastic_halfspace":
        raise ValueError("Only homogeneous elastic half-space supported")
    number(g["Es_kPa"], True)
    if not 0 <= number(g["nu"]) <= 0.5:
        raise ValueError("Soil Poisson ratio outside0..0.5")
    provenance(g)
    k = number(m["isolated"]["stiffness_kN_per_m"], True)
    number(m["isolated"]["max_compression_kN"], True)
    provenance(m["isolated"])
    if m["isolated"]["includes_pile_elasticity"] is not True:
        raise ValueError("Isolated stiffness must include pile EA deformation; no double count")
    piles = m["piles"]
    if not 3 <= len(piles) <= 25 or len({p["uuid"] for p in piles}) != len(piles):
        raise ValueError("Select3..25 distinct pile UUIDs")
    if len({p["id"] for p in piles}) != len(piles):
        raise ValueError("Duplicate pile IDs")
    signatures = []
    for p in piles:
        for key in ("diameter_m", "length_m", "EA_kN"):
            number(p[key], True)
        for key in ("x_m", "y_m"):
            number(p[key])
        if type(p["design_revision"]) is not int or p["design_revision"] < 1:
            raise ValueError("Exact member design revision required")
        signatures.append((p["diameter_m"], p["length_m"], p["EA_kN"]))
    if len(set(signatures)) != 1:
        raise ValueError("Unequal pile geometry or EA unsupported")
    xy = np.array([[p["x_m"] - r["x_m"], p["y_m"] - r["y_m"]] for p in piles])
    a = np.column_stack((np.ones(len(piles)), xy[:, 1], -xy[:, 0]))
    if np.linalg.matrix_rank(a) != 3:
        raise ValueError("Non-collinear pile arrangement required for cap rotations")
    for i in range(len(piles)):
        for j in range(i):
            if np.linalg.norm(xy[i] - xy[j]) <= piles[i]["diameter_m"]:
                raise ValueError("Duplicate/overlapping pile centres or invalid spacing")
    inter = m["interaction"]
    provenance(inter)
    if not inter["evidence_ids"]:
        raise ValueError("Interaction parameter evidence attachment required")
    if inter["basis"] != interaction_basis(m):
        raise ValueError("Interaction geometry/ground/reference basis changed; reassess factors")
    raw = inter["alpha"]
    if len(raw) != len(piles) or any(len(row) != len(piles) for row in raw):
        raise ValueError("Full ordered pair interaction matrix required")
    for row in raw:
        for value in row:
            number(value)
    alpha = np.array(raw, dtype=float)
    if not np.array_equal(alpha, alpha.T) or not np.all(np.diag(alpha) == 1):
        raise ValueError("Reciprocal symmetric matrix with unit diagonal required")
    off = alpha[~np.eye(len(piles), dtype=bool)]
    if np.any(off < 0) or np.any(off >= 1):
        raise ValueError("Interaction factors require0<=alpha<1")
    np.linalg.cholesky(alpha)
    settings = m["settings"]
    for key in ("force_kN", "moment_kNm", "compatibility_m", "condition_limit"):
        number(settings[key], True)
    if not 1 < settings["condition_limit"] <= 1e12:
        raise ValueError("Condition limit must be greater than1 and at most1e12")
    if not 1 <= len(m["actions"]) <= 20:
        raise ValueError("1..20 explicit static actions required")
    if len({c["id"] for c in m["actions"]}) != len(m["actions"]):
        raise ValueError("Distinct action IDs required")
    for c in m["actions"]:
        number(c["V_kN"], True)
        for key in ("Mx_kNm", "My_kNm", "x_m", "y_m"):
            number(c[key])
        if not c["source"]:
            raise ValueError("Action source required")
    return a, alpha / k


def solve(m, cancelled=lambda: False):
    result = dict(
        method=METHOD,
        method_version="1",
        scope=SCOPE,
        status="failed",
        overall_assessment="incomplete",
        missing_checks=list(MISSING),
        cases=[],
        diagnostics=[],
        reference=REFERENCE,
    )
    try:
        a, f = validate(m)
        result["spacing"] = [
            dict(
                pile_a=p["id"],
                pile_b=q["id"],
                centre_m=math.hypot(p["x_m"] - q["x_m"], p["y_m"] - q["y_m"]),
                spacing_over_D=math.hypot(p["x_m"] - q["x_m"], p["y_m"] - q["y_m"])
                / p["diameter_m"],
            )
            for i, p in enumerate(m["piles"])
            for q in m["piles"][i + 1 :]
        ]
        settings = m["settings"]
        # Scale the rotational coordinates, avoiding dependence on absolute survey origin.
        scale = max(1.0, float(np.max(np.abs(a[:, 1:]))))
        transform = np.diag([1, 1 / scale, 1 / scale])
        aa = a @ transform
        for label, matrix in (("Interaction", f), ("Independent baseline", np.diag(np.diag(f)))):
            if cancelled():
                result["status"] = "cancelled"
                return result
            u = np.linalg.solve(matrix, aa)
            h = aa.T @ u
            condition = max(float(np.linalg.cond(matrix)), float(np.linalg.cond(h)))
            if condition > settings["condition_limit"]:
                raise ValueError("Ill-conditioned interaction/cap system")
            for action in m["actions"]:
                if cancelled():
                    result["status"] = "cancelled"
                    return result
                r = m["reference"]
                b = np.array(
                    [
                        action["V_kN"],
                        action["Mx_kNm"] + action["V_kN"] * (action["y_m"] - r["y_m"]),
                        action["My_kNm"] - action["V_kN"] * (action["x_m"] - r["x_m"]),
                    ]
                )
                d_scaled = np.linalg.solve(h, transform @ b)
                d = transform @ d_scaled
                p = u @ d_scaled
                w = matrix @ p
                errors = a.T @ p - b
                compatibility = float(np.max(np.abs(w - a @ d)))
                finite = np.isfinite(np.r_[p, w, d, errors]).all()
                converged = bool(
                    finite
                    and abs(errors[0]) <= settings["force_kN"]
                    and np.max(np.abs(errors[1:])) <= settings["moment_kNm"]
                    and compatibility <= settings["compatibility_m"]
                )
                tension = bool(np.any(p < 0))
                outside = bool(np.any(p > m["isolated"]["max_compression_kN"]))
                result["cases"].append(
                    dict(
                        model=label,
                        action=action["id"],
                        numerical_convergence=converged,
                        supported=converged and not tension and not outside,
                        tension_required=tension,
                        outside_linear_range=outside,
                        cap_m=float(d[0]),
                        theta_x_rad=float(d[1]),
                        theta_y_rad=float(d[2]),
                        applied=[float(v) for v in b],
                        residuals=errors.tolist(),
                        compatibility_m=compatibility,
                        iterations=1,
                        condition=condition,
                        piles=[
                            dict(
                                uuid=pile["uuid"],
                                id=pile["id"],
                                load_kN=float(load),
                                movement_m=float(move),
                            )
                            for pile, load, move in zip(m["piles"], p, w, strict=True)
                        ],
                    )
                )
        if all(c["supported"] for c in result["cases"]):
            result["status"] = "converged"
        else:
            result["diagnostics"].append(
                "Diagnostic signed results only: tension, working-range exceedance "
                "or residual failure; "
                "no clipping or redistribution"
            )
    except (KeyError, ValueError, TypeError, ArithmeticError, np.linalg.LinAlgError) as error:
        result["diagnostics"].append(str(error))
    return result
