"""Stored PIT snapshots to tables and plot specifications; no signal processing."""

from geopy_lepro.application.reports.design_content import flatten


def pit_result(details):
    return details.get(
        "result", details.get("record", {}).get("processing_snapshot", {}).get("result", {})
    )


def pit_tables(activity):
    details = activity.snapshot.payload["details"]
    record = details.get("record", {})
    result = pit_result(details)
    setup = details.get("setup", record.get("processing_snapshot", {}).get("setup", {}))
    metadata = {
        k: v
        for k, v in record.items()
        if k not in {"tables", "source_rows", "impacts", "processing_snapshot"}
    }
    tables = {
        "Assessment": [
            ["Field", "Value"],
            ["Scope", "EXPERIMENTAL low-strain pulse echo; solid uncapped concrete"],
            ["Engineering validation", "PENDING specialist/field evidence"],
            ["Acceptance", "Not assessed; absent toe is inconclusive, not failure"],
            [
                "Standard status",
                "ASTM D5882-16 withdrawn 2025; exact contractual adoption separate",
            ],
            ["Execution", activity.execution_status.value],
            ["Review", activity.review_status.value],
            ["Freshness", activity.freshness_status.value],
            *flatten(metadata),
            *flatten(setup, "/test_and_calibration"),
        ],
        "Processing settings": [
            ["Field", "Stored setting"],
            *flatten(
                details.get("input", record.get("processing_snapshot", {}).get("input", {})).get(
                    "profile", {}
                )
            ),
        ],
        "Interpretation and candidates": [
            ["Field", "Stored value"],
            *flatten(result.get("interpretation_basis", {})),
            *flatten(result.get("reflections", [])),
        ],
        "Quality findings": [
            ["Field", "Finding"],
            *flatten(record.get("findings", [])),
            *flatten(record.get("quality_findings", [])),
            *flatten(result.get("findings", [])),
        ],
        "Repeatability": [
            ["First", "Second", "Correlation", "Diagnostic", "Warning"],
            *[
                [v["first"], v["second"], v["correlation"], v["diagnostic"], v["warning"]]
                for v in result.get("repeatability", [])
            ],
        ],
    }
    tables["Processing sequence"] = [
        ["Step", "Stored operation"],
        *[[i + 1, v] for i, v in enumerate(result.get("sequence", []))],
    ]
    tables["Input revisions"] = [
        ["Record key", "UUID", "Revision", "Freshness", "Review"],
        *[
            [
                k,
                d.get("uuid"),
                d.get("revision"),
                d.get("current_freshness", d.get("freshness")),
                d.get("review"),
            ]
            for k, d in details.get("dependency_snapshots", {}).items()
        ],
    ]
    raw = details.get("input", {}).get(
        "impacts",
        record.get(
            "impacts", record.get("processing_snapshot", {}).get("input", {}).get("impacts", [])
        ),
    )
    for i, impact in enumerate(raw, 1):
        processed = next((p for p in result.get("impacts", []) if p["id"] == impact["id"]), None)
        tables[f"Raw impact {i}"] = [
            [
                "Sample index",
                "Time (source unit)",
                "Measured value (source unit)",
                "Time unit",
                "Raw unit",
                "Source row",
            ],
            *[
                [
                    index,
                    t,
                    v,
                    impact["time_unit"],
                    impact["raw_unit"],
                    impact.get("lineage", [{}] * len(impact["time"]))[j].get("row"),
                ]
                for j, (index, t, v) in enumerate(
                    zip(impact["sample_index"], impact["time"], impact["value"], strict=True)
                )
            ],
        ]
        if processed:
            tables[f"Processed impact {i}"] = [
                [
                    "Sample array index",
                    "Relative time s",
                    "Unamplified velocity m/s",
                    "Gain",
                    "Displayed velocity m/s",
                ],
                *[
                    [j, t, v, g, d]
                    for j, (t, v, g, d) in enumerate(
                        zip(
                            processed["relative_time_s"],
                            processed["unamplified_velocity_m_s"],
                            processed["gain"],
                            processed["displayed_velocity_m_s"],
                            strict=True,
                        )
                    )
                ],
            ]
            tables[f"Diagnostics impact {i}"] = [
                ["Field", "Stored value"],
                *flatten(
                    {
                        k: v
                        for k, v in processed.items()
                        if k
                        in {
                            "id",
                            "position",
                            "signal_type",
                            "raw_si_unit",
                            "baseline_coefficients",
                            "sos",
                            "edge_samples",
                            "findings",
                            "noise_proxy_ratio",
                            "time_zero_s",
                        }
                    }
                ),
            ]
    tables["Source row validation"] = [
        ["Sheet row", "Original values", "Issues"],
        *[[r["row"], str(r["original"]), str(r["issues"])] for r in record.get("source_rows", [])],
    ]
    return tables


