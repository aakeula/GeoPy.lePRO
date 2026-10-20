"""Immutable monitoring snapshots to literal tables; no calculation/repository reads."""

from .design_content import flatten


def monitoring_summary_tables(activity):
    """Bounded human summary; full literal tables remain available in CSV/XLSX."""
    tables = monitoring_tables(activity)
    record = activity.snapshot.payload["details"]["record"]
    result = record.get("result", {})
    if not result:
        return tables
    rows = result.get("rows", [])
    tables["Observations and movement"] = [
        [
            "Point",
            "UTC timestamp",
            "Raw reading",
            "Normalized reading",
            "Quality",
            "Source revision",
        ],
        *[
            [
                r["point_id"],
                r["timestamp"],
                str(r.get("reading")) + " " + r["raw_unit"],
                str(r["value"]) + " " + r["unit"],
                r["quality"],
                r["key"] + " / r" + str(r["revision"]),
            ]
            for r in rows
        ],
    ]
    tables["Movement intervals"] = [
        ["Point / epoch", "Change", "Interval rate", "Start / end / days", "Baseline version"],
        *[
            [
                r["point_id"] + " / " + r["timestamp"],
                str(r["change"]) + " " + r["unit"],
                str(r["rate"]) + " " + r["unit"] + "/day",
                str([r["interval_start"], r["interval_end"], r["interval_days"]]),
                (
                    r["baseline"]["key"]
                    + " / "
                    + r["baseline"]["version"]
                    + " / r"
                    + str(r["baseline"]["revision"])
                )
                if r["baseline"]
                else "not selected",
            ]
            for r in rows
        ],
    ]
    tables["Differential movement"] = [
        ["A minus B", "Aligned UTC epoch", "Change difference", "Unit", "Exact source revisions"],
        *[
            [
                r["a"] + " minus " + r["b"],
                r["timestamp"],
                r["value"],
                r["unit"],
                str(list(zip(r["sources"], r["revisions"], strict=True))),
            ]
            for r in result.get("differences", [])
        ],
    ]
    tables["Threshold assessments"] = [
        ["UTC epoch", "Value / unit", "Outcome", "Threshold/version/revision/review"],
        *[
            [
                a["timestamp"],
                str(a["value"]) + " " + a["threshold"]["unit"],
                a["result"] + (" / PROVISIONAL" if a["provisional"] else ""),
                a["threshold"]["key"]
                + " / "
                + a["threshold"]["version"]
                + " / r"
                + str(a["threshold"]["revision"])
                + " / "
                + a["review"],
            ]
            for a in result.get("assessments", [])
        ],
    ]
    tables["Threshold configuration"] = [
        ["Field", "Stored setting"],
        *list(flatten(record.get("input", {}).get("thresholds", []))),
    ]
    tables["Event and response register"] = [
        ["Event", "Category / state", "Condition", "Source / assessment epoch", "Response history"],
        *[
            [
                e["key"],
                e["category"] + " / " + e["status"],
                e["message"],
                str(e["source"])
                + " / "
                + str(e["source_revision"])
                + " / "
                + str(e["assessment"].get("timestamp", e["assessment"].get("due", "source epoch"))),
                e["history"],
            ]
            for e in record.get("event_register", [])
        ],
    ]
    tables["Setup provenance and revisions"] = [
        [
            "Point/revision",
            "Series and location",
            "Quantity/unit/sign",
            "CRS/datum/benchmark",
            "Evidence status",
        ],
        *[
            [
                key + " / r" + str(p["revision"]),
                p["series_id"] + " / " + str(p["location"]),
                p["quantity"] + " / " + p["unit"] + " / " + p["sign"],
                p["crs"] + " / " + p["datum"] + " / " + p["benchmark"],
                p["calibration_status"] + " / benchmark " + p["benchmark_stability"],
            ]
            for key, p in record.get("input", {}).get("points", {}).items()
        ],
        [
            "Full detail",
            "Immutable snapshot and CSV/XLSX",
            "No recalculation",
            "Explicit source revisions below",
            "No engineering acceptance",
        ],
    ]
    return tables


