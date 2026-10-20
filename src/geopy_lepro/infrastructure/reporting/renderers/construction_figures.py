"""Render stored total quantities or supported paired observations; no formulas."""

import textwrap

from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure


def construction_figure(activity, report_id, generated_at):
    details = activity.snapshot.payload["details"]
    result = details.get("result", {})
    if not result.get("comparison"):
        raise ValueError("No comparable recorded quantity result; use PDF/CSV/XLSX diagnostics")
    figure = Figure(figsize=(11, 9), dpi=130)
    FigureCanvasAgg(figure)
    axis = figure.add_axes((0.12, 0.32, 0.8, 0.5))
    if result.get("curve"):
        points = result["curve"]
        axis.scatter(
            [p["cumulative_m3"] for p in points],
            [p["depth_m"] for p in points],
            label="Synchronized recorded pairs",
        )
        axis.set_xlabel("Cumulative net placed (m3)")
        axis.set_ylabel("Depth below selected placement top (m), positive down")
        axis.invert_yaxis()
        axis.legend()
        axis.set_title("Recorded consumption points; no inferred depth interpolation")
    else:
        volumes = result["volumes"]
        axis.bar(
            ["Theoretical selected extent", "Net recorded placed"],
            [volumes["theoretical_m3"], volumes["placed_m3"]],
            color=["#305868", "#a37839"],
        )
        axis.set_ylabel("Total volume (m3)")
        axis.set_title("Total-volume reconciliation only; depth curve unavailable")
    axis.grid(alpha=0.2)
    figure.suptitle("GeoPy.lePRO · SYNTHETIC concrete reconciliation", fontsize=15)
    figure.text(
        0.1,
        0.87,
        f"Pile UUID: {details.get('pile_uuid')}\n"
        f"Extent: {result['geometry']['extent']}; datum: {result['geometry']['datum']}",
        fontsize=9,
    )
    caption = [
        f"{activity.execution_status.value.upper()} / "
        f"{activity.review_status.value.upper()} / {activity.freshness_status.value.upper()}",
        "SYNTHETIC ONLY. Independent acceptance pending. No defect "
        "diagnosis or automatic construction acceptance.",
        f"Project:{activity.project_id}; Activity:{activity.activity_id}",
        f"Report:{report_id}; Author:{activity.author}; revision:{activity.result_revision}",
        f"Method:{activity.method_versions}; basis:{activity.basis_revision}",
        f"Snapshot SHA256:{activity.snapshot.sha256}",
        f"Generated:{generated_at.isoformat()}; full provenance embedded in metadata",
        *[textwrap.fill(v, 130) for v in result.get("diagnostics", [])],
    ]
    figure.text(0.07, 0.07, "\n".join(caption), fontsize=6.5)
    return figure
