"""Stored monitoring curves grouped by quantity/unit/sign; no recomputation."""

from matplotlib.dates import DateFormatter
from matplotlib.figure import Figure

from geopy_lepro.application.projects.contracts import ProjectError
from geopy_lepro.domain.monitoring import timestamp


def monitoring_figure(activity, report_id, generated_at):
    data = activity.snapshot.payload["details"]["record"]
    result = data.get("result", {})
    rows = result.get("rows", [])
    if not rows:
        raise ProjectError("No stored monitoring plot; generate a PDF/table summary")
    groups = list(dict.fromkeys((r["quantity"], r["unit"], r["sign"]) for r in rows))
    if len(groups) > 4:
        raise ProjectError(
            "Figure limited to four quantity/unit/sign panels; full tables available"
        )
    figure = Figure(figsize=(max(11.7, 6 * len(groups)), 15), layout="constrained")
    axes = figure.subplots(4, len(groups), squeeze=False)
    for column, group in enumerate(groups):
        subset = [r for r in rows if (r["quantity"], r["unit"], r["sign"]) == group]
        point_keys = list(dict.fromkeys(r["point_key"] for r in subset))
        colors = {key: "C" + str(i % 10) for i, key in enumerate(point_keys)}
        for key in point_keys:
            selected = [r for r in subset if r["point_key"] == key]
            label = selected[0]["point_id"]
            for index, field in enumerate(("value", "change", "rate")):
                for quality, marker in (("good", "o"), ("suspect", "x"), ("invalid", "s")):
                    valid = [
                        r for r in selected if r.get(field) is not None and r["quality"] == quality
                    ]
                    if valid:
                        axes[index, column].plot(
                            [timestamp(r["timestamp"]) for r in valid],
                            [r[field] for r in valid],
                            marker,
                            color=colors[key],
                            label=label + " / " + quality,
                        )
            for r in selected:
                if r["quality"] == "missing":
                    axes[0, column].annotate(
                        "MISSING",
                        (timestamp(r["timestamp"]), 0.02),
                        xycoords=("data", "axes fraction"),
                        rotation=90,
                        fontsize=7,
                    )
            baseline = selected[0].get("baseline")
            if baseline:
                axes[0, column].axhline(
                    baseline["value"],
                    linestyle=":",
                    color=colors[key],
                    label=label + " baseline / " + baseline["version"],
                )
                axes[1, column].axvline(
                    timestamp(baseline["timestamp"]), linestyle=":", label=label + " baseline epoch"
                )
        for d in result.get("differences", []):
            if d["a"] in point_keys:
                names = {r["point_key"]: r["point_id"] for r in subset}
                axes[3, column].plot(
                    timestamp(d["timestamp"]),
                    d["value"],
                    "o",
                    color=colors[d["a"]],
                    label=names[d["a"]] + " minus " + names[d["b"]],
                )
        for t in data.get("input", {}).get("thresholds", []):
            if t["point_keys"][0] not in point_keys:
                continue
            index = {"reading": 0, "change": 1, "rate": 2, "differential": 3}[t["metric"]]
            names = {r["point_key"]: r["point_id"] for r in subset}
            label = (
                " minus ".join(names[k] for k in t["point_keys"])
                + " / "
                + t["level"]
                + " / "
                + t["version"]
                + " / "
                + t["review"]
            )
            axes[index, column].axhline(float(t["value"]), linestyle="--", label=label)
            if t["direction"] == "absolute_greater":
                axes[index, column].axhline(
                    -float(t["value"]), linestyle="--", label="negative absolute boundary"
                )
        for event in data.get("input", {}).get("series_events", []):
            if event["point_key"] in point_keys:
                axes[0, column].axvline(
                    timestamp(event["effective_at"]),
                    linestyle="-.",
                    label=event["event_type"] + " / new series",
                )
        for index, title in enumerate(
            (
                "Measured readings / baseline",
                "Change from baseline",
                "Interval rate; not instantaneous",
                "Exact-epoch differential A-B",
            )
        ):
            ax = axes[index, column]
            ax.set_title(group[0] + " / " + title)
            ax.set_ylabel(group[1] + ("/day" if index == 2 else "") + " / " + group[2])
            ax.set_xlabel("UTC; observations only, no interpolated joins")
            ax.xaxis.set_major_formatter(DateFormatter("%d %b\n%H:%M"))
            ax.grid(True)
            handles, labels = ax.get_legend_handles_labels()
            if handles:
                unique = dict(zip(labels, handles, strict=True))
                ax.legend(unique.values(), unique.keys(), fontsize=6, loc="best")
    figure.suptitle(
        "GeoPy.lePRO — EXPERIMENTAL offline monitoring\n"
        + activity.project_code
        + " / "
        + activity.review_status.value
        + " / "
        + activity.freshness_status.value
        + "\n"
        + str(report_id)
        + " / "
        + generated_at.isoformat()
        + "\nSnapshot "
        + activity.snapshot.sha256
        + "\nNo structural adequacy inference; missing/suspect readings are not movement results",
        fontsize=9,
    )
    return figure
