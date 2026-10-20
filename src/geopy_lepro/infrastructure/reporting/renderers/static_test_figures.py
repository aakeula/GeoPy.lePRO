"""Figure adapter displays the same stored plot specs as the native charts."""

import math

from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure


def static_test_figure(activity, report_id, generated_at):
    result = activity.snapshot.payload["details"].get("result", {})
    plots = result.get("plots", [])
    if not plots:
        raise ValueError("No stored supported plot data; use diagnostic PDF/CSV/XLSX")
    figure = Figure(figsize=(14, 4 * math.ceil(len(plots) / 2) + 3), dpi=130)
    FigureCanvasAgg(figure)
    grid = figure.subplots(math.ceil(len(plots) / 2), 2, squeeze=False)
    for axis, spec in zip(grid.flat, plots, strict=False):
        for series in spec["series"]:
            points = series["points"]
            if not points:
                continue
            x, y = zip(*[(p[0], p[1]) for p in points], strict=True)
            if series.get("scatter"):
                axis.scatter(x, y, label=series["label"], s=10)
            else:
                axis.plot(x, y, "o-", label=series["label"], markersize=3)
        axis.set_title(spec["title"], fontsize=9)
        axis.set_xlabel(spec["xlabel"])
        axis.set_ylabel(spec["ylabel"])
        if spec.get("positive_down"):
            axis.invert_yaxis()
        axis.grid(alpha=0.2)
        axis.legend(fontsize=7)
    for axis in list(grid.flat)[len(plots) :]:
        axis.set_visible(False)
    figure.suptitle("GeoPy.lePRO · SYNTHETIC top-down static compression", fontsize=16)
    figure.subplots_adjust(top=0.92, bottom=0.2, hspace=0.6, wspace=0.3)
    footer = [
        f"{activity.execution_status.value.upper()} / "
        f"{activity.review_status.value.upper()} / {activity.freshness_status.value.upper()}",
        f"Execution completeness: {result.get('execution_completeness')}; "
        f"configured checks: {result.get('acceptance_outcome')}",
        "SYNTHETIC ONLY. Independent engineering acceptance "
        "pending. No approved working load or foundation "
        "certification.",
        "Chin is EXTRAPOLATED; DeBeer is fitted yield; "
        "criterion loads are not automatically ultimate "
        "capacity.",
        f"Findings:{len(result.get('findings', []))}; full warnings/evidence/exclusions "
        "embedded in metadata and PDF/tables.",
        f"Project:{activity.project_id}; Activity:{activity.activity_id}",
        f"Report:{report_id}; input:{activity.input_revision}; "
        f"result:{activity.result_revision}; basis:{activity.basis_revision}",
        f"Methods:{activity.method_versions}; author:{activity.author}",
        f"Snapshot SHA256:{activity.snapshot.sha256}; generated:{generated_at.isoformat()}",
    ]
    figure.text(0.05, 0.025, "\n".join(footer), fontsize=7, linespacing=1.6)
    return figure
