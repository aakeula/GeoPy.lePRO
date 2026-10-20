"""Pile figures display stored results only; numerical work belongs to engineering."""

import textwrap

from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.patches import Rectangle


def design_figure_for(activity, report_id, generated_at):
    details = activity.snapshot.payload["details"]
    cases = details.get("result", {}).get("cases", [])
    valid = [c for c in cases if c["result"].get("status") == "succeeded"]
    if not valid:
        raise ValueError("No completed supported resistance points; use PDF/CSV/XLSX diagnostics")
    figure = Figure(figsize=(12, 10.5), dpi=130)
    FigureCanvasAgg(figure)
    profile = figure.add_axes((0.08, 0.35, 0.34, 0.5))
    axis = figure.add_axes((0.52, 0.35, 0.43, 0.5))
    representative = valid[0]["result"]
    geometry = representative["geometry"]
    for layer in representative.get("profile", []):
        profile.add_patch(
            Rectangle(
                (0, layer["top_m"]), 1, layer["height_m"], facecolor="#dce8e5", edgecolor="#305868"
            )
        )
        profile.text(
            0.05,
            layer["label_depth_m"],
            layer["id"] + " / " + layer["soil"] + "\n" + layer["boundary_kind"],
            fontsize=8,
        )
    profile.add_patch(
        Rectangle(
            (0.62, geometry["head_depth_m"]),
            0.25,
            geometry["length_m"],
            facecolor="#aaa9a0",
            edgecolor="black",
            alpha=0.85,
        )
    )
    profile.set_ylim(0, representative["profile"][-1]["bottom_m"])
    profile.set_xlim(0, 1)
    profile.set_xticks([])
    profile.set_title(f"Representative geometry D={geometry['diameter_m']}m")
    profile.set_ylabel("Depth below recorded ground(m), positive down")
    profile.invert_yaxis()
    if len(cases) == 1:
        segments = representative["segments"]
        axis.plot(
            [s["cumulative_shaft_kN"] for s in segments],
            [s["bottom_m"] for s in segments],
            "o-",
            label="Cumulative shaft only",
        )
        axis.scatter(
            [representative["resistance"]["base_unfactored_kN"]],
            [geometry["toe_depth_m"]],
            marker="s",
            label="Base at calculated toe",
        )
        axis.scatter(
            [representative["resistance"]["total_unfactored_kN"]],
            [geometry["toe_depth_m"]],
            marker="x",
            label="Total at calculated toe",
        )
    else:
        for case in valid:
            r = case["result"]
            axis.scatter(
                [r["resistance"]["total_unfactored_kN"]],
                [r["geometry"]["toe_depth_m"]],
                label=f"D={r['geometry']['diameter_m']}m; z={r['geometry']['toe_depth_m']}m",
            )
    axis.set_xlabel("Unfactored resistance estimate(kN)")
    axis.set_ylabel("Toe/segment depth(m), positive down")
    axis.invert_yaxis()
    axis.grid(alpha=0.25)
    axis.legend(fontsize=7, loc="best")
    axis.set_title("Calculated points only; no interpolation across missing cases")
    figure.suptitle("GeoPy.lePRO · Synthetic preliminary pile resistance", fontsize=15)
    figure.text(
        0.08, 0.91, textwrap.fill(details.get("scenario", "Recorded scenario"), 110), fontsize=9
    )
    footer = [
        (
            f"{activity.execution_status.value.upper()} / {activity.review_status.value.upper()} / "
            f"{activity.freshness_status.value.upper()}"
        ),
        (
            "OVERALL ASSESSMENT INCOMPLETE. Settlement assessment not "
            "implemented. Formal code verification BLOCKED."
        ),
        (
            "SYNTHETIC ONLY. Independent engineering acceptance pending. No "
            "structural/group/lateral/uplift/downdrag/rock checks."
        ),
        f"Project:{activity.project_id}; Activity:{activity.activity_id}",
        f"Report:{report_id}; Author:{activity.author}",
        (
            f"Input revision:{activity.input_revision}; result:{activity.result_revision}; "
            f"basis:{activity.basis_revision}"
        ),
        f"Methods:{activity.method_versions}",
        f"Snapshot SHA256:{activity.snapshot.sha256}",
        f"Generated:{generated_at.isoformat()}; full provenance embedded in artifact metadata",
    ]
    figure.text(0.06, 0.065, "\n".join(footer), fontsize=6.5, linespacing=1.6)
    return figure
