"""Matplotlib figures from stored values; no geotechnical formulas or solver calls."""

import textwrap
from threading import RLock

from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

from geopy_lepro.application.projects.contracts import encode_activity
from geopy_lepro.application.reports.contracts import ReportCancelled

RENDER_LOCK = RLock()


def figure_for(activity, report_id, generated_at):
    details = activity.snapshot.payload["details"]
    result = details.get("result", {})
    figure = Figure(figsize=(10, 10.5), dpi=130)
    FigureCanvasAgg(figure)
    axis = figure.add_axes((0.12, 0.32, 0.81, 0.55))
    operation = details.get("operation")
    if result.get("method") == "stress-hydrostatic-1d-v1" and result.get("rows"):
        rows = result["rows"]
        for key, label, style in (
            ("total_kPa", "Total", "-"),
            ("pore_kPa", "Pore water", "--"),
            ("effective_kPa", "Effective", "-."),
        ):
            axis.plot([r[key] for r in rows], [r["depth_m"] for r in rows], style, label=label)
        axis.set_xlabel("Vertical stress / pressure (kPa)")
        axis.set_title("Self-weight stress profile · hydrostatic scenario")
    elif result.get("method") == "spt-explicit-v1" and any(
        row.get("raw_n") is not None for row in result.get("rows", [])
    ):
        for key, label, marker in (
            ("raw_n", "Raw N", "o"),
            ("n60", "N60", "s"),
            ("n1_60", "N1_60 (if supported)", "^"),
        ):
            rows = [r for r in result.get("rows", []) if r.get(key) is not None]
            if rows:
                axis.plot(
                    [r[key] for r in rows],
                    [r["depth_m"] for r in rows],
                    marker=marker,
                    linestyle="none",
                    label=label,
                )
        axis.set_xlabel("SPT blows / 0.30 m (corrected indices labelled separately)")
        axis.set_title("Raw and corrected SPT observations · no interpolated values")
    elif operation == "borehole_log":
        rows = details.get("rows", [])
        for row in rows:
            kind = row.get("dataset")
            if kind == "soil_intervals":
                top, bottom = float(row["top_depth"]), float(row["bottom_depth"])
                axis.barh(
                    (top + bottom) / 2,
                    0.7,
                    height=bottom - top,
                    left=0,
                    color="#d8e8e6",
                    edgecolor="#336868",
                )
                axis.text(
                    0.75,
                    (top + bottom) / 2,
                    textwrap.fill(str(row["description"]), 60),
                    va="center",
                    fontsize=8,
                )
            elif kind == "samples":
                depth = float(row["top_depth"])
                axis.plot(0.25, depth, "ks")
                axis.text(0.3, depth, str(row["record_id"]), fontsize=8)
        axis.set_xlim(-0.1, 3)
        axis.set_xticks([])
        axis.set_title("Borehole log · observed intervals and sample tops")
        # Groundwater is shown as recorded text; no hidden datum/reference conversion.
        groundwater = [
            (
                f"{r['record_id']}: {r.get('date')} {r.get('depth')} m from "
                f"{r.get('measurement_reference')} (reference level {r.get('reference_level')} m)"
            )
            for r in rows
            if r.get("dataset") == "groundwater"
        ]
        if groundwater:
            axis.text(
                0.02,
                0.98,
                "Groundwater observations (not transformed):\n" + "\n".join(groundwater),
                transform=axis.transAxes,
                va="top",
                fontsize=7,
                bbox={"facecolor": "white", "alpha": 0.85, "edgecolor": "#cccccc"},
            )
        if not any(r.get("dataset") in {"soil_intervals", "samples"} for r in rows):
            axis.text(
                0.2,
                0.5,
                "No soil interval/sample depth observations recorded",
                transform=axis.transAxes,
            )
    else:
        model = details.get("model_snapshot", details.get("record", {}))
        if not model.get("layers"):
            raise ValueError(
                "No supported plot data in this activity; use PDF/CSV/XLSX diagnostics"
            )
        unit = model.get("length_unit")
        if unit != "m":
            raise ValueError(
                "Layer figure currently requires a model entered in metres; tables"
                " preserve other units"
            )
        for layer in model["layers"]:
            top, bottom = float(layer["top"]), float(layer["bottom"])
            if bottom <= top:
                raise ValueError("Invalid layer geometry has no plot; use diagnostic tables")
            axis.barh(
                (top + bottom) / 2, 1, height=bottom - top, edgecolor="#173d4d", color="#d8e8e6"
            )
            axis.text(
                0.05,
                (top + bottom) / 2,
                f"{layer['id']} · {layer.get('boundary_kind')}\n{layer.get('boundary_notes', '')}",
                va="center",
                fontsize=9,
            )
        axis.set_xticks([])
        axis.set_title("Layer interpretation schedule · observed/interpreted labels retained")
    axis.set_ylabel("Depth below recorded ground (m), positive down")
    axis.invert_yaxis()
    axis.grid(alpha=0.25)
    handles, labels = axis.get_legend_handles_labels()
    if handles:
        axis.legend(loc="best", fontsize=8)
    figure.suptitle("GeoPy.lePRO · " + activity.project_code, x=0.12, ha="left", fontsize=16)
    figure.text(
        0.12,
        0.91,
        textwrap.fill(details.get("scenario", operation or "Recorded activity"), 105),
        fontsize=10,
    )
    footer = [
        (
            f"{activity.review_status.value.upper()} / {activity.freshness_status.value.upper()} / "
            f"{activity.execution_status.value.upper()}"
        ),
        "SYNTHETIC / PRELIMINARY — Independent engineering acceptance pending"
        if activity.snapshot.payload.get("synthetic")
        else "Recorded observations / unverified local review",
        f"Activity: {activity.activity_id}; report: {report_id}",
        (
            f"Input revision: {activity.input_revision[:24]}; result: {activity.result_revision}; "
            f"basis: {activity.basis_revision}"
        ),
        f"Method: {activity.method_versions}; author: {activity.author}",
        f"Generated: {generated_at.isoformat()}",
        f"Snapshot SHA-256: {activity.snapshot.sha256}",
        (
            "No pile-capacity/settlement, test compliance or acceptance "
            "decision. Full source/revision metadata embedded."
        ),
    ]
    figure.text(0.09, 0.055, "\n".join(footer), fontsize=7.2, linespacing=1.6)
    return figure


