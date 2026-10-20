"""Explicit cylinder/ledger bookkeeping. No acceptance, persistence or UI behavior."""

import math

from geopy_lepro.domain.construction import number, ticket_ledger, timestamp

METHOD = "concrete-cylinder-ledger-v1"
VERSION = "1"
LENGTHS = {"m": 1.0, "mm": 0.001, "ft": 0.3048}
EQUATIONS = [
    "A=pi*D^2/4",
    "Vbody=A*(cutoff-toe); Vabove=A*(placement_top-cutoff)",
    "Vt=selected cylinder extent + explicit allowance; Vp=sum(net pile allocations)",
    "difference=Vp-Vt; ratio=Vp/Vt; percent=100*(Vp-Vt)/Vt",
]


def length(value, unit):
    if unit not in LENGTHS:
        raise ValueError("Explicit length unit m/mm/ft required")
    if isinstance(value, bool):
        raise ValueError("Boolean is not a level")
    result = float(value) * LENGTHS[unit]
    if not math.isfinite(result):
        raise ValueError("Finite geometry required")
    return result


def reconcile(request):
    result = {
        "method": METHOD,
        "method_version": VERSION,
        "equations": EQUATIONS,
        "status": "incomplete",
        "assessment": "No construction or structural acceptance",
        "warnings": [],
        "diagnostics": [],
        "tickets": [],
        "curve": [],
        "depth_plot_status": "Unavailable: synchronized measurements required",
    }
    try:
        if (
            request.get("synthetic") is not True
            and request.get("experimental_preliminary") is not True
        ):
            raise ValueError(
                "Live numerical reconciliation gated pending named independent acceptance"
            )
        g = request["geometry"]
        if g.get("selection") not in {"planned", "actual"}:
            raise ValueError("Explicit planned/actual geometry selection required")
        if not g.get("datum") or not g.get("assumptions") or not g.get("allowance_source"):
            raise ValueError("Datum, geometry assumptions and allowance source are required")
        diameter = length(g["diameter"], g["unit"])
        toe, cutoff, top = [
            length(g[k], g["unit"]) for k in ("toe_level", "cutoff_level", "placement_top_level")
        ]
        if diameter <= 0 or not toe < cutoff <= top:
            raise ValueError("Require positive diameter and toe < cut-off <= placement top")
        extent = g.get("extent")
        if extent not in {"full_placement", "cutoff_to_toe"}:
            raise ValueError("Choose full_placement or cutoff_to_toe explicitly")
        selected_top = top if extent == "full_placement" else cutoff
        area = math.pi * diameter**2 / 4
        body, above = area * (cutoff - toe), area * (top - cutoff)
        allowance = number(g.get("allowance_m3"), "explicit allowance m3")
        theory = area * (selected_top - toe) + allowance
        if not all(math.isfinite(v) and v > 0 for v in (area, theory)):
            raise ValueError("Geometry produces zero/nonfinite area or theoretical volume")
        result["geometry"] = dict(
            g,
            diameter_m=diameter,
            toe_m=toe,
            cutoff_m=cutoff,
            placement_top_m=top,
            selected_top_m=selected_top,
            area_m2=area,
        )
        result["volumes"] = dict(
            body_m3=body, above_cutoff_m3=above, allowance_m3=allowance, theoretical_m3=theory
        )
        total, comparable, times = 0.0, True, []
        selected_allocations = 0
        seen = set()
        for ticket in request.get("tickets", []):
            tid = str(ticket.get("ticket_id", "")).strip().casefold()
            if not tid or tid in seen:
                raise ValueError("Duplicate/blank ticket ID in reconciliation")
            seen.add(tid)
            ledger = ticket_ledger(ticket)
            result["tickets"].append(dict(ticket_id=ticket["ticket_id"], **ledger))
            if ledger["unallocated_m3"] > 1e-9:
                result["warnings"].append(
                    f"Ticket {tid}: unallocated net balance {ledger['unallocated_m3']}m3"
                )
            for row in ledger["allocations"]:
                if row["pile_uuid"] != request["pile_uuid"]:
                    continue
                selected_allocations += 1
                total += row["placed_m3"]
                try:
                    ref = row["extent"]
                    if (
                        ref["datum"] != g["datum"]
                        or abs(length(ref["top_level"], ref["unit"]) - selected_top) > 1e-8
                        or abs(length(ref["toe_level"], ref["unit"]) - toe) > 1e-8
                    ):
                        raise ValueError("different datum/reference extent")
                    start, end = timestamp(row["placement_start"]), timestamp(row["placement_end"])
                    if start > end:
                        raise ValueError("placement times reversed")
                    times.append((start, end))
                except (KeyError, TypeError, ValueError) as error:
                    comparable = False
                    result["diagnostics"].append(
                        f"Allocation {row['allocation_id']}: extent/timestamp mismatch: {error}"
                    )
        result["volumes"]["placed_m3"] = total
        if not result["tickets"] or not selected_allocations:
            comparable = False
            result["diagnostics"].append("No concrete allocations recorded for selected pile UUID")
        if request.get("tickets_complete") is not True:
            result["warnings"].append(
                "Ticket completeness not confirmed; comparison is provisional"
            )
        result["warnings"].extend(request.get("missing_records", []))
        if comparable:
            result["comparison"] = {
                "difference_m3": total - theory,
                "actual_to_theoretical_ratio": total / theory,
                "percent_excess_deficit": 100 * (total - theory) / theory,
                "definition": "100*(net placed - theoretical)/theoretical; "
                "negative=recorded deficit",
            }
            result["status"] = "succeeded" if not result["warnings"] else "incomplete"
            result["warnings"].append(
                "Recorded discrepancy requires human review; no defect or adequacy diagnosis"
            )
        else:
            result["diagnostics"].append(
                "Reference extents do not support comparison; no ratio/difference issued"
            )
        pairs = request.get("measurements", [])
        if pairs:
            try:
                if not comparable or request.get("synchronized") is not True or len(pairs) < 2:
                    raise ValueError(
                        "Explicit synchronization, comparable totals and >=2 paired "
                        "readings required"
                    )
                curve, previous = [], None
                for row in pairs:
                    t = timestamp(row["time"])
                    level = length(row["level"], row["unit"])
                    amount = number(row["cumulative_m3"], "cumulative placed m3")
                    if (
                        row.get("datum") != g["datum"]
                        or not row.get("source")
                        or not row.get("measurement_reference")
                    ):
                        raise ValueError(
                            "Every pair needs matching datum, source and measurement reference"
                        )
                    if not min(x[0] for x in times) <= t <= max(x[1] for x in times):
                        raise ValueError("Pair timestamp outside recorded placement period")
                    if not toe - 1e-8 <= level <= selected_top + 1e-8 or amount > total + 1e-9:
                        raise ValueError("Pair outside placement extent/volume")
                    if previous and (
                        t <= previous[0] or level < previous[1] or amount < previous[2]
                    ):
                        raise ValueError("Nonmonotone synchronized readings")
                    previous = (t, level, amount)
                    curve.append(
                        dict(row, level_m=level, depth_m=selected_top - level, cumulative_m3=amount)
                    )
                if (
                    abs(curve[0]["level_m"] - toe) > 1e-8
                    or curve[0]["cumulative_m3"] > 1e-9
                    or abs(curve[-1]["level_m"] - selected_top) > 1e-8
                    or abs(curve[-1]["cumulative_m3"] - total) > 1e-9
                ):
                    raise ValueError(
                        "Paired endpoints must cover the recorded extent and net volume"
                    )
                result["curve"] = curve
                result["depth_plot_status"] = "Supported: synchronized recorded points only"
            except (ValueError, KeyError, TypeError) as error:
                result["diagnostics"].append("Depth curve unavailable: " + str(error))
        return result
    except (KeyError, ValueError, TypeError, OverflowError) as error:
        result["diagnostics"].append(str(error))
        result.pop("comparison", None)
        return result