def pit_plot_specs(details, impact_id=None):
    result = pit_result(details)
    impacts = result.get("impacts", [])
    if not impacts:
        return []
    p = next((i for i in impacts if i["id"] == impact_id), impacts[0])
    t = p["relative_time_s"]
    specs = [
        dict(
            title=p["id"] + " raw and baseline-corrected motion",
            x="Time from selected zero (s)",
            y=p["raw_si_unit"],
            series=[
                dict(label="Measured raw (SI)", x=t, y=p["raw_si"]),
                dict(label="Explicit baseline corrected", x=t, y=p["baseline_corrected_si"]),
            ],
        ),
        dict(
            title=p["id"] + " processed velocity",
            x="Time from selected zero (s)",
            y="Velocity (m/s)",
            series=[
                dict(label="Unamplified", x=t, y=p["unamplified_velocity_m_s"]),
                dict(label="Displayed; explicit gain", x=t, y=p["displayed_velocity_m_s"]),
            ],
        ),
        dict(
            title="Repeat impacts; user-zero aligned, no averaging",
            x="Time from selected zero (s)",
            y="Unamplified velocity (m/s)",
            series=[
                dict(
                    label=i["id"] + " / " + i["position"],
                    x=i["relative_time_s"],
                    y=i["unamplified_velocity_m_s"],
                )
                for i in impacts
            ],
        ),
    ]
    if p.get("estimated_depth_m"):
        pairs = [
            (d, v)
            for d, v in zip(p["estimated_depth_m"], p["displayed_velocity_m_s"], strict=True)
            if d is not None
        ]
        specs.append(
            dict(
                title="Estimated depth; assumed speed, NOT toe/defect",
                x="Estimated depth (m)",
                y="Displayed velocity (m/s)",
                series=[
                    dict(
                        label="Wave-speed dependent estimate",
                        x=[d for d, v in pairs],
                        y=[v for d, v in pairs],
                    )
                ],
            )
        )
    candidates = [r for r in result.get("reflections", []) if r["impact_id"] == p["id"]]
    if candidates:
        for j, r in enumerate(candidates, 1):
            specs[1]["series"].append(
                dict(
                    label=f"Candidate {j} (unidentified)",
                    x=[r["delay_s"]],
                    y=[p["displayed_velocity_m_s"][r["sample"]]],
                )
            )
        specs.append(
            dict(
                title="User candidates / wave-speed sensitivity",
                x="Candidate estimated depth (m)",
                y="Candidate number (no diagnosis)",
                series=[
                    dict(
                        label=label,
                        x=[r[key] for r in candidates],
                        y=list(range(1, len(candidates) + 1)),
                    )
                    for key, label in (
                        ("low_speed_depth_m", "Low c"),
                        ("candidate_depth_m", "Nominal c"),
                        ("high_speed_depth_m", "High c"),
                    )
                ],
            )
        )
    intervals = []
    edge = p["edge_samples"]
    if edge:
        intervals.extend(
            [
                dict(start=t[0], end=t[edge - 1], label="Filter edge uncertainty"),
                dict(start=t[-edge], end=t[-1], label="Filter edge uncertainty"),
            ]
        )
    for interval in result.get("interpretation_basis", {}).get("unobservable_intervals", []):
        if interval["impact_id"] == p["id"]:
            intervals.append(
                dict(
                    start=interval["start_s"],
                    end=interval["end_s"],
                    label="Unobservable: " + interval["reason"],
                )
            )
    for spec in specs[:2]:
        spec["uncertain_intervals"] = intervals
    return specs


def pit_summary_tables(activity):
    """PDF display subset only; full precision and every sample remain in tabular exports."""
    tables = pit_tables(activity)
    summary = {}
    details = activity.snapshot.payload["details"]
    result = pit_result(details)
    raw = details.get("input", {}).get(
        "impacts",
        details.get("record", {})
        .get("processing_snapshot", {})
        .get("input", {})
        .get("impacts", []),
    )
    for name, rows in tables.items():
        chosen = rows
        if name.startswith(("Raw impact ", "Processed impact ")) and len(rows) > 14:
            impact_number = int(name.rsplit(" ", 1)[-1]) - 1
            impact_id = raw[impact_number]["id"] if impact_number < len(raw) else None
            indices = {0, 1, 2, len(rows) - 2, len(rows) - 3}
            for marker in result.get("reflections", []):
                if marker["impact_id"] == impact_id:
                    indices.update(
                        range(
                            max(0, marker["sample"] - 2), min(len(rows) - 1, marker["sample"] + 3)
                        )
                    )
            chosen = [rows[0]] + [rows[j + 1] for j in sorted(indices)]
            summary[name + " display policy"] = [
                ["PDF display policy"],
                [
                    f"Selected samples only from {len(rows) - 1} recorded samples. "
                    "Complete full-precision data and lineage in CSV/XLSX and "
                    "immutable snapshot. Display numbers rounded to 8 significant figures."
                ],
            ]
        elif name == "Source row validation" and len(rows) > 14:
            issues = [r for r in rows[1:] if r[2] not in {"[]", ""}]
            chosen = [rows[0]] + (issues[:20] if issues else rows[1:4] + rows[-3:])
            summary["Validation display policy"] = [
                ["PDF display policy"],
                [
                    "Representative rows / first 20 issues only; every original and "
                    "normalized row remains in CSV/XLSX and snapshot."
                ],
            ]
        summary[name] = [
            [format(v, ".8g") if isinstance(v, float) else v for v in row] for row in chosen
        ]
    return summary
