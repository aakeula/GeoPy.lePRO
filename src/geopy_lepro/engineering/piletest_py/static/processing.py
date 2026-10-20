"""Pure observation processing, explicit schedule checks and method dispatch."""

import math

from geopy_lepro.domain.static_tests import (
    LOAD_UNITS,
    MOVEMENT_UNITS,
    converted,
    finite,
    instant,
    setup_findings,
    validate_readings,
)

from .interpretation import REFERENCE, interpret

METHOD = "static-compression-processing-v1"


def process(request, cancelled=lambda: False, progress=lambda done, total: None):
    result = dict(
        method=METHOD,
        method_version="1",
        scope="Top-down static axial compression",
        status="incomplete",
        execution_completeness="incomplete",
        engineering_acceptance="pending_engineering_review",
        warnings=[
            "EXPERIMENTAL; independent engineering acceptance pending",
            "No automatic approved working load or foundation certification",
            "Observed hold coverage is not proof of full test-procedure compliance",
        ],
        findings=[],
        processed=[],
        stages=[],
        interpretations=[],
        creep=[],
        plots=[],
        stage_plots={},
        references=[REFERENCE],
        equations=[
            "corrected gauge=sign*unit_normalized(raw-zero)+explicit_reference_adjustment",
            "representative movement=explicit single gauge or "
            "arithmetic mean of selected available gauges",
            "creep rate=(s2-s1)/(t2-t1) mm/min; logarithmic "
            "movement=(s2-s1)/log10(t2/t1) mm/log cycle",
        ],
        configured_checks=[],
        acceptance_outcome="incomplete",
    )

    def finding(message, reading=None, severity="error"):
        result["findings"].append(dict(severity=severity, reading_id=reading, message=str(message)))

    try:
        if (
            request.get("synthetic") is not True
            and request.get("experimental_preliminary") is not True
        ):
            raise ValueError(
                "Live static-test processing gated pending named independent engineering acceptance"
            )
        setup = request["setup"]
        settings = request["settings"]
        raw = request["readings"]
        if len(raw) > 20000:
            raise ValueError("Static reading limit is20000")
        instruments = {i["id"]: i for i in setup.get("instruments", [])}
        selected = settings["selected_gauges"]
        if (
            not selected
            or len(selected) != len(set(selected))
            or any(
                k not in instruments or instruments[k]["kind"] != "displacement" for k in selected
            )
        ):
            raise ValueError("Choose distinct declared displacement gauges")
        for text in setup_findings(setup):
            unused = any(
                text.startswith(f"Instrument {key}:")
                and key not in selected
                and item["kind"] == "displacement"
                and settings.get("channel_exclusions", {}).get(key)
                for key, item in instruments.items()
            )
            finding(text, severity="warning" if unused else "error")
        gauge_method = settings["gauge_method"]
        if gauge_method not in {"single", "arithmetic_mean"} or (
            gauge_method == "single" and len(selected) != 1
        ):
            raise ValueError("Explicit single or arithmetic-mean gauge selection required")
        for key, item in instruments.items():
            if (
                item["kind"] == "displacement"
                and key not in selected
                and not settings.get("channel_exclusions", {}).get(key)
            ):
                raise ValueError("Justify excluded gauge " + key)
        policy = settings["missing_channel_policy"]
        minimum = finite(settings["minimum_channels"])
        if (
            minimum != int(minimum)
            or minimum < 1
            or minimum > len(selected)
            or policy not in {"all_required", "available_mean"}
        ):
            raise ValueError("Explicit valid missing-channel policy/minimum required")
        if policy == "all_required" and minimum != len(selected):
            raise ValueError("All-required policy needs all selected channels")
        spread_limit = finite(settings["gauge_disagreement_mm"])
        if spread_limit < 0 or not settings["gauge_disagreement_source"]:
            raise ValueError("Explicit sourced nonnegative gauge disagreement threshold required")
        zeros = {}
        for key in selected:
            zero = settings["zero_adjustments"][key]
            if not zero["source"]:
                raise ValueError("Zero correction source/reason required")
            zeros[key] = converted(zero["value"], zero["unit"], MOVEMENT_UNITS)
        exclusions = settings.get("exclusions", {})
        known_ids = {r.get("id") for r in raw}
        if any(k not in known_ids or not str(v).strip() for k, v in exclusions.items()):
            raise ValueError("Every excluded reading must exist and have a reason")
        positions = {r.get("id"): i for i, r in enumerate(raw)}
        kept = [r for r in raw if r.get("id") not in exclusions]
        result["excluded_readings"] = [
            dict(reading=r, reason=exclusions[r["id"]]) for r in raw if r.get("id") in exclusions
        ]
        validation = validate_readings(kept, setup)
        result["findings"].extend(validation["findings"])
        origin = next((instant(r["timestamp"]) for r in validation["normalized"] if r), None)
        stage_start = {}
        seen_stages = []
        previous = None
        schedule = {stage["id"]: stage for stage in setup.get("schedule", [])}
        for index, row in enumerate(validation["normalized"]):
            if cancelled():
                raise InterruptedError("Static processing cancelled")
            if index % 100 == 0:
                progress(index, len(kept))
            if row is None:
                continue
            row = dict(row)
            row["source_position"] = positions.get(row["id"], index)
            key = row["id"]
            t = instant(row["timestamp"])
            stage_start.setdefault(row["stage"], t)
            row.update(
                elapsed_seconds=(t - origin).total_seconds(),
                stage_elapsed_seconds=(t - stage_start[row["stage"]]).total_seconds(),
                corrected_gauges_mm={},
                settlement_mm=None,
                corrections=[],
            )
            try:
                loadzero = settings["load_zero_adjustments"][row["load_source"]]
                if not loadzero["source"]:
                    raise ValueError("Explicit load zero source required")
                basis = row.get("instrument_basis", instruments)
                sign = 1 if basis[row["load_source"]]["positive"] == "compression" else -1
                row["load_kN"] -= converted(loadzero["value"], loadzero["unit"], LOAD_UNITS) * sign
                if row["load_kN"] < 0:
                    raise ValueError("Negative corrected compression load")
                for gauge in selected:
                    value = row["raw_gauges_mm"].get(gauge)
                    if value is None:
                        continue
                    zero_mm = zeros[gauge] * (1 if basis[gauge]["positive"] == "down" else -1)
                    value -= zero_mm
                    row["corrections"].append(dict(channel=gauge, zero_mm=zero_mm))
                    if row["reference"] != setup["reference_id"]:
                        decision = settings["reference_adjustments"][key]
                        if not decision["reason"]:
                            raise ValueError("Reference change requires a reason")
                        adjustment = decision["channels"][gauge]
                        delta = converted(adjustment["value"], adjustment["unit"], MOVEMENT_UNITS)
                        value += delta
                        row["corrections"].append(
                            dict(
                                channel=gauge,
                                reference_adjustment_mm=delta,
                                reason=decision["reason"],
                            )
                        )
                    row["corrected_gauges_mm"][gauge] = value
                available = list(row["corrected_gauges_mm"].values())
                if len(available) < minimum:
                    raise ValueError("Missing required selected gauge channels")
                if len(available) < len(selected):
                    finding(
                        "Missing gauge used under explicit available-mean policy", key, "warning"
                    )
                spread = max(available) - min(available)
                row["gauge_spread_mm"] = spread
                if spread > spread_limit:
                    raise ValueError("Gauge disagreement exceeds configured threshold")
                if row.get("interruption") and not settings.get("interruption_decisions", {}).get(
                    key
                ):
                    raise ValueError("Unresolved interruption; record processing decision")
                row["settlement_mm"] = math.fsum(available) / len(available)
            except (ValueError, KeyError, TypeError) as error:
                finding(error, key)
            stage = schedule.get(row["stage"])
            if stage is None:
                finding("Reading stage absent from approved schedule", key)
            elif row["event"] != stage["event"]:
                finding("Reading event differs from schedule", key)
            if not previous or row["stage"] != previous["stage"]:
                if row["stage"] in seen_stages:
                    finding(
                        "Stage reappears non-contiguously; separate stages/branches explicitly", key
                    )
                seen_stages.append(row["stage"])
            if previous and row["branch"] == previous["branch"]:
                delta = row["load_kN"] - previous["load_kN"]
                if row["event"] in {"loading", "reloading"} and delta < 0:
                    finding("Load drops on declared compression branch", key)
                if row["event"] in {"unloading", "recovery"} and delta > 0:
                    finding("Load rises on declared unloading branch", key)
            result["processed"].append(row)
            previous = row
        progress(len(kept), len(kept))
        expected = [s["id"] for s in setup.get("schedule", [])]
        if seen_stages != expected:
            finding("Missing/out-of-order schedule stages; no automatic stage insertion")
        for stage in setup.get("schedule", []):
            values = [r for r in result["processed"] if r["stage"] == stage["id"]]
            if not values:
                finding("Missing stage " + stage["id"])
                continue
            try:
                target = converted(stage["target_load"], stage["load_unit"], LOAD_UNITS)
                tolerance = converted(stage["load_tolerance"], stage["load_unit"], LOAD_UNITS)
                hold = finite(stage["minimum_hold_seconds"])
                seconds = (
                    instant(values[-1]["timestamp"]) - instant(values[0]["timestamp"])
                ).total_seconds()
                if seconds < hold or (hold > 0 and len(values) < 2):
                    finding("Insufficient observed hold coverage: " + stage["id"])
                check = values if stage["event"] in {"holding", "recovery"} else [values[-1]]
                if any(abs(p["load_kN"] - target) > tolerance for p in check):
                    finding("Load outside supplied schedule target/tolerance: " + stage["id"])
                result["stages"].append(
                    dict(
                        stage=stage["id"],
                        observed_seconds=seconds,
                        minimum_seconds=hold,
                        readings=len(values),
                        target_kN=target,
                        tolerance_kN=tolerance,
                    )
                )
            except (ValueError, KeyError, TypeError) as error:
                finding(error)
        valid = [r for r in result["processed"] if r["settlement_mm"] is not None]
        result["observed"] = {
            "maximum_applied_load_kN": max(
                (r["load_kN"] for r in result["processed"]), default=None
            ),
            "maximum_movement_mm": max((r["settlement_mm"] for r in valid), default=None),
            "residual_movement_mm": next(
                (
                    r["settlement_mm"]
                    for r in reversed(valid)
                    if r["load_kN"] == 0 and r["event"] in {"unloading", "recovery"}
                ),
                None,
            ),
        }
        by_id = {r["id"]: r for r in valid}
        for config in settings.get("creep_windows", []):
            try:
                a, b = by_id[config["start_id"]], by_id[config["end_id"]]
                if a["stage"] != b["stage"] or a["event"] != "holding" or b["event"] != "holding":
                    raise ValueError("Creep needs two observed same-stage hold readings")
                t1, t2 = a["stage_elapsed_seconds"], b["stage_elapsed_seconds"]
                if not 0 < t1 < t2:
                    raise ValueError("Creep times must satisfy0<t1<t2 after stage origin")
                if abs(a["load_kN"] - b["load_kN"]) > converted(
                    schedule[a["stage"]]["load_tolerance"],
                    schedule[a["stage"]]["load_unit"],
                    LOAD_UNITS,
                ):
                    raise ValueError("Creep window load is not held within configured tolerance")
                movement = b["settlement_mm"] - a["settlement_mm"]
                result["creep"].append(
                    dict(
                        config,
                        stage=a["stage"],
                        t1_seconds=t1,
                        t2_seconds=t2,
                        movement_mm=movement,
                        rate_mm_per_min=movement / ((t2 - t1) / 60),
                        log_cycle_mm=movement / math.log10(t2 / t1),
                    )
                )
            except (KeyError, ValueError, TypeError) as error:
                finding("Creep unavailable: " + str(error))
        complete = not any(f["severity"] == "error" for f in result["findings"])
        result["status"] = result["execution_completeness"] = (
            "complete_observations" if complete else "incomplete"
        )
        for config in settings.get("interpretations", []):
            result["interpretations"].append(
                interpret(valid, config)
                if complete
                else dict(
                    method=config.get("method"),
                    method_version="1",
                    outcome="insufficient_data",
                    configuration=config,
                    diagnostics=[
                        "Resolve processing/evidence/schedule errors before interpretation"
                    ],
                )
            )
        for rule in request.get("requirements", {}).get("rules", []):
            check = dict(rule, outcome="incomplete")
            try:
                if not rule["id"] or not rule["source"]:
                    raise ValueError("Requirement ID/source required")
                limit = finite(rule["limit"])
                if limit < 0:
                    raise ValueError("Explicit nonnegative limit required")
                if not complete:
                    raise ValueError("Execution/evidence incomplete")
                if rule["kind"] == "settlement_at_load":
                    q = finite(rule["load_kN"])
                    tolerance = finite(rule["load_tolerance_kN"])
                    if tolerance < 0:
                        raise ValueError("Nonnegative explicit load tolerance required")
                    candidates = [
                        r["settlement_mm"]
                        for r in valid
                        if r["branch"] == rule["branch"] and abs(r["load_kN"] - q) <= tolerance
                    ]
                    if not candidates:
                        raise ValueError("No observed reading at configured load/branch")
                    value = max(candidates)
                    unit = "mm"
                elif rule["kind"] == "residual_movement":
                    value = result["observed"]["residual_movement_mm"]
                    unit = "mm"
                    if value is None:
                        raise ValueError("No observed zero-load residual")
                elif rule["kind"] == "creep_rate":
                    values = [
                        p["rate_mm_per_min"] for p in result["creep"] if p["stage"] == rule["stage"]
                    ]
                    if not values:
                        raise ValueError("No supported selected creep window")
                    value = max(values)
                    unit = "mm/min"
                else:
                    raise ValueError("Unsupported project requirement type")
                if rule["unit"] != unit:
                    raise ValueError("Requirement unit must explicitly match " + unit)
                check.update(
                    observed=value,
                    outcome="within_configured_limit"
                    if value <= limit
                    else "exceeds_configured_limit",
                )
            except (ValueError, KeyError, TypeError) as error:
                check["diagnostic"] = str(error)
            result["configured_checks"].append(check)
        checks = result["configured_checks"]
        if checks and all(c["outcome"] != "incomplete" for c in checks):
            result["acceptance_outcome"] = (
                "exceeds_configured_requirements"
                if any(c["outcome"] == "exceeds_configured_limit" for c in checks)
                else "within_configured_requirements_pending_review"
            )
        result["plots"] = plot_specs(result["processed"], result["interpretations"])
        for stage in expected:
            result["stage_plots"][stage] = plot_specs(
                [r for r in result["processed"] if r["stage"] == stage], []
            )
        return result
    except (KeyError, ValueError, TypeError, OverflowError, ZeroDivisionError) as error:
        finding(error)
        return result


