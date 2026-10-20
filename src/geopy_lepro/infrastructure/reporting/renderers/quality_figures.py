"""Plan adapter draws only normalized stored point specifications."""

from matplotlib.figure import Figure


def plans_for(record):
    result = record.get("result", {})
    if result.get("plan"):
        return [(result["plan"], "current snapshot")]
    return [
        (r["payload"]["result"]["plan"], r["freshness"])
        for r in result.get("deviations", [])
        if r["payload"].get("result", {}).get("plan")
    ]


def quality_figure(activity, report_id, generated_at):
    record = activity.snapshot.payload["details"].get("record", {})
    plans = plans_for(record)
    if not plans:
        raise ValueError("No compatible stored plan points for this activity; use PDF/tables")
    references = [p[0]["references"] for p in plans]
    if any(r != references[0] for r in references):
        raise ValueError("Mixed plan references; export separate reconciliations")
    figure = Figure(figsize=(11, 10), dpi=140)
    axis = figure.add_subplot(111)
    for index, (plan, state) in enumerate(plans, 1):
        for role, marker in (("design", "s"), ("measured", "o")):
            x, y = plan[role]
            axis.scatter([x], [y], marker=marker, s=100, label=f"{index} {role} / {state}")
            axis.annotate(f"{index} {role}", (x, y), xytext=(5, 5), textcoords="offset points")
        axis.plot(
            [plan["design"][0], plan["measured"][0]],
            [plan["design"][1], plan["measured"][1]],
            linestyle="--",
            color="gray",
        )
    axis.set_aspect("equal", adjustable="datalim")
    axis.set_xlabel("Easting (m)")
    axis.set_ylabel("Northing (m)")
    axis.set_title("GeoPy.lePRO — stored design (square) and measured (circle) positions")
    axis.grid(True)
    axis.legend(fontsize=8)
    figure.subplots_adjust(bottom=0.28, top=0.9)
    footer = [
        f"DRAFT / {activity.review_status.value} / {activity.freshness_status.value}; "
        "no foundation certification",
        "References: " + str(references[0]),
        "SYNTHETIC ONLY; named method acceptance pending. Head-only inclination unavailable.",
        f"Project:{activity.project_id}; Activity:{activity.activity_id}",
        f"Report:{report_id}; input:{activity.input_revision}; result:{activity.result_revision}",
        f"Basis:{activity.basis_revision}; methods:{activity.method_versions}; units:m",
        f"Author:{activity.author}; generated:{generated_at.isoformat()}",
        "Snapshot SHA256:" + activity.snapshot.sha256,
        "Warnings, missing evidence and original source revisions retained in PDF/tables "
        "and artifact metadata.",
    ]
    figure.text(0.05, 0.025, "\n".join(footer), fontsize=7, linespacing=1.7)
    return figure
