"""Read immutable axial-analysis snapshots; never recalculate for export."""

from geopy_lepro.application.reports.design_content import flatten


def settlement_tables(activity):
    details = activity.snapshot.payload["details"]
    result = details.get("result", {})
    tables = {
        "Scope and provenance": [
            ["Field", "Stored value"],
            [
                "Scope",
                "EXPERIMENTAL: circular bored pile, monotonic compression, explicit user curves",
            ],
            ["Engineering acceptance", "PENDING; no serviceability approval"],
            ["Execution", activity.execution_status.value],
            ["Freshness", activity.freshness_status.value],
            ["Review", activity.review_status.value],
            ["Equations", "N=-EA dw/dz; dN/dz=-pi D t; N(0)=P; N(L)=Aq"],
            [
                "Reference",
                "FHWA NHI-10-016 Appendix D; method dossier Nonlinear_Axial_Load_Transfer_v1",
            ],
            *flatten(details.get("input", details.get("record", {}))),
        ],
        "Dependencies": [
            ["Field", "Stored value"],
            *flatten(details.get("dependency_snapshots", {})),
        ],
        "Diagnostics": [["Field", "Stored value"], *flatten(result.get("diagnostics", []))],
    }
    for i, case in enumerate(result.get("cases", []), 1):
        response = case["result"]
        tables[f"Response {i}"] = [
            [
                "Case",
                "Load kN",
                "Head movement m",
                "Toe movement m",
                "Toe load kN",
                "Shaft load kN",
                "Equilibrium error kN",
                "Iterations",
            ],
            *[
                [
                    case["candidate"],
                    s["load_kN"],
                    s["head_m"],
                    s["toe_m"],
                    s["toe_kN"],
                    s["shaft_kN"],
                    s["equilibrium_error_kN"],
                    s["iterations"],
                ]
                for s in response.get("steps", [])
            ],
        ]
        tables[f"Diagnostics {i}"] = [
            ["Field", "Stored value"],
            *flatten(response.get("diagnostics", [])),
            *flatten(response.get("steps", []), "/iteration_and_profile_evidence"),
        ]
    if result.get("observations"):
        tables["Static observations"] = [
            ["Row ID", "Branch", "Load kN", "Measured head movement mm"],
            *[
                [r.get("id"), r.get("branch"), r["load_kN"], r["settlement_mm"]]
                for r in result["observations"]
            ],
        ]
    return tables


def plot_specs(details):
    specs = []
    cases = details.get("result", {}).get("cases", [])
    specs.append(
        dict(
            title="Load / head settlement (experimental)",
            x="Head movement (m)",
            y="Load (kN)",
            depth=False,
            series=[
                dict(
                    label=c["candidate"] + " / " + c["result"]["status"],
                    x=[s["head_m"] for s in c["result"].get("steps", [])],
                    y=[s["load_kN"] for s in c["result"].get("steps", [])],
                )
                for c in cases
            ],
        )
    )
    if cases and cases[0]["result"].get("steps"):
        r = cases[0]["result"]
        s = r["steps"][-1]
        depth = r["depth_m"]
        for title, xlabel, x, y in (
            ("Pile displacement", "Movement (m)", s["displacement_m"], depth),
            (
                "Element axial force (lumped model)",
                "Compression (kN)",
                [force for force in s["element_force_kN"] for _ in (0, 1)],
                [z for pair in zip(depth[:-1], depth[1:], strict=True) for z in pair],
            ),
            (
                "Shaft mobilization",
                "Mobilized resistance / supplied limit",
                [
                    r["mobilized_fraction"]
                    for r in s["shaft_transfer"]
                    if r["mobilized_fraction"] is not None
                ],
                [r["depth_m"] for r in s["shaft_transfer"] if r["mobilized_fraction"] is not None],
            ),
        ):
            specs.append(
                dict(
                    title=title,
                    x=xlabel,
                    y="Depth below head (m)",
                    depth=True,
                    series=[dict(label="Last converged step (diagnostic if failed)", x=x, y=y)],
                )
            )
        specs.append(
            dict(
                title="Toe response",
                x="Toe movement (m)",
                y="Toe load (kN)",
                depth=False,
                series=[
                    dict(
                        label="Toe",
                        x=[s["toe_m"] for s in r["steps"]],
                        y=[s["toe_kN"] for s in r["steps"]],
                    )
                ],
            )
        )
        specs.append(
            dict(
                title="Convergence",
                x="Iteration",
                y="Residual (kN)",
                depth=False,
                series=[
                    dict(
                        label="Last step",
                        x=[h["iteration"] for h in s["history"]],
                        y=[h["residual_kN"] for h in s["history"]],
                    )
                ],
            )
        )
    observations = details.get("result", {}).get("observations", [])
    if observations:
        specs.append(
            dict(
                title="Prediction / static observations (check compatibility)",
                x="Measured movement (mm)",
                y="Load (kN)",
                depth=False,
                series=[
                    *[
                        dict(
                            label=c["candidate"] + " (prediction)",
                            x=[s["head_mm"] for s in c["result"].get("steps", [])],
                            y=[s["load_kN"] for s in c["result"].get("steps", [])],
                        )
                        for c in cases
                    ],
                    dict(
                        label="Stored selected loading branch; check geometry and references",
                        x=[r["settlement_mm"] for r in observations],
                        y=[r["load_kN"] for r in observations],
                    ),
                ],
            )
        )
    return specs
