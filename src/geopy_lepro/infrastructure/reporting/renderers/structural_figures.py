"""Stored section geometry and response plots; no recalculation on export."""

from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.patches import Circle

from geopy_lepro.application.reports.structural_content import structural_data


def structural_figure(activity, report_id, generated_at):
    m, variants = structural_data(activity.snapshot.payload["details"])
    fig = Figure(figsize=(12, 9), dpi=140)
    FigureCanvasAgg(fig)
    plan, pm, strains, stresses = [fig.add_subplot(2, 2, i) for i in range(1, 5)]
    if m.get("diameter_m"):
        plan.add_patch(Circle((0, 0), m["diameter_m"] / 2, fill=False))
        for bar in m["bars"]:
            plan.add_patch(Circle((bar["x_m"], bar["y_m"]), bar["diameter_m"] / 2, color="navy"))
            plan.annotate(
                bar["id"],
                (bar["x_m"], bar["y_m"]),
                xytext=(4, 4),
                textcoords="offset points",
                fontsize=7,
            )
        plan.set_xlim(-m["diameter_m"] * 0.6, m["diameter_m"] * 0.6)
        plan.set_ylim(-m["diameter_m"] * 0.6, m["diameter_m"] * 0.6)
    plan.set(
        title="Conceptual section; not fabrication/detailing",
        xlabel="x (m)",
        ylabel="y (m)",
        aspect="equal",
    )
    for i, v in enumerate(variants, 1):
        r = v["result"]
        p = r.get("locus", [])
        pm.plot([q["Mx_kNm"] for q in p], [q["N_kN"] for q in p], label=f"V{i}: {v['candidate']}")
        for j, q in enumerate(r.get("actions", []), 1):
            label = f"V{i}/A{j} {'matched' if q['matched'] else 'UNRESOLVED'}"
            pm.plot(q["action"]["Mx_kNm"], q["action"]["N_kN"], "x", label=label)
            bars = q["response"]["bars"]
            strains.plot([b["strain"] for b in bars], [b["y_m"] for b in bars], ".", label=label)
            stresses.plot(
                [b["stress_kPa"] for b in bars], [b["y_m"] for b in bars], ".", label=label
            )
            concrete = q["response"].get("concrete_profile", [])
            strains.plot(
                [p["strain"] for p in concrete],
                [p["y_m"] for p in concrete],
                label=label + " concrete",
            )
            stresses.plot(
                [p["stress_kPa"] for p in concrete],
                [p["y_m"] for p in concrete],
                label=label + " concrete",
            )
    pm.set(
        title="Strain-boundary response locus; no envelope acceptance",
        xlabel="Mx (kN m)",
        ylabel="Compression N (kN)",
    )
    strains.set(
        title="Bar strain at matched/trial action planes", xlabel="Strain (1)", ylabel="y (m)"
    )
    stresses.set(
        title="Bar stress at matched/trial action planes", xlabel="Stress (kPa)", ylabel="y (m)"
    )
    for ax in (pm, strains, stresses):
        ax.grid(True)
        if variants:
            ax.legend(fontsize=6)
    fig.suptitle(
        "GeoPy.lePRO / EXPERIMENTAL circular section / overall INCOMPLETE\n" + m.get("name", "")
    )
    fig.tight_layout(rect=(0, 0.13, 1, 0.92))
    fig.text(
        0.03,
        0.02,
        f"Report {report_id} / {generated_at.isoformat()}\nSnapshot {activity.snapshot.sha256}\n"
        f"{activity.execution_status.value} / {activity.freshness_status.value} / "
        "independent review PENDING\n"
        + (
            "No code-specific pass/fail, member stability, detailing or cap "
            "assessment. Material inputs are not verified EC2 values."
        ),
        fontsize=7,
    )
    return fig
