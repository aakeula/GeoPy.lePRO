"""Static-test report tables from immutable activity data, never rerunning a method."""

import json

from .design_content import flatten


def static_test_tables(activity):
    details = activity.snapshot.payload["details"]
    result = details.get("result", {})
    record = details.get("record", {})
    request = details.get("input", {})
    setup = request.get("setup", record if record.get("test_id") else {})
    rows = request.get("readings", record.get("rows", []))
    findings = result.get("findings", record.get("findings", []))
    tables = {
        "Assessment": [
            ["Field", "Recorded value"],
            ["Operation", details.get("operation")],
            ["Execution", activity.execution_status.value],
            [
                "Execution completeness",
                result.get("execution_completeness", "Record validation only"),
            ],
            ["Review", activity.review_status.value],
            ["Freshness", activity.freshness_status.value],
            ["Configured checks", result.get("acceptance_outcome", "Not evaluated")],
            [
                "Engineering acceptance",
                "Pending explicit accountable review; no automatic foundation acceptance",
            ],
            ["Import state", record.get("state")],
            ["Import ready", record.get("ready")],
            ["Source filename", record.get("filename")],
            ["Source SHA256", record.get("source_sha256")],
            ["Source sheet", record.get("sheet")],
            ["Template version", record.get("template_version")],
            ["Mapping version", record.get("mapping_version")],
            ["Validator version", record.get("validator_version")],
        ],
        "Warnings and findings": [
            ["Severity", "Reading/source row", "Finding"],
            *[["warning", "", w] for w in activity.warnings],
            *[
                [
                    f.get("severity", "error"),
                    f.get("reading_id", f.get("row", "")),
                    f.get("message", ""),
                ]
                if isinstance(f, dict)
                else ["error", "", f]
                for f in findings
            ],
        ],
        "Setup and references": [
            ["Field", "Original value"],
            *list(
                flatten(
                    {
                        k: v
                        for k, v in setup.items()
                        if k
                        not in {
                            "design_snapshot",
                            "installation_snapshot",
                            "instruments",
                            "schedule",
                        }
                    }
                )
            ),
        ],
        "Calibration evidence": [
            [
                "Instrument",
                "Kind",
                "Unit / positive direction",
                "Status",
                "Valid from",
                "Valid until",
                "Original attachment",
            ],
            *[
                [
                    i.get("id"),
                    i.get("kind"),
                    str(i.get("unit")) + " / " + str(i.get("positive")),
                    i.get("calibration_status"),
                    i.get("valid_from"),
                    i.get("valid_until"),
                    i.get("calibration_attachment_id"),
                ]
                for i in setup.get("instruments", [])
            ],
        ],
        "Loading schedule": [
            [
                "Stage",
                "Event",
                "Target load / unit",
                "Load tolerance",
                "Min hold seconds",
                "Source",
            ],
            *[
                [
                    s.get("id"),
                    s.get("event"),
                    str(s.get("target_load")) + " " + str(s.get("load_unit")),
                    s.get("load_tolerance"),
                    s.get("minimum_hold_seconds"),
                    s.get("source"),
                ]
                for s in setup.get("schedule", [])
            ],
        ],
        "Original raw readings": [
            [
                "Reading ID",
                "Timestamp",
                "Stage/event/branch",
                "Raw load / unit / source",
                "Raw gauge channels",
                "Reference / control / interruptions",
                "Source lineage",
            ],
            *[
                [
                    r.get("id"),
                    r.get("timestamp"),
                    "/".join(str(r.get(k, "")) for k in ("stage", "event", "branch")),
                    str(r.get("load"))
                    + " "
                    + str(r.get("load_unit"))
                    + " / "
                    + str(r.get("load_source")),
                    json.dumps(
                        {
                            g: dict(
                                value=v,
                                unit=r.get("instrument_basis", {}).get(g, {}).get("unit"),
                                positive=r.get("instrument_basis", {}).get(g, {}).get("positive"),
                            )
                            for g, v in r.get("gauges", {}).items()
                        }
                    ),
                    str(r.get("reference"))
                    + " / "
                    + str(r.get("control_observations", ""))
                    + " / "
                    + str(r.get("interruption", "")),
                    json.dumps(r.get("lineage", {})),
                ]
                for r in rows
            ],
        ],
        "Source revisions": [
            ["Key", "UUID", "Revision", "Review", "Freshness"],
            *[
                [k, v["uuid"], v["revision"], v["review"], v["freshness"]]
                for k, v in details.get("dependency_snapshots", {}).items()
            ],
        ],
    }
    if record.get("source_rows"):
        tables["Import row dispositions"] = [
            ["Source row", "Excluded", "Reason", "Original cells", "Mapped reading"],
            *[
                [
                    r.get("row"),
                    r.get("excluded"),
                    r.get("reason"),
                    json.dumps(r.get("original")),
                    json.dumps(r.get("mapped")),
                ]
                for r in record["source_rows"]
            ],
        ]
    tables["Processing selections"] = [
        ["Setting path", "Recorded value"],
        *list(
            flatten(
                request.get("settings", record if not rows else record.get("configuration", {}))
            )
        ),
    ]
    tables["Processed observations"] = [
        [
            "Reading",
            "Load kN",
            "Representative mm",
            "Raw normalized gauges mm",
            "Corrected gauges mm",
            "Elapsed / stage seconds",
            "Corrections",
        ],
        *[
            [
                p["id"],
                p["load_kN"],
                p.get("settlement_mm"),
                json.dumps(p.get("raw_gauges_mm")),
                json.dumps(p.get("corrected_gauges_mm")),
                str(p.get("elapsed_seconds")) + " / " + str(p.get("stage_elapsed_seconds")),
                json.dumps(p.get("corrections", [])),
            ]
            for p in result.get("processed", [])
        ],
    ]
    tables["Observed results"] = [
        ["Observed quantity", "Value"],
        *[[k, v] for k, v in result.get("observed", {}).items()],
    ]
    tables["Hold coverage"] = [
        [
            "Stage",
            "Observed seconds",
            "Required seconds",
            "Reading count",
            "Target kN",
            "Tolerance kN",
        ],
        *[
            [
                p.get(k)
                for k in (
                    "stage",
                    "observed_seconds",
                    "minimum_seconds",
                    "readings",
                    "target_kN",
                    "tolerance_kN",
                )
            ]
            for p in result.get("stages", [])
        ],
    ]
    tables["Creep definitions and values"] = [
        ["Stage", "Selected pair", "t1 / t2 seconds", "Delta mm", "mm/min", "mm/log10 cycle"],
        *[
            [
                p["stage"],
                p["start_id"] + "/" + p["end_id"],
                str(p["t1_seconds"]) + "/" + str(p["t2_seconds"]),
                p["movement_mm"],
                p["rate_mm_per_min"],
                p["log_cycle_mm"],
            ]
            for p in result.get("creep", [])
        ],
    ]
    tables["Interpretation outcomes"] = [
        [
            "Method/version",
            "Outcome",
            "Interpreted load kN",
            "Observed/extrapolated distinction",
            "Diagnostics",
        ],
        *[
            [
                str(m.get("method")) + "/" + str(m.get("method_version")),
                m.get("outcome"),
                m.get("load_kN"),
                "EXTRAPOLATED asymptote"
                if m.get("method") == "chin_kondner"
                else "Fitted yield"
                if m.get("method") == "de_beer"
                else "Interpolated criterion; not ultimate capacity",
                json.dumps(m.get("diagnostics", [])),
            ]
            for m in result.get("interpretations", [])
        ],
    ]
    for index, method in enumerate(result.get("interpretations", []), 1):
        tables[f"Method {index} details"] = [
            ["Method field path", "Stored value"],
            *list(flatten(method)),
        ]
    tables["Configured project checks"] = [
        ["Field path", "Stored decision"],
        *list(flatten(result.get("configured_checks", []))),
    ]
    tables["Design comparison"] = [
        ["Field path", "Stored reference / limitation"],
        *list(
            flatten(
                result.get(
                    "design_comparison",
                    {"settlement_prediction": "Settlement prediction not implemented"},
                )
            )
        ),
    ]
    return tables
