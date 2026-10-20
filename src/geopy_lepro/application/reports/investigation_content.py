"""Immutable snapshot-to-table provider. No formulas, renderers or external I/O."""

import json


def investigation_tables(activity):
    details = activity.snapshot.payload["details"]
    result = details.get("result", {})
    tables = {
        "Activity": [
            ["Field", "Recorded value"],
            ["Operation", details.get("operation")],
            ["Scenario", details.get("scenario")],
            ["Label", details.get("label", "Unreviewed input / local attribution only")],
            ["Calculation status", result.get("status", "Not a calculation")],
            ["Method", result.get("method", "ground-model-record-review v1")],
            ["Diagnostics", "; ".join(result.get("diagnostics", []))],
        ]
    }
    tables["Method and assumptions"] = [
        ["Type", "Value"],
        *[["Equation", text] for text in result.get("equations", [])],
        *[["Reference", text] for text in result.get("references", [])],
        *[["Warning", text] for text in activity.warnings],
        *[["Assumption", text] for text in activity.assumptions],
    ]

    def flatten(value, path=""):
        if isinstance(value, dict):
            for key, child in value.items():
                yield from flatten(child, path + "/" + str(key))
        elif isinstance(value, list):
            for index, child in enumerate(value):
                yield from flatten(child, path + "/" + str(index))
        else:
            yield [path, value]

    tables["Explicit input configuration"] = [
        ["Input path / recorded units", "Original recorded value"],
        *flatten(details.get("input", details.get("record", {}))),
    ]
    tables["Source evidence"] = [
        ["Evidence path", "Recorded value"],
        *flatten(details.get("source_evidence", details.get("borehole", {}))),
    ]
    dependencies = details.get("dependency_snapshots", {})
    tables["Input revisions"] = [
        ["Record key", "UUID", "Revision", "Review", "Freshness", "Source SHA-256"]
    ]
    for key, item in dependencies.items():
        lineage = item.get("payload", {}).get("lineage", {})
        tables["Input revisions"].append(
            [
                key,
                item["uuid"],
                item["revision"],
                item["review"],
                item["freshness"],
                lineage.get("source_sha256", "Not file-derived"),
            ]
        )
    tests = result.get("tests", [])
    if result.get("method") == "spt-explicit-v1" and not tests:
        tests = [{"test": "Selected test", "result": result}]
    if tests:
        tables["SPT raw increments"] = [
            [
                "Test",
                "Increment",
                "Depth (m)",
                "Penetration (recorded unit)",
                "Unit",
                "Blows",
                "Status",
                "Refusal note",
            ]
        ]
        tables["SPT calculation steps"] = [["Test", "Step", "Value", "Source / assumptions"]]
        tables["SPT results"] = [
            ["Test", "Depth (m)", "Raw N", "N60", "N1_60", "Completeness", "Diagnostics"]
        ]
        for test in tests:
            value = test["result"]
            for row in value.get("raw", {}).get("increments", []):
                tables["SPT raw increments"].append(
                    [
                        test["test"],
                        row.get("increment"),
                        row.get("depth"),
                        row.get("penetration"),
                        row.get("length_unit"),
                        row.get("blows"),
                        row.get("status"),
                        row.get("refusal_note"),
                    ]
                )
            for step in value.get("steps", []):
                tables["SPT calculation steps"].append(
                    [test["test"], step["step"], step["value"], step["basis"]]
                )
            tables["SPT results"].append(
                [
                    test["test"],
                    test.get("depth_m"),
                    value.get("raw_n"),
                    value.get("n60"),
                    value.get("n1_60"),
                    value.get("status"),
                    "; ".join(value.get("diagnostics", [])),
                ]
            )
    if result.get("method") == "stress-hydrostatic-1d-v1":
        tables["Stress profile"] = [
            ["Depth (m, down)", "Elevation (m)", "Total (kPa)", "Pore (kPa)", "Effective (kPa)"],
            *[
                [
                    r[key]
                    for key in ("depth_m", "elevation_m", "total_kPa", "pore_kPa", "effective_kPa")
                ]
                for r in result.get("rows", [])
            ],
        ]
        tables["Stress contributions"] = [
            [
                "Evaluation depth (m)",
                "Layer",
                "Top (m)",
                "Bottom (m)",
                "Above water (m)",
                "Below water (m)",
                "Moist gamma (kN/m3)",
                "Sat gamma (kN/m3)",
                "Contribution (kPa)",
            ]
        ]
        for row in result.get("segments", []):
            for segment in row["contributions"]:
                tables["Stress contributions"].append(
                    [
                        row["depth_m"],
                        *[
                            segment[key]
                            for key in (
                                "layer",
                                "top_m",
                                "bottom_m",
                                "above_water_m",
                                "below_water_m",
                                "gamma_moist_kN_m3",
                                "gamma_sat_kN_m3",
                                "contribution_kPa",
                            )
                        ],
                    ]
                )
    model = details.get("model_snapshot", details.get("record", {}))
    if model.get("layers"):
        tables["Layer schedule"] = [
            [
                "Layer",
                "Top (recorded unit)",
                "Bottom (recorded unit)",
                "Unit",
                "Boundary type",
                "Boundary interpretation",
                "Evidence links",
            ]
        ]
        tables["Parameter schedule"] = [
            [
                "Layer",
                "Parameter UUID",
                "Name",
                "Category",
                "Value",
                "Unit",
                "Source",
                "Uncertainty",
                "Notes",
                "Stress selection",
                "Estimate",
                "Evidence links",
            ]
        ]
        for layer in model["layers"]:
            tables["Layer schedule"].append(
                [
                    layer["id"],
                    layer["top"],
                    layer["bottom"],
                    model["length_unit"],
                    layer.get("boundary_kind"),
                    layer.get("boundary_notes"),
                    "; ".join(layer.get("links", [])),
                ]
            )
            for parameter in layer.get("parameters", []):
                tables["Parameter schedule"].append(
                    [
                        layer["id"],
                        *[
                            parameter.get(key)
                            for key in (
                                "id",
                                "name",
                                "category",
                                "value",
                                "unit",
                                "source",
                                "uncertainty",
                                "notes",
                                "stress_role",
                                "estimate",
                            )
                        ],
                        "; ".join(parameter.get("links", [])),
                    ]
                )
    water = details.get(
        "water_snapshot",
        details.get("record", {}) if details.get("record", {}).get("model_key") else {},
    )
    if water:
        tables["Groundwater scenario"] = [
            ["Field", "Recorded value"],
            *[
                [
                    key,
                    json.dumps(value, ensure_ascii=False)
                    if isinstance(value, (dict, list))
                    else value,
                ]
                for key, value in water.items()
                if key not in {"dependencies"}
            ],
        ]
    if details.get("operation") == "borehole_log":
        rows = details.get("rows", [])
        columns = sorted({key for row in rows for key in row})
        tables["Borehole observations"] = [
            columns,
            *[[row.get(key) for key in columns] for row in rows],
        ]
    if details.get("operation", "").startswith("review_"):
        tables["Review decision"] = [
            ["Field", "Value"],
            ["Previous review", details.get("previous_review")],
            ["Decision", model.get("review_state")],
            ["Local reviewer", model.get("reviewed_by")],
            ["Reason", model.get("review_reason")],
            ["Findings", "; ".join(model.get("findings", []))],
        ]
    return tables
