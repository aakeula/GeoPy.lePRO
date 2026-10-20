"""Reflectograms rendered only from immutable stored processed samples."""

from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

from geopy_lepro.application.reports.pit_content import pit_plot_specs


def pit_figure(activity, report_id, generated_at):
    specs = pit_plot_specs(activity.snapshot.payload["details"])
    figure = Figure(figsize=(12, 13), dpi=140)
    FigureCanvasAgg(figure)
    for j, spec in enumerate(specs):
        axis = figure.add_subplot(3, 2, j + 1)
        for series in spec["series"]:
            axis.plot(
                series["x"],
                series["y"],
                label=series["label"],
                marker="o" if len(series["x"]) == 1 else None,
            )
        axis.set(title=spec["title"], xlabel=spec["x"], ylabel=spec["y"])
        for interval in spec.get("uncertain_intervals", []):
            axis.axvspan(
                interval["start"],
                interval["end"],
                alpha=0.12,
                color="gray",
                label=interval["label"],
            )
        axis.grid(True)
        axis.legend(fontsize=7)
    figure.suptitle("GeoPy.lePRO / EXPERIMENTAL PIT / no acceptance or toe diagnosis")
    figure.tight_layout(rect=(0, 0.1, 1, 0.94))
    figure.text(
        0.04,
        0.025,
        f"Report {report_id} / {generated_at.isoformat()}\nSnapshot {activity.snapshot.sha256}\n"
        + f"{activity.execution_status.value} / {activity.review_status.value} / "
        f"{activity.freshness_status.value} / Specialist validation pending",
        fontsize=7,
    )
    return figure