def plot_specs(rows, interpretations):
    """Serializable figure specs with normalized conventions; renderers only display."""
    if not rows:
        return []
    specs = []
    for name, x, y, xlabel, ylabel, down in (
        (
            "Load versus settlement",
            "load_kN",
            "settlement_mm",
            "Applied compression load (kN)",
            "Representative settlement (mm), positive down",
            True,
        ),
        (
            "Settlement versus time",
            "elapsed_seconds",
            "settlement_mm",
            "Elapsed test time (s)",
            "Representative settlement (mm), positive down",
            True,
        ),
        (
            "Applied load versus time",
            "elapsed_seconds",
            "load_kN",
            "Elapsed test time (s)",
            "Applied compression load (kN)",
            False,
        ),
    ):
        series = []
        current = None
        last_index = -2
        for index, row in enumerate(rows):
            if row.get(x) is None or row.get(y) is None:
                current = None
                continue
            if (
                current is None
                or current["branch"] != row["branch"]
                or row.get("source_position", index) != last_index + 1
            ):
                current = dict(label=row["branch"], branch=row["branch"], points=[])
                series.append(current)
            current["points"].append([row[x], row[y], row["id"], row["stage"]])
            last_index = row.get("source_position", index)
        specs.append(
            dict(title=name, xlabel=xlabel, ylabel=ylabel, positive_down=down, series=series)
        )
    series = []
    for gauge in sorted({g for r in rows for g in r["raw_gauges_mm"]}):
        points = [
            [r["elapsed_seconds"], r["raw_gauges_mm"][gauge], r["id"], r["stage"]]
            for r in rows
            if r["raw_gauges_mm"].get(gauge) is not None
        ]
        series.append(
            dict(
                label="Raw normalized " + gauge + " (zero uncorrected; exclusions apply)",
                branch=gauge,
                points=points,
                scatter=True,
            )
        )
    specs.append(
        dict(
            title="Individual displacement gauges",
            xlabel="Elapsed test time (s)",
            ylabel="Raw normalized movement (mm), positive down",
            positive_down=True,
            series=series,
        )
    )
    for item in interpretations:
        name = item.get("method")
        if item.get("trace"):
            trace = item["trace"]
            specs.append(
                dict(
                    title=str(name) + " · " + item["outcome"],
                    xlabel="Applied load (kN)",
                    ylabel="Settlement / criterion (mm), positive down",
                    positive_down=True,
                    series=[
                        dict(
                            label="Selected observed",
                            points=[[p["load_kN"], p["observed_mm"]] for p in trace],
                        ),
                        dict(
                            label="Criterion",
                            points=[[p["load_kN"], p["criterion_mm"]] for p in trace],
                        ),
                    ],
                )
            )
        models = item.get("regressions", [item["regression"]] if item.get("regression") else [])
        if models:
            series = []
            for index, model in enumerate(models, 1):
                series.extend(
                    [
                        dict(
                            label=f"Selected window {index}",
                            points=[[p["x"], p["y"]] for p in model["points"]],
                            scatter=True,
                        ),
                        dict(
                            label=f"OLS window {index}",
                            points=[[p["x"], p["predicted"]] for p in model["points"]],
                        ),
                    ]
                )
            specs.append(
                dict(
                    title=str(name) + " · " + item["outcome"],
                    xlabel="Settlement (mm)" if name == "chin_kondner" else "log10(load / kN)",
                    ylabel="s/Q (mm/kN)" if name == "chin_kondner" else "log10(settlement / mm)",
                    positive_down=False,
                    series=series,
                )
            )
    return specs
