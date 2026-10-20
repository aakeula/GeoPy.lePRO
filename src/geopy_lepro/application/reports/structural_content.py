"""Section report tables exclusively from stored snapshots."""

from geopy_lepro.application.reports.design_content import flatten


def structural_data(details):
    m = details.get("input", details.get("record", {}))
    if "input" in m:
        m = m["input"]
    return m, details.get("result", {}).get("cases", [])


def structural_tables(activity):
    d = activity.snapshot.payload["details"]
    m, variants = structural_data(d)
    tables = {
        "Scope and gates": [
            ["Field", "Stored value"],
            ["Scope", "EXPERIMENTAL generic circular strain compatibility; overall INCOMPLETE"],
            [
                "Structural acceptance",
                "DISABLED; no formal pass/fail or certified resistance envelope",
            ],
            ["Engineering review", "PENDING; independent structural reviewer not appointed"],
            [
                "Intended family",
                "Eurocode 2; edition pending; Annex/project provisions not adopted",
            ],
            ["Licensed provisions", "Not supplied; code-specific verification BLOCKED"],
            [
                "Missing checks",
                "Member stability, second order, restraint, SLS, durability, detailing, caps",
            ],
            [
                "Model",
                (
                    "Plane sections; perfect bond; compression-only concrete; "
                    "symmetric steel; explicit plateaus and limits"
                ),
            ],
            ["Equations", "epsilon=epsilon0+kappa*y; N=integral sigma dA; Mx=integral y*sigma dA"],
            [
                "Integration",
                (
                    "Exact piecewise circular segments; concrete bar holes removed; "
                    "centroid steel areas"
                ),
            ],
            [
                "Conventions",
                (
                    "Compression positive; y from section centroid; positive Mx "
                    "compresses positive y; kN/m/kPa"
                ),
            ],
            ["Reference", "Structural_Sections_v1; no standard adopted"],
            [
                "Execution / freshness",
                activity.execution_status.value + " / " + activity.freshness_status.value,
            ],
            *flatten(d.get("validation", m.get("validation", {}))),
            *flatten(d.get("review_notes", {})),
        ],
        "Section and basis inputs": [["Field", "Stored value"], *flatten(m)],
        "Source revisions": [
            ["Field", "Stored value"],
            *flatten(d.get("dependency_snapshots", {})),
        ],
        "Diagnostics": [
            ["Field", "Stored value"],
            *flatten(d.get("result", {}).get("diagnostics", [])),
        ],
    }
    for i, v in enumerate(variants, 1):
        r = v["result"]
        if i <= len(d.get("case_inputs", [])):
            tables[f"Variant input {i}"] = [
                ["Field", "Stored value"],
                *flatten(d["case_inputs"][i - 1]),
            ]
        tables[f"Strain boundary {i}"] = [
            ["N kN", "Mx kN m", "epsilon0", "kappa 1/m", "Strains admissible"],
            *[
                [
                    p["N_kN"],
                    p["Mx_kNm"],
                    p["epsilon0"],
                    p["curvature_per_m"],
                    p["admissible_strains"],
                ]
                for p in r.get("locus", [])
            ],
        ]
        tables[f"Action diagnostics {i}"] = [
            ["Field", "Stored value"],
            *flatten(r.get("actions", [])),
        ]
        tables[f"Limits and omissions {i}"] = [
            ["Field", "Stored value"],
            *flatten({k: v for k, v in r.items() if k not in {"actions", "locus"}}),
        ]
    return tables
