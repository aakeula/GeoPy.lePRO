"""Explicit differences and elapsed-UTC interval rates; no I/O or defaults."""

from datetime import timedelta
from decimal import Decimal

from geopy_lepro.domain.monitoring import canonical_unit, compatible, number, timestamp


def crosses(value, threshold):
    if (
        threshold.get("direction") not in {"greater", "less", "absolute_greater"}
        or type(threshold.get("inclusive")) is not bool
    ):
        raise ValueError("Explicit supported threshold direction and boundary required")
    value = number(value)
    limit = number(threshold["value"])
    if threshold["direction"] == "absolute_greater" and limit < 0:
        raise ValueError("Absolute threshold requires a nonnegative limit")
    direction = threshold["direction"]
    if direction == "absolute_greater":
        value = abs(value)
    return (
        (value >= limit if threshold["inclusive"] else value > limit)
        if direction != "less"
        else (value <= limit if threshold["inclusive"] else value < limit)
    )


def process(model):
    """Inputs contain exact point/baseline/observation/configuration revisions."""
    asof = timestamp(model["as_of"])
    points, baselines = model["points"], model["baselines"]
    rows, differences, diagnostics, candidates = [], [], [], []
    by_point = {}
    for key, p in points.items():
        observations = sorted(
            (
                o
                for o in model["observations"]
                if o["point_key"] == key
                and o["series_id"] == p["series_id"]
                and timestamp(o["timestamp"]) <= asof
            ),
            key=lambda o: timestamp(o["timestamp"]),
        )
        baseline = baselines.get(key)
        previous = None
        good = []
        if p["benchmark_stability"] != "evidence_attached":
            diagnostics.append(key + ": reference benchmark stability unverified")
        if p["calibration_status"] == "pending":
            diagnostics.append(key + ": calibration evidence pending")
        if not p.get("schedule"):
            diagnostics.append(key + ": observation schedule not configured")
        if baseline is None:
            diagnostics.append(key + ": baseline not selected; changes unavailable")
        for o in observations:
            row = dict(
                o,
                raw_unit=o["unit"],
                point_id=p["point_id"],
                quantity=p["quantity"],
                unit=canonical_unit(p),
                sign=p["sign"],
                baseline=baseline,
                change=None,
                rate=None,
                interval_start=None,
                interval_end=None,
                interval_days=None,
            )
            if o["quality"] != "good" or o["value"] is None:
                candidates.append(
                    dict(
                        category="data_quality",
                        source=o["key"],
                        source_revision=o["revision"],
                        point_key=key,
                        message="Observation quality: " + o["quality"],
                        assessment=dict(observation=o),
                    )
                )
                diagnostics.append(o["key"] + ": no movement calculated for " + o["quality"])
                previous = None
            else:
                good.append(o)
                if baseline and timestamp(o["timestamp"]) >= timestamp(baseline["timestamp"]):
                    if baseline["series_id"] != p["series_id"]:
                        raise ValueError("Baseline belongs to an incompatible instrument series")
                    row["change"] = float(
                        Decimal(str(o["value"])) - Decimal(str(baseline["value"]))
                    )
                    if previous:
                        days = (
                            timestamp(o["timestamp"]) - timestamp(previous["timestamp"])
                        ).total_seconds() / 86400
                        if days <= 0:
                            raise ValueError("Duplicate or unordered observation epoch")
                        row.update(
                            rate=float(
                                (Decimal(str(o["value"])) - Decimal(str(previous["value"])))
                                / Decimal(str(days))
                            ),
                            interval_start=previous["timestamp"],
                            interval_end=o["timestamp"],
                            interval_days=days,
                        )
                    previous = o
            rows.append(row)
        by_point[key] = [r for r in rows if r["point_key"] == key and r["change"] is not None]
        schedule = p.get("schedule")
        if p["state"] == "installed" and schedule:
            first = timestamp(schedule["start_at"])
            interval = timedelta(hours=number(schedule["interval_hours"]))
            tolerance = timedelta(hours=number(schedule["tolerance_hours"]))
            slots = max(0, int((asof - first) / interval) + 1)
            if slots > 2000:
                raise ValueError(
                    "Schedule exceeds 2000 slots per processing run; "
                    "select a later schedule revision"
                )
            for i in range(slots):
                due = first + i * interval
                if due + tolerance < asof and not any(
                    abs(timestamp(o["timestamp"]) - due) <= tolerance for o in good
                ):
                    candidates.append(
                        dict(
                            category="overdue",
                            source=key,
                            source_revision=p["revision"],
                            point_key=key,
                            message="Missing/overdue scheduled good observation",
                            assessment=dict(due=due.isoformat(), schedule=schedule),
                        )
                    )
    for pair in model["comparisons"]:
        a, b = pair["a"], pair["b"]
        if a == b or not compatible(points[a], points[b]):
            raise ValueError(
                "Differential points require compatible quantity, units, "
                "signs, CRS, datum and reference benchmark"
            )
        ba, bb = baselines.get(a), baselines.get(b)
        if not ba or not bb or timestamp(ba["timestamp"]) != timestamp(bb["timestamp"]):
            raise ValueError("Differential baselines require the same explicit epoch")
        aa = {timestamp(r["timestamp"]): r for r in by_point[a]}
        ab = {timestamp(r["timestamp"]): r for r in by_point[b]}
        for instant in sorted(aa.keys() | ab.keys()):
            if instant not in aa or instant not in ab:
                diagnostics.append(
                    f"{a} minus {b}: unaligned observations at {instant.isoformat()}; "
                    "no interpolation"
                )
                continue
            ra, rb = aa[instant], ab[instant]
            differences.append(
                dict(
                    a=a,
                    b=b,
                    timestamp=instant.isoformat(),
                    value=float(Decimal(str(ra["change"])) - Decimal(str(rb["change"]))),
                    unit=ra["unit"],
                    sign="A change minus B change",
                    sources=[ra["key"], rb["key"]],
                    revisions=[ra["revision"], rb["revision"]],
                    baselines=[ba, bb],
                )
            )
    assessments = []
    for t in model["thresholds"]:
        candidates_for_t = differences if t["metric"] == "differential" else rows
        for row in candidates_for_t:
            if t["metric"] == "differential":
                if [row["a"], row["b"]] != t["point_keys"]:
                    continue
                value = row["value"]
                source, rev = row["sources"], row["revisions"]
            else:
                if row["point_key"] not in t["point_keys"] or row["quality"] != "good":
                    continue
                value = row[{"reading": "value", "change": "change", "rate": "rate"}[t["metric"]]]
                source, rev = row["key"], row["revision"]
            if value is None:
                continue
            hit = crosses(value, t)
            assessment = dict(
                threshold=t,
                source=source,
                source_revision=rev,
                timestamp=row["timestamp"],
                value=value,
                exceeds=hit,
                result="EXCEEDANCE" if hit else "not exceeded; not an adequacy conclusion",
                review=t["review"],
                provisional=t["review"] != "approved",
                reading=row,
            )
            assessments.append(assessment)
            if hit:
                candidates.append(
                    dict(
                        category="threshold",
                        source=source,
                        source_revision=rev,
                        point_key=t["point_keys"][0],
                        message=t["level"]
                        + " threshold exceeded"
                        + (" (PROVISIONAL)" if t["review"] != "approved" else ""),
                        assessment=assessment,
                    )
                )
    point_threshold_status = {}
    for key in points:
        configured = [t for t in model["thresholds"] if key in t["point_keys"]]
        assessed = [a for a in assessments if key in a["threshold"]["point_keys"]]
        point_threshold_status[key] = (
            "not configured"
            if not configured
            else "configured; no eligible assessment"
            if not assessed
            else "evaluated; provisional"
            if any(t["review"] != "approved" for t in configured)
            else "evaluated against locally reviewed limits; no adequacy conclusion"
        )
    return dict(
        point_threshold_status=point_threshold_status,
        rows=rows,
        differences=differences,
        diagnostics=diagnostics,
        assessments=assessments,
        event_candidates=candidates,
        threshold_status="evaluated" if model["thresholds"] else "not configured",
        assumptions=[
            "delta = reading - selected baseline; signs remain those of the measured quantity",
            "rate = (x2-x1)/elapsed UTC days; intervals shown; "
            "invalid/missing data interrupt rates",
            "differential = change A - change B; exactly equal observation and baseline epochs",
            "No interpolation or automatic closure; no structural adequacy or capacity inference",
        ],
        as_of=model["as_of"],
    )
