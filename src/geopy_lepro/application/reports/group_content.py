"""Group snapshot tables and plot data. No engineering calculations during exports."""

from geopy_lepro.application.reports.design_content import flatten


def group_tables(activity):
    d = activity.snapshot.payload["details"]
    m = d.get("input", d.get("record", {}))
    if "input" in m:
        m = m["input"]
    result = d.get("result", {})
    status = d.get("validation", m.get("validation", {})).get("method_status", {}).get("status", {})
    tables = {
        "Scope and status": [
            ["Field", "Stored value"],
            ["Scope", "EXPERIMENTAL immediate elastic group response; overall INCOMPLETE"],
            ["Engineering review", status.get("independent_review", "PENDING")],
            ["Engineering validation", status.get("engineering_validation", "not assessed")],
            [
                "Reviewed-use gate",
                "Recorded acceptance within scope"
                if status.get("reviewed_use")
                else "PENDING independent evidence and authorized scope/build-specific review",
            ],
            ["Acceptance", "Overall INCOMPLETE; numerical response is not engineering acceptance"],
            [
                "Omitted",
                "Consolidation/time effects, ultimate group/block resistance "
                "and structural cap checks",
            ],
            ["Reference", "Poulos & Mattes1971 equations5–9; Elastic_Group_Interaction_v1"],
            ["Equations", "w=FP=A d; A^T P=b; Fii=1/k; Fij=alphaij/k"],
            ["Axes", "Right-handed z down; w=w0+theta_x Y-theta_y X; Mx=sum(PY), My=-sum(PX)"],
            ["Execution", activity.execution_status.value],
            ["Freshness", activity.freshness_status.value],
            ["Local workflow review", activity.review_status.value],
            *flatten(d.get("validation", m.get("validation", {}))),
            *flatten(d.get("review_notes", {})),
        ],
        "Group inputs": [["Field", "Stored value"], *flatten(m)],
        "Dependencies": [["Field", "Stored value"], *flatten(d.get("dependency_snapshots", {}))],
        "Diagnostics and missing checks": [
            ["Field", "Stored value"],
            *flatten(result.get("diagnostics", [])),
        ],
    }
    for i, candidate in enumerate(result.get("cases", []), 1):
        r = candidate["result"]
        stored = d.get("case_inputs", [])
        if i <= len(stored):
            tables[f"Variant input {i}"] = [
                ["Field", "Stored value"],
                ["Variant", stored[i - 1]["label"]],
                *flatten(stored[i - 1]["model"]),
            ]
        tables[f"Cap response {i}"] = [
            ["Variant", "Model", "Action", "Cap m", "theta_x rad", "theta_y rad", "Supported"],
            *[
                [
                    candidate["candidate"],
                    c["model"],
                    c["action"],
                    c["cap_m"],
                    c["theta_x_rad"],
                    c["theta_y_rad"],
                    c["supported"],
                ]
                for c in r.get("cases", [])
            ],
        ]
        tables[f"Member response {i}"] = [
            ["Variant", "Model", "Action", "Pile ID", "UUID", "Load kN", "Movement m"],
            *[
                [
                    candidate["candidate"],
                    c["model"],
                    c["action"],
                    p["id"],
                    p["uuid"],
                    p["load_kN"],
                    p["movement_m"],
                ]
                for c in r.get("cases", [])
                for p in c["piles"]
            ],
        ]
        tables[f"Numerical evidence {i}"] = [
            ["Field", "Stored value"],
            *flatten(r.get("spacing", []), "/spacing"),
            *flatten(r.get("missing_checks", [])),
            *flatten(r.get("diagnostics", [])),
            *flatten([{k: v for k, v in c.items() if k != "piles"} for c in r.get("cases", [])]),
        ]
    return tables


def group_data(details):
    m = details.get("input", details.get("record", {}))
    if "input" in m:
        m = m["input"]
    return m, details.get("result", {}).get("cases", [])
