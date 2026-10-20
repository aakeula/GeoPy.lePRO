"""Snapshot-to-table QA provider; no recalculation or mutable record reads."""

from .design_content import flatten


def quality_tables(activity):
    details = activity.snapshot.payload["details"]
    record = details.get("record", details)
    result = record.get("result", {})
    source = record.get("source_rows", [])
    evidence = result.get("evidence", [])
    issues = result.get("issues", [])
    tables = {
        "QA activity and assessment": [
            ["Field", "Stored value"],
            ["Operation", details.get("operation")],
            ["Readiness", result.get("readiness", "Not assessed")],
            ["Measurement status", result.get("status", "Not calculated")],
            ["Tolerance outcome", result.get("tolerance_outcome", "Not evaluated")],
            [
                "Engineering disposition",
                result.get("engineering_disposition", "Pending accountable review"),
            ],
            ["Execution", activity.execution_status.value],
            ["Review", activity.review_status.value],
            ["Freshness", activity.freshness_status.value],
            ["Certification", "DRAFT — no automatic foundation certification"],
            ["Source filename", record.get("filename")],
            ["Source SHA256", record.get("source_sha256")],
            ["Template version", record.get("template_version")],
            ["Mapping version", record.get("mapping_version")],
        ],
        "Warnings and missing evidence": [
            ["Category", "Finding"],
            *[["warning", v] for v in activity.warnings],
            *[["validation", v] for v in record.get("findings", [])],
            *[["calculation", v] for v in result.get("findings", [])],
            *[["missing evidence", v] for v in result.get("missing_evidence", [])],
            *[["unsupported", v] for v in result.get("unsupported_checks", [])],
        ],
        "Survey import rows": [
            [
                "Source row",
                "Original cells",
                "Mapped values",
                "Normalized metres",
                "Disposition",
                "Findings",
            ],
            *[
                [
                    r["row"],
                    r["original"],
                    r.get("mapped"),
                    r.get("normalized"),
                    r.get("decision"),
                    r.get("findings"),
                ]
                for r in source
            ],
        ],
        "Evidence register": [
            [
                "Category",
                "Evidence state",
                "Record UUID/revision",
                "Review/freshness",
                "Source / evidence details",
            ],
            *[
                [
                    e["category"],
                    e["state"],
                    str(e["uuid"]) + " / " + str(e["revision"]),
                    e["review"] + " / " + e["freshness"],
                    e["payload"],
                ]
                for e in evidence
            ],
        ],
        "Issue register": [
            [
                "Issue UUID/revision",
                "State",
                "Affected records/piles",
                "Responsible person",
                "Disposition/history",
            ],
            *[
                [
                    str(i["uuid"]) + " / " + str(i["revision"]),
                    i["state"],
                    i["payload"].get("affected_piles"),
                    i["payload"].get("responsible_person"),
                    i["payload"],
                ]
                for i in issues
            ],
        ],
        "Evidence timeline": [
            ["Field path", "Stored value"],
            *list(flatten(result.get("timeline", []))),
        ],
        "Measurements and tolerances": [
            ["Field path", "Stored value"],
            *list(flatten(result.get("measurements", {}))),
            *list(flatten(result.get("checks", []))),
            *list(flatten(result.get("inclination", {}))),
        ],
        "As-built schedule and design basis": [
            ["Field path", "Stored value"],
            *list(flatten(result.get("design_reference", {}))),
            *list(flatten(result.get("deviations", []))),
            *list(flatten(result.get("tolerance_profiles", []))),
        ],
        "Record inputs decisions and provenance": [
            ["Field path", "Stored value"],
            *list(
                flatten(
                    {
                        k: v
                        for k, v in record.items()
                        if k not in {"result", "tables", "source_rows"}
                    }
                )
            ),
        ],
        "Source revisions": [
            ["Source key", "UUID", "Revision", "Review", "Freshness"],
            *[
                [k, v["uuid"], v["revision"], v["review"], v["freshness"]]
                for k, v in details.get("dependency_snapshots", {}).items()
            ],
        ],
    }
    return tables
