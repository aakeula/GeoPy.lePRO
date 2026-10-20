"""Immutable construction activity content; no calculation or file operations."""

from .design_content import flatten


def construction_tables(activity):
    details = activity.snapshot.payload["details"]
    record = details.get("record", {})
    result = details.get("result", {})
    tables = {
        "Construction activity": [
            ["Field", "Recorded value"],
            ["Operation", details.get("operation")],
            ["Pile UUID", details.get("pile_uuid", record.get("pile_uuid"))],
            ["Review", activity.review_status.value],
            ["Freshness", activity.freshness_status.value],
            ["Execution", activity.execution_status.value],
            ["Acceptance", "Not automatically assessed"],
            [
                "Depth plot",
                result.get("depth_plot_status", "Unavailable for this record-entry activity"),
            ],
        ],
        "Warnings and findings": [
            ["Type", "Recorded finding"],
            *[["Warning", v] for v in activity.warnings],
            *[["Missing/contradictory", v] for v in record.get("findings", [])],
            *[["Diagnostic", v] for v in result.get("diagnostics", [])],
        ],
        "Stored input": [["Field path", "Original value"], *list(flatten(record))],
        "Design references": [
            ["Field path", "Recorded design revision"],
            *list(flatten(details.get("design_reference", record.get("planned", {})))),
        ],
        "Sources and revisions": [
            ["Key", "UUID", "Revision", "Review", "Freshness"],
            *[
                [k, v["uuid"], v["revision"], v["review"], v["freshness"]]
                for k, v in details.get("dependency_snapshots", {}).items()
            ],
        ],
    }
    if result:
        tables["Equations and units"] = [
            ["Method equation/definition"],
            *[[v] for v in result.get("equations", [])],
        ]
        tables["Reconciliation m3"] = [
            ["Quantity", "Stored value"],
            *[[k, v] for k, v in result.get("volumes", {}).items()],
            *[[k, v] for k, v in result.get("comparison", {}).items()],
        ]
        tables["Ticket ledger"] = [
            [
                "Ticket",
                "Delivered m3",
                "Rejected m3",
                "Returned m3",
                "Unplaced m3",
                "Net available m3",
                "Allocated m3",
                "Unallocated m3",
            ],
            *[
                [
                    t["ticket_id"],
                    t["delivered"],
                    t["rejected"],
                    t["returned"],
                    t["unplaced"],
                    t["available_m3"],
                    t["allocated_m3"],
                    t["unallocated_m3"],
                ]
                for t in result.get("tickets", [])
            ],
        ]
        tables["Allocations"] = [
            ["Ticket", "Allocation ID", "Pile UUID", "Placed m3", "Allocation reason"],
            *[
                [t["ticket_id"], a["allocation_id"], a["pile_uuid"], a["placed_m3"], a["reason"]]
                for t in result.get("tickets", [])
                for a in t["allocations"]
            ],
        ]
        tables["Synchronized consumption"] = [
            [
                "Time",
                "Concrete level m",
                "Depth below selected top m",
                "Cumulative m3",
                "Reference",
                "Source",
            ],
            *[
                [
                    p["time"],
                    p["level_m"],
                    p["depth_m"],
                    p["cumulative_m3"],
                    p["measurement_reference"],
                    p["source"],
                ]
                for p in result.get("curve", [])
            ],
        ]
    return tables
