"""Offline ReportLab renderer with packaged TrueType fonts and paginated text."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from uuid import UUID
from xml.sax.saxutils import escape

import reportlab
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from geopy_lepro.application.reports.contracts import ActivityReportRequest, ReportCancelled


def _summary_cell(value):
    text = str(value if value is not None else "<blank>")
    if len(text) > 1200:
        return text[:1200] + (
            " [PDF SUMMARY EXCERPT; full literal value in CSV/XLSX and immutable snapshot]"
        )
    return text


class ReportLabRenderer:
    renderer_id = "reportlab-pdf"
    renderer_version = reportlab.Version

    def __init__(self) -> None:
        fonts = Path(reportlab.__file__).parent / "fonts"
        # These fonts ship with ReportLab and are explicitly included in the bundle.
        if "GeoPyVera" not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont("GeoPyVera", str(fonts / "Vera.ttf")))
            pdfmetrics.registerFont(TTFont("GeoPyVeraBold", str(fonts / "VeraBd.ttf")))

    def render(
        self,
        request: ActivityReportRequest,
        report_id: UUID,
        generated_at: datetime,
        output: Path,
        cancelled: Callable[[], bool],
    ) -> None:
        def check_cancelled() -> None:
            if cancelled():
                raise ReportCancelled("Report generation cancelled; no report was registered")

        check_cancelled()
        activity = request.activity
        body = ParagraphStyle(
            "GeoPyBody",
            fontName="GeoPyVera",
            fontSize=9,
            leading=13,
            spaceAfter=5,
            alignment=TA_LEFT,
            splitLongWords=True,
        )
        heading = ParagraphStyle(
            "GeoPyHeading",
            parent=body,
            fontName="GeoPyVeraBold",
            fontSize=12,
            leading=16,
            spaceBefore=12,
            spaceAfter=6,
            keepWithNext=True,
        )
        title = ParagraphStyle(
            "GeoPyTitle",
            parent=heading,
            fontSize=19,
            leading=24,
            spaceBefore=0,
        )
        warning = ParagraphStyle(
            "GeoPyWarning",
            parent=body,
            fontName="GeoPyVeraBold",
            textColor=colors.HexColor("#893b15"),
        )
        story = []

        def text(value: object, style: ParagraphStyle = body) -> None:
            check_cancelled()
            safe = escape(str(value)).replace("\n", "<br/>")
            story.append(Paragraph(safe, style))

        def section(label: str, values: tuple[str, ...]) -> None:
            text(label, heading)
            for value in values or ("None recorded",):
                text(value)

        text("GeoPy.lePRO", title)
        text(request.title, heading)
        text(
            f"{activity.review_status.value.upper()} | "
            f"{activity.freshness_status.value.upper()} | "
            f"{activity.execution_status.value.upper()}",
            warning,
        )
        for value in activity.warnings:
            text(value, warning)
        text("Captured activity", heading)
        for label, value in (
            ("Project", f"{activity.project_code} - {activity.project_name}"),
            ("Project ID", activity.project_id),
            ("Module", activity.module),
            ("Activity type", activity.activity_type),
            ("Activity ID", activity.activity_id),
            ("Entity IDs", ", ".join(activity.entity_ids) or "None"),
            ("Completed at", activity.completed_at.isoformat()),
            ("Author", activity.author),
            ("Input revision", activity.input_revision),
            ("Result revision", activity.result_revision),
            ("Basis revision", activity.basis_revision),
            ("Report revision", request.report_revision),
            ("Snapshot SHA-256", activity.snapshot.sha256),
        ):
            text(f"{label}: {value}")
        text(
            "Stored diagnostic results"
            if activity.module == "bootstrap"
            else "Stored activity summary",
            heading,
        )
        # This provider has text observations and no legitimate plot/table data.
        diagnostics = activity.snapshot.payload.get(
            "diagnostics", activity.snapshot.payload.get("details", {})
        )
        if activity.module == "imports":
            details = diagnostics
            diagnostics = {
                key: details.get(key, "Not recorded")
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
                    "errors",
                    "warnings",
                    "commit_error",
                )
            }
            config = details.get("config", {})
            diagnostics["Mapping and explicit interpretation"] = config
            diagnostics["Row details"] = (
                "Complete original/normalized values and findings are available as "
                "registered CSV/XLSX supplements."
            )
            for row in details.get("rows", [])[:100]:
                diagnostics[f"Source row {row['row']}"] = (
                    "EXCLUDED: " + row["reason"]
                    if row["excluded"]
                    else "REJECTED: " + "; ".join(row["errors"])
                    if row["errors"]
                    else "Included"
                ) + ("; correction reason: " + row["reason"] if row.get("edits") else "")
            if len(details.get("rows", [])) > 100:
                diagnostics["PDF row-detail limit"] = (
                    "First 100 rows shown. All rows retained in snapshot and CSV/XLSX."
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
            from geopy_lepro.application.reports.monitoring_content import monitoring_summary_tables
            from geopy_lepro.application.reports.pit_content import pit_summary_tables
            from geopy_lepro.application.reports.quality_content import quality_tables
            from geopy_lepro.application.reports.settlement_content import settlement_tables
            from geopy_lepro.application.reports.static_test_content import static_test_tables
            from geopy_lepro.application.reports.structural_content import structural_tables
            from geopy_lepro.application.reports.validation_content import validation_tables

            tables = (
                monitoring_summary_tables(activity)
                if activity.module == "monitoring"
                else structural_tables(activity)
                if activity.module == "structural"
                else group_tables(activity)
                if activity.module == "group"
                else validation_tables(activity)
                if activity.module == "validation_reviews"
                else
                pit_summary_tables(activity)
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
            for name, rows in tables.items():
                text(name, heading)
                if len(rows) <= 1:
                    text("No values recorded; see diagnostics/completeness status.")
                    continue
                header = rows[0]
                if len(header) > 6:
                    # Wide calculation/parameter tables become readable vertical records in PDF.
                    for index, row in enumerate(rows[1:101], 1):
                        text(f"Record {index}", heading)
                        for label, value in zip(header, row, strict=True):
                            text(f"{label}: {'<blank>' if value is None else value}")
                else:
                    cells = [
                        [Paragraph(escape(_summary_cell(value)), body) for value in row]
                        for row in rows[:201]
                    ]
                    width = A4[0] - 80
                    table = Table(
                        cells,
                        colWidths=[width / len(header)] * len(header),
                        repeatRows=1,
                        splitByRow=1,
                        splitInRow=1,
                    )
                    table.setStyle(
                        TableStyle(
                            [
                                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e4eeee")),
                                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                                ("LINEBELOW", (0, 0), (-1, 0), 0.5, colors.HexColor("#173d4d")),
                            ]
                        )
                    )
                    story.append(table)
                    story.append(Spacer(1, 8))
                if len(rows) > (101 if len(header) > 6 else 201):
                    text(
                        (
                            "PDF summary row limit reached. Full recorded table is available "
                            "in CSV/XLSX; no data were dropped from the snapshot."
                        ),
                        warning,
                    )
            diagnostics = {}
        if not diagnostics and activity.module not in {"investigation", "ground_model", "pit"}:
            text("No diagnostic observations were captured.")
        for key, value in sorted(diagnostics.items()):
            text(key, heading)
            text(value)
        for label, values in (
            ("Method versions", activity.method_versions),
            ("Configuration versions", activity.configuration_versions),
            ("Software and dependency versions", activity.software_versions),
            ("Units", activity.units),
        ):
            section(label, tuple(f"{key}: {value}" for key, value in values))
        section("Standard editions", activity.standard_editions)
        section("Assumptions", activity.assumptions)
        section("Unsupported capabilities", activity.unsupported_capabilities)
        section(
            "Evidence references",
            tuple(
                f"{item.reference_id}: {item.description}"
                + (f"; SHA-256 {item.content_sha256}" if item.content_sha256 else "")
                for item in activity.evidence
            ),
        )
        text("Report provenance", heading)
        text(f"Report ID: {report_id}")
        text(f"Generated at: {generated_at.isoformat()}")
        text(f"Renderer: {self.renderer_id} {self.renderer_version}")
        text("The artifact checksum is recorded in the application's immutable report register.")
        story.append(Spacer(1, 6))

        def page_footer(canvas, document) -> None:
            check_cancelled()
            canvas.saveState()
            canvas.setFont("GeoPyVera", 7)
            canvas.setFillColor(colors.HexColor("#4a5560"))
            canvas.drawString(
                40,
                27,
                "GeoPy.lePRO | "
                + (
                    "SYNTHETIC | "
                    if activity.snapshot.payload.get("synthetic")
                    else "DRAFT RECORD | "
                )
                + f"{activity.review_status.value.upper()} | "
                f"{activity.freshness_status.value.upper()}",
            )
            canvas.drawRightString(A4[0] - 40, 27, f"Page {document.page}")
            canvas.restoreState()

        document = SimpleDocTemplate(
            str(output),
            pagesize=A4,
            leftMargin=40,
            rightMargin=40,
            topMargin=40,
            bottomMargin=45,
            title=f"GeoPy.lePRO - {request.title}",
            author=activity.author,
            subject="Project activity summary"
            if activity.module != "bootstrap"
            else "Synthetic bootstrap deployment diagnostic",
        )
        document.build(story, onFirstPage=page_footer, onLaterPages=page_footer)
        check_cancelled()
