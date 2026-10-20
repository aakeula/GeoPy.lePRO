"""Plots of stored solver response only."""

from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

from geopy_lepro.application.reports.settlement_content import plot_specs


def settlement_figure(activity, report_id, generated_at):
    figure = Figure(figsize=(12, 13), dpi=140)
    FigureCanvasAgg(figure)
    specs = plot_specs(activity.snapshot.payload["details"])
    for index, spec in enumerate(specs):
        axis = figure.add_subplot((len(specs) + 1) // 2, 2, index + 1)
        for series in spec["series"]:
            axis.plot(series["x"], series["y"], marker=".", label=series["label"])
        axis.set(title=spec["title"], xlabel=spec["x"], ylabel=spec["y"])
        if spec["depth"]:
            axis.invert_yaxis()
        axis.grid(True)
        axis.legend(fontsize=6)
    figure.suptitle("GeoPy.lePRO / EXPERIMENTAL SYNTHETIC / no serviceability approval")
    figure.tight_layout(rect=(0, 0.10, 1, 0.95))
    figure.text(
        0.04,
        0.025,
        f"Report {report_id} / {generated_at.isoformat()}\n"
        f"Snapshot {activity.snapshot.sha256}\n{activity.execution_status.value} / "
        f"{activity.review_status.value} / {activity.freshness_status.value} / "
        "Engineering acceptance pending",
        fontsize=7,
    )
    return figure
