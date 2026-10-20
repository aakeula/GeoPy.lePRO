"""Labelled plan/response plots from immutable group snapshots only."""

from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.patches import Circle

from geopy_lepro.application.reports.group_content import group_data


def group_figure(activity, report_id, generated_at):
    m, cases = group_data(activity.snapshot.payload["details"])
    fig = Figure(figsize=(12, 10), dpi=140)
    FigureCanvasAgg(fig)
    plan = fig.add_subplot(221)
    selected = cases[0]["result"].get("cases", []) if cases else []
    loads = {p["uuid"]: p["load_kN"] for p in selected[0]["piles"]} if selected else {}
    piles = m.get("piles", [])
    if piles:
        scatter = plan.scatter(
            [p["x_m"] for p in piles],
            [p["y_m"] for p in piles],
            c=[loads.get(p["uuid"], 0) for p in piles],
            cmap="viridis",
            s=100,
        )
        fig.colorbar(scatter, ax=plan, label="Compression kN (0 if setup only)")
        for p in piles:
            plan.add_patch(Circle((p["x_m"], p["y_m"]), p["diameter_m"] / 2, fill=False))
            right = p["x_m"] >= m["reference"]["x_m"]
            plan.annotate(
                p["id"],
                (p["x_m"], p["y_m"]),
                xytext=(-5 if right else 5, 7),
                ha="right" if right else "left",
                textcoords="offset points",
            )
        r = m["reference"]
        plan.scatter([r["x_m"]], [r["y_m"]], marker="+", label="Cap reference / axes +x,+y")
        for c in m["actions"]:
            plan.plot(c["x_m"], c["y_m"], "x", label="Load point: " + c["id"])
    plan.set(title="Design plan / first action", xlabel="x (m)", ylabel="y (m)", aspect="equal")
    plan.legend(fontsize=6)
    for index, (title, field, unit) in enumerate(
        (
            ("Cap immediate settlement", "cap_m", "m"),
            ("Pile head actions", "load_kN", "kN"),
            ("Pile head movements", "movement_m", "m"),
        ),
        2,
    ):
        ax = fig.add_subplot(2, 2, index)
        for variant in cases:
            for response in variant["result"].get("cases", []):
                label = variant["candidate"] + "/" + response["action"] + "/" + response["model"]
                label += " SUPPORTED RESPONSE" if response["supported"] else " DIAGNOSTIC"
                if field == "cap_m":
                    ax.plot([response["action"]], [response[field]], "o", label=label)
                else:
                    ax.plot(
                        [p["id"] for p in response["piles"]],
                        [p[field] for p in response["piles"]],
                        ".-",
                        label=label,
                    )
        ax.set(title=title, xlabel="Action" if field == "cap_m" else "Pile ID", ylabel=unit)
        ax.grid(True)
        if cases:
            ax.legend(fontsize=5)
    fig.suptitle(
        "GeoPy.lePRO / EXPERIMENTAL immediate response / overall INCOMPLETE\n"
        + m.get("name", "")
        + " / elastic-group-interaction/1"
    )
    fig.tight_layout(rect=(0, 0.14, 1, 0.92))
    fig.text(
        0.03,
        0.02,
        f"Report {report_id} / {generated_at.isoformat()}\n"
        f"Snapshot {activity.snapshot.sha256}\n"
        f"{activity.execution_status.value} / {activity.review_status.value} / "
        f"{activity.freshness_status.value} / engineering review PENDING\n"
        f"Ground {m.get('model_key')} r{m.get('model_revision')} / "
        f"Water {m.get('water_key')} r{m.get('water_revision')}\n"
        "No consolidation, long-term settlement, group resistance or structural acceptance.",
        fontsize=7,
    )
    return fig
