"""Stored import snapshots to literal CSV/XLSX; no parsing or validation reruns."""

import json

from geopy_lepro.infrastructure.importers.files import write_tables

from .reportlab_pdf import ReportLabRenderer


class ActivityRenderer:
    renderer_id = "geopy-activity-renderer"
    renderer_version = "1"

    def __init__(self):
        self.pdf = ReportLabRenderer()

    def render(self, request, report_id, generated_at, output, cancelled):
        if request.format == "zip":
            from .evidence_bundle import render_bundle

            return render_bundle(self, request, report_id, generated_at, output, cancelled)
        if request.format == "pdf":
            return self.pdf.render(request, report_id, generated_at, output, cancelled)
        if request.format in {"png", "svg"}:
            from .investigation_figures import render_figure

            return render_figure(request, report_id, generated_at, output, cancelled)
        activity = request.activity
        details = activity.snapshot.payload["details"]
        from geopy_lepro.application.projects.contracts import encode_activity

        provenance = [
            ["GeoPy.lePRO activity", "Value"],
            ["report_id", str(report_id)],
            ["generated_at", generated_at.isoformat()],
            ["report_revision", request.report_revision],
            ["activity_snapshot_sha256", activity.snapshot.sha256],
        ]
        for key, value in json.loads(encode_activity(activity)).items():
            if key == "snapshot":
                continue  # Snapshot is registered; row values have separate literal cells below.
            provenance.append(
                [
                    key,
                    json.dumps(value, ensure_ascii=False)
                    if isinstance(value, (list, dict))
                    else value,
                ]
            )
        if activity.module in {
            "investigation",
            "ground_model",
            "design",
            "settlement",
            "group",
            "structural",
            "pit",
            "construction",
            "static_test",
            "quality",
            "monitoring",
            "validation_reviews",
        }:
            from geopy_lepro.application.reports.construction_content import construction_tables
            from geopy_lepro.application.reports.design_content import design_tables
            from geopy_lepro.application.reports.group_content import group_tables
            from geopy_lepro.application.reports.investigation_content import investigation_tables
            from geopy_lepro.application.reports.monitoring_content import monitoring_tables
            from geopy_lepro.application.reports.pit_content import pit_tables
            from geopy_lepro.application.reports.quality_content import quality_tables
            from geopy_lepro.application.reports.settlement_content import settlement_tables
            from geopy_lepro.application.reports.static_test_content import static_test_tables
            from geopy_lepro.application.reports.structural_content import structural_tables
            from geopy_lepro.application.reports.validation_content import validation_tables

            tables = (
                monitoring_tables(activity)
                if activity.module == "monitoring"
                else structural_tables(activity)
                if activity.module == "structural"
                else group_tables(activity)
                if activity.module == "group"
                else validation_tables(activity)
                if activity.module == "validation_reviews"
                else
                pit_tables(activity)
                if activity.module == "pit"
                else
                settlement_tables(activity)
                if activity.module == "settlement"
                else quality_tables(activity)
                if activity.module == "quality"
                else static_test_tables(activity)
                if activity.module == "static_test"
                else construction_tables(activity)
                if activity.module == "construction"
                else design_tables(activity)
                if activity.module == "design"
                else investigation_tables(activity)
            )
            dictionary = [["Table", "Column", "Definition"]]
            for name, rows in tables.items():
                for header in rows[0] if rows else []:
                    dictionary.append(
                        [
                            name,
                            header,
                            "Stored " + str(header) + "; units in header/record/provenance; "
                            "blank is missing, never inferred zero",
                        ]
                    )
            write_tables(
                output,
                {"Provenance": provenance, "Column definitions": dictionary, **tables},
                cancelled,
            )
            return
        if activity.module != "imports":
            from geopy_lepro.application.reports.design_content import flatten

            write_tables(
                output,
                {
                    "Provenance": provenance,
                    "Activity snapshot": [["Field path", "Stored value"], *list(flatten(details))],
                    "Column definitions": [
                        ["Column", "Definition"],
                        ["Field path", "Slash-separated immutable snapshot field path"],
                        [
                            "Stored value",
                            "Literal recorded value; units/status/source preserved in provenance",
                        ],
                    ],
                },
                cancelled,
            )
            return
        for key in (
            "batch_id",
            "dataset",
            "filename",
            "source_sha256",
            "sheet",
            "template_version",
            "validator_version",
            "completion_status",
            "row_count",
            "included_count",
            "excluded_count",
            "rejected_count",
            "commit_error",
        ):
            provenance.append([key, details.get(key, "Not recorded")])
        for key, value in details.get("config", {}).items():
            if key not in {"decisions", "mapping"}:
                provenance.append([key, value])
        mapping = [
            ["Target field", "Source column"],
            *list(details.get("config", {}).get("mapping", {}).items()),
        ]
        findings = [
            [
                "Source row",
                "Disposition",
                "Findings",
                "Exclusion/correction reason",
                "Field / original column",
                "Original value",
                "Normalized value / correction",
                "Expected revision",
            ]
        ]
        for row in details.get("rows", []):
            findings.append(
                [
                    row["row"],
                    "excluded" if row["excluded"] else "rejected" if row["errors"] else "included",
                    "; ".join(row["errors"]),
                    row["reason"],
                    "Row summary",
                    "",
                    "",
                    row["expected_revision"],
                ]
            )
            for field, value in row["raw"].items():
                findings.append([row["row"], "original", "", "", field, value, ""])
            for field, value in row["normalized"].items():
                findings.append(
                    [
                        row["row"],
                        "normalized",
                        "",
                        "",
                        field,
                        "<blank>" if value is None else value,
                        row["edits"].get(field, ""),
                    ]
                )
        findings.append(
            [
                "Batch findings",
                details.get("completion_status"),
                "; ".join(details.get("errors", [])),
            ]
        )
        write_tables(
            output,
            {
                "Provenance": provenance,
                "Mapping": mapping,
                "Validation rows": findings,
                "Column definitions": [
                    ["Column", "Definition"],
                    ["Source row", "Original sheet row; batch findings are labelled separately"],
                    [
                        "Disposition",
                        "Included/excluded/rejected or literal/normalized field record",
                    ],
                    ["Findings", "Recorded validation diagnostics; not rerun during export"],
                    ["Exclusion/correction reason", "Explicit operator decision, when supplied"],
                    ["Field / original column", "Mapped field or original source column"],
                    ["Original value", "Literal evidence; blank and zero remain distinct"],
                    [
                        "Normalized value / correction",
                        "Stored conversion/correction; units in provenance",
                    ],
                    ["Expected revision", "Optimistic concurrency revision at validation"],
                ],
            },
            cancelled,
        )
