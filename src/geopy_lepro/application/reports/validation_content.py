"""Immutable validation dossier/register tables, never an approval calculation."""

from geopy_lepro.application.reports.design_content import flatten


def validation_tables(activity):
    record = activity.snapshot.payload["details"]["record"]
    rows = [
        [
            "Method / version",
            "Scope",
            "Software verification",
            "Engineering validation",
            "Independent review",
            "Restrictions / outstanding",
        ]
    ]
    for item in record.get("packages", []):
        package, status = item["package"], item["status"]
        rows.append(
            [
                package["method_id"] + " / " + package["method_version"],
                package["scope"],
                status["software_verification"],
                status["engineering_validation"],
                status["independent_review"],
                str(status["restrictions"] + status["outstanding_requirements"]),
            ]
        )
    registered = {
        (p["package"]["method_id"], p["package"]["method_version"])
        for p in record.get("packages", [])
    }
    for method in record.get("inventory", []):
        if (method["method_id"], method["version"]) in registered:
            continue
        status = method["status"]
        rows.append(
            [
                method["method_id"] + " / " + method["version"],
                method["scope"],
                status["software_verification"],
                status["engineering_validation"],
                status["independent_review"],
                "; ".join(status["outstanding_requirements"]),
            ]
        )
    tables = {
        "Validation register": rows,
    }
    # Keep each decision/run in its own table so the common PDF summary row limit
    # cannot hide reviewer identity, findings or restrictions behind raw input arrays.
    events = record.get("history", [])
    if not events:
        events = [dict(kind=activity.activity_type, payload=record)]
    for index, event in enumerate(events, 1):
        payload = event["payload"]
        metadata = {k: v for k, v in payload.items() if k != "method_basis"}
        if event.get("kind") == "validation:package":
            metadata = {k: v for k, v in metadata.items() if k != "benchmarks"}
        table = [
            ["Field", "Stored value"],
            *flatten({k: v for k, v in event.items() if k != "payload"}),
        ]
        for key, value in metadata.items():
            if value in ([], {}):
                table.append([key, str(value)])
            else:
                table.extend(flatten(value, key))
        tables["Evidence event " + str(index)] = table
    tables["Dossier evidence and history"] = [["Field", "Stored value"], *flatten(record)]
    return tables