def monitoring_tables(activity):
    details = activity.snapshot.payload["details"]
    record = details.get("record", {})
    result = record.get("result", {})
    return {
        "Monitoring status": [
            ["Field", "Stored value"],
            ["Operation", details.get("operation")],
            ["Threshold assessment", result.get("threshold_status", "not processed")],
            ["Per-point threshold configuration", result.get("point_threshold_status", {})],
            ["As of UTC", result.get("as_of")],
            ["Review", activity.review_status.value],
            ["Freshness", activity.freshness_status.value],
            ["Import status", record.get("state")],
            ["Source filename", record.get("filename")],
            ["Source SHA256", record.get("source_sha256")],
            ["Template version", record.get("template_version")],
            ["Mapping version", record.get("mapping_version")],
            ["Included rows", record.get("included")],
            ["Excluded rows", record.get("excluded")],
            [
                "Conclusion",
                "Experimental measurement arithmetic only; no structural adequacy conclusion",
            ],
        ],
        "Observations and movement": [
            [
                "Point",
                "Timestamp",
                "Raw reading/unit",
                "Normalized value/unit",
                "Change from baseline",
                "Rate /day",
                "Interval start/end/days",
                "Quality",
                "Baseline revision",
                "Source and reference",
            ],
            *[
                [
                    r["point_id"],
                    r["timestamp"],
                    str(r.get("reading")) + " " + r.get("raw_unit", ""),
                    r.get("value"),
                    r.get("change"),
                    r.get("rate"),
                    [r.get("interval_start"), r.get("interval_end"), r.get("interval_days")],
                    r.get("quality"),
                    r.get("baseline"),
                    dict(
                        source=r.get("source"),
                        lineage=r.get("lineage"),
                        datum=r.get("reference_datum"),
                        sign=r.get("sign"),
                    ),
                ]
                for r in result.get("rows", [])
            ],
        ],
        "Differential movement": [
            [
                "A",
                "B",
                "Aligned UTC epoch",
                "A change minus B change",
                "Unit",
                "Source revisions and baseline",
            ],
            *[
                [
                    r["a"],
                    r["b"],
                    r["timestamp"],
                    r["value"],
                    r["unit"],
                    dict(sources=r["sources"], revisions=r["revisions"], baselines=r["baselines"]),
                ]
                for r in result.get("differences", [])
            ],
        ],
        "Threshold assessments": [
            [
                "UTC epoch",
                "Measured quantity",
                "Outcome",
                "Threshold revision",
                "Configuration and review",
            ],
            *[
                [
                    a["timestamp"],
                    a["value"],
                    a["result"],
                    str(a["threshold"]["key"]) + " / r" + str(a["threshold"]["revision"]),
                    a["threshold"],
                ]
                for a in result.get("assessments", [])
            ],
        ],
        "Event and response register": [
            ["Event", "Category", "Status", "Condition", "Assessment / response history"],
            *[
                [
                    e["key"],
                    e["category"],
                    e["status"],
                    e["message"],
                    dict(assessment=e["assessment"], history=e["history"]),
                ]
                for e in record.get("event_register", [])
            ],
        ],
        "Import validation and exclusions": [
            ["Source row", "Original cells", "Normalized cells", "Findings", "Excluded", "Reason"],
            *[
                [
                    r["row"],
                    r["original"],
                    r["normalized"],
                    r["findings"],
                    r["excluded"],
                    r["exclusion_reason"],
                ]
                for r in record.get("rows", [])
            ],
        ],
        "Warnings and assumptions": [
            ["Kind", "Text"],
            *[["warning", w] for w in activity.warnings],
            *[["assumption", w] for w in activity.assumptions],
        ],
        "Setup provenance and revisions": [
            ["Field path", "Stored value"],
            *list(
                flatten(
                    {
                        k: v
                        for k, v in record.items()
                        if k not in {"result", "rows", "tables", "event_register", "input"}
                    }
                )
            ),
            *list(flatten(record.get("input", {}).get("points", {}))),
            *list(flatten(record.get("input", {}).get("baselines", {}))),
        ],
        "Source revisions": [
            ["Key", "UUID", "Revision", "Review", "Freshness"],
            *[
                [k, d["uuid"], d["revision"], d["review"], d["freshness"]]
                for k, d in details.get("dependency_snapshots", {}).items()
            ],
        ],
    }