def render_figure(request, report_id, generated_at, output, cancelled):
    if cancelled():
        raise ReportCancelled("Figure generation cancelled")
    with RENDER_LOCK:
        if request.activity.module == "monitoring":
            from .monitoring_figures import monitoring_figure
            figure = monitoring_figure(request.activity, report_id, generated_at)
        elif request.activity.module == "pit":
            from .pit_figures import pit_figure
            figure=pit_figure(request.activity,report_id,generated_at)
        elif request.activity.module == "structural":
            from .structural_figures import structural_figure
            figure = structural_figure(request.activity, report_id, generated_at)
        elif request.activity.module == "group":
            from .group_figures import group_figure
            figure = group_figure(request.activity, report_id, generated_at)
        elif request.activity.module == "settlement":
            from .settlement_figures import settlement_figure

            figure = settlement_figure(request.activity, report_id, generated_at)
        elif request.activity.module == "quality":
            from .quality_figures import quality_figure

            figure = quality_figure(request.activity, report_id, generated_at)
        elif request.activity.module == "static_test":
            from .static_test_figures import static_test_figure

            figure = static_test_figure(request.activity, report_id, generated_at)
        elif request.activity.module == "construction":
            from .construction_figures import construction_figure

            figure = construction_figure(request.activity, report_id, generated_at)
        elif request.activity.module == "design":
            from .design_figures import design_figure_for

            figure = design_figure_for(request.activity, report_id, generated_at)
        else:
            figure = figure_for(request.activity, report_id, generated_at)
        metadata = {
            "Title": "GeoPy.lePRO " + request.activity.module + " activity",
            "Description": encode_activity(request.activity),
            "Creator": "GeoPy.lePRO",
            "Date": generated_at.isoformat(),
        }
        if request.format == "png":
            metadata = {
                "Title": metadata["Title"],
                "Description": metadata["Description"],
                "Software": "GeoPy.lePRO",
                "Creation Time": generated_at.isoformat(),
            }
        figure.savefig(output, format=request.format, metadata=metadata)
        figure.clear()
    if cancelled():
        raise ReportCancelled("Figure generation cancelled; no artifact registered")
