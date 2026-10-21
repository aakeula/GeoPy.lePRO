"""Stored design snapshots to tables. No solver calls, engineering formulas or I/O."""

import json


def flatten(value, path=""):
    if isinstance(value, dict):
        for key, child in value.items():
            yield from flatten(child, path + "/" + str(key))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            yield from flatten(child, path + "/" + str(index))
    else:
        yield [path, value]


def design_tables(activity):
    details = activity.snapshot.payload["details"]
    result = details.get("result", {})
    record = details.get("input", {}).get("design", details.get("record", {}))
    tables = {
        "Assessment": [
            ["Field", "Stored value"],
            ["Operation", details.get("operation")],
            ["Job state", details.get("state", "Saved input")],
            ["Execution", activity.execution_status.value],
            ["Review", activity.review_status.value],
            ["Freshness", activity.freshness_status.value],
            ["Overall assessment", "incomplete"],
            ["Formal code verification", "blocked; no independently accepted profile"],
            ["Serviceability", "Settlement assessment not implemented"],
            ["Structural assessment", "Not implemented within this capacity activity"],
            ["Activity scope", "Capacity only; separate experimental settlement/section results "
             "do not automatically satisfy formal acceptance"],
            ["Scenario", details.get("scenario")],
            ["Diagnostics", "; ".join(result.get("diagnostics", record.get("findings", [])))],
        ]
    }
    tables["Required scope and warnings"] = [
        ["Type", "Recorded value"],
        *[["Warning", v] for v in activity.warnings],
        *[["Unavailable/unresolved", v] for v in activity.unsupported_capabilities],
        *[["Reference", v] for v in result.get("references", details.get("references", []))],
    ]
    tables["Equations and assumptions"] = [
        ["Recorded method equation / assumption"],
        *[[value] for value in result.get("equations", [])],
        *[[value] for value in activity.assumptions],
    ]
    tables["Geometry construction and material"] = [
        ["Recorded input / units", "Value"],
        *flatten(record.get("pile", {}), "/pile"),
        ["length_unit", record.get("length_unit")],
        *flatten(record.get("material", {}), "/material"),
        *flatten(record.get("construction", {}), "/construction"),
    ]
    tables["Method coefficients and limits"] = [
        ["Method field / explicit units", "Value"],
        *flatten(record.get("layer_methods", []), "/shaft_methods"),
        *flatten(record.get("base", {}), "/base_method"),
    ]
    tables["Independent factor configuration"] = [
        ["Field / explicit units", "Value"],
        *flatten(record.get("factor_profile", {})),
        *flatten(record.get("basis", {}), "/basis"),
    ]
    tables["Recorded input and basis"] = [
        ["Input path / explicit units", "Recorded value"],
        *flatten(details.get("input", record)),
        *flatten(details.get("comparison"), "/comparison"),
        *flatten(details.get("basis_snapshot", {}), "/adopted_project_basis"),
    ]
    tables["Input revisions"] = [
        ["Source key", "UUID", "Revision", "Review/freshness", "Original file SHA256"]
    ]
    tables["Source row lineage"] = [["Source key", "Lineage field", "Recorded value"]]
    for key, snapshot in details.get("dependency_snapshots", {}).items():
        lineage = snapshot.get("payload", {}).get("lineage", {})
        tables["Input revisions"].append(
            [
                key,
                snapshot["uuid"],
                snapshot["revision"],
                snapshot["review"] + "/" + snapshot["freshness"],
                lineage.get("source_sha256", "Not file-derived"),
            ]
        )
        for path, value in flatten(lineage):
            tables["Source row lineage"].append([key, path, value])
    tables["Candidates"] = [
        ["Candidate", "Diameter(m)", "Toe depth(m)", "Execution", "Overall assessment"]
    ]
    tables["Unfactored resistance"] = [["Candidate", "Shaft(kN)", "Base(kN)", "Total(kN)"]]
    tables["Shaft contributions"] = [
        ["Candidate", "Layer/interval(m)", "Area(m2)", "Mean qs(kPa)", "Shaft(kN)", "Disposition"]
    ]
    tables["Stress and cap trace"] = [
        [
            "Candidate",
            "Interval(m)",
            "Effective top(kPa)",
            "Effective bottom(kPa)",
            "Raw qs top/bottom(kPa)",
            "Limit(kPa)",
        ]
    ]
    tables["Complete segment trace"] = [["Candidate", "Field path", "Stored value"]]
    tables["Base resistance trace"] = [["Candidate", "Field / units in name", "Stored value"]]
    tables["Action components"] = [
        ["Candidate", "Action", "Permanent(kN)", "Variable(kN)", "Other(kN)", "Source"]
    ]
    tables["Independent characteristic inputs"] = [
        ["Candidate", "Shaft(kN)", "Base(kN)", "Sandbox design R(kN)", "Status"]
    ]
    tables["Factor arithmetic only"] = [
        [
            "Candidate",
            "Action / combination",
            "E_sandbox(kN)",
            "R_sandbox(kN)",
            "Ratio",
            "Arithmetic outcome",
        ]
    ]
    tables["Weighted action terms"] = [
        ["Candidate", "Action/combination", "Component", "Weighted term(kN)"]
    ]
    tables["Governing sandbox case"] = [["Candidate", "Action", "Combination", "Ratio", "Scope"]]
    tables["Candidate diagnostics"] = [["Candidate", "Finding / unresolved assessment"]]
    for case in result.get("cases", []):
        name, r = case["candidate"], case["result"]
        geometry = r.get("geometry", {})
        tables["Candidates"].append(
            [
                name,
                geometry.get("diameter_m"),
                geometry.get("toe_depth_m"),
                r.get("status"),
                "incomplete",
            ]
        )
        resistance = r.get("resistance", {})
        tables["Unfactored resistance"].append(
            [
                name,
                *[
                    resistance.get(k)
                    for k in ("shaft_unfactored_kN", "base_unfactored_kN", "total_unfactored_kN")
                ],
            ]
        )
        for segment in r.get("segments", []):
            interval = f"{segment['top_m']} to {segment['bottom_m']}"
            tables["Shaft contributions"].append(
                [
                    name,
                    segment["layer"] + " / " + interval,
                    segment["area_m2"],
                    segment["mean_q_kPa"],
                    segment["shaft_kN"],
                    segment["disposition"],
                ]
            )
            tables["Stress and cap trace"].append(
                [
                    name,
                    interval,
                    segment["effective_top_kPa"],
                    segment["effective_bottom_kPa"],
                    f"{segment['raw_q_top_kPa']} / {segment['raw_q_bottom_kPa']}",
                    segment["limit_kPa"],
                ]
            )
        tables["Complete segment trace"].extend(
            [name, path, value] for path, value in flatten(r.get("segments", []))
        )
        tables["Base resistance trace"].extend(
            [name, key, json.dumps(value) if isinstance(value, list) else value]
            for key, value in r.get("base", {}).items()
        )
        for action in r.get("actions", []):
            tables["Action components"].append(
                [
                    name,
                    action["id"],
                    *[action[k] for k in ("permanent", "variable", "other")],
                    action["source"],
                ]
            )
        factors = r.get("factor_arithmetic", {})
        tables["Independent characteristic inputs"].append(
            [
                name,
                factors.get("characteristic_shaft_kN"),
                factors.get("characteristic_base_kN"),
                factors.get("design_resistance_kN"),
                factors.get("status", "unavailable"),
            ]
        )
        for value in factors.get("cases", []):
            tables["Factor arithmetic only"].append(
                [
                    name,
                    value["action"] + " / " + value["combination"],
                    value["demand_kN"],
                    value["resistance_kN"],
                    value["ratio"],
                    value["arithmetic_only"],
                ]
            )
        for value in factors.get("cases", []):
            tables["Weighted action terms"].extend(
                [name, value["action"] + "/" + value["combination"], key, term]
                for key, term in value["terms_kN"].items()
            )
        governing = factors.get("governing")
        if governing:
            tables["Governing sandbox case"].append(
                [
                    name,
                    governing["action"],
                    governing["combination"],
                    governing["ratio"],
                    "Supplied geometry-scoped characteristic values only; "
                    "not formal code verification",
                ]
            )
        for finding in [
            *r.get("diagnostics", []),
            *r.get("warnings", []),
            *r.get("unsupported_checks", []),
            *factors.get("diagnostics", []),
        ]:
            tables["Candidate diagnostics"].append([name, finding])
    return tables
