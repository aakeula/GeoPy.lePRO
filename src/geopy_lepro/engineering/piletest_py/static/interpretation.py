"""Four distinct, explicit-window methods; no standard acceptance or inferred failure."""

import math

from geopy_lepro.domain.static_tests import (
    AREA_UNITS,
    LENGTH_UNITS,
    MODULUS_UNITS,
    converted,
    finite,
    instant,
)

REFERENCE = (
    "FHWA-HRT-04-107 (2006), pp37-44; FHWA GEC8 "
    "figure6.1; "
    "docs/engineering/methods/Static_Tests_v1.md"
)
METHODS = ("davisson", "chin_kondner", "de_beer", "diameter_fraction")


def method_registry():
    return [
        dict(
            id=name,
            version="1",
            availability="synthetic_only",
            reviewer=None,
            source=REFERENCE,
            limitation="Independent acceptance pending; no approved working load",
        )
        for name in METHODS
    ]


def window(rows, ids):
    if not isinstance(ids, list) or len(ids) < 2 or len(ids) != len(set(ids)):
        raise ValueError("Select >=2 distinct observed reading IDs")
    by_id = {p["id"]: p for p in rows}
    points = []
    for key in ids:
        point = by_id.get(key)
        if not point or point.get("settlement_mm") is None:
            raise ValueError("Selected reading missing/excluded/invalid: " + str(key))
        if point["event"] not in {"loading", "holding", "reloading"}:
            raise ValueError("Unloading/recovery cannot enter compression interpretation")
        if point["settlement_mm"] < 0:
            raise ValueError("Negative movement in interpretation window")
        points.append(point)
    if len({p["branch"] for p in points}) != 1:
        raise ValueError("Choose one explicit loading/reloading branch")
    for previous, current in zip(points, points[1:], strict=False):
        if (
            current["load_kN"] <= previous["load_kN"]
            or current["settlement_mm"] < previous["settlement_mm"]
            or instant(current["timestamp"]) <= instant(previous["timestamp"])
        ):
            raise ValueError(
                "Window requires chronological strictly increasing load and nondecreasing movement"
            )
    return points


def fit(x, y, minimum_span, minimum_slope):
    if len(x) < 3 or max(x) - min(x) < minimum_span:
        raise ValueError("Insufficient distinct regression span")
    mean_x = math.fsum(x) / len(x)
    mean_y = math.fsum(y) / len(y)
    xx = math.fsum((v - mean_x) ** 2 for v in x)
    if xx <= 0:
        raise ValueError("Singular regression window")
    slope = math.fsum((a - mean_x) * (b - mean_y) for a, b in zip(x, y, strict=True)) / xx
    intercept = mean_y - slope * mean_x
    residuals = [b - (intercept + slope * a) for a, b in zip(x, y, strict=True)]
    sse = math.fsum(v * v for v in residuals)
    sst = math.fsum((v - mean_y) ** 2 for v in y)
    r2 = 1 - sse / sst if sst > 0 else None
    if not math.isfinite(slope) or slope <= minimum_slope:
        raise ValueError("Nonpositive/unstable regression slope")
    return dict(
        slope=slope,
        intercept=intercept,
        r2=r2,
        sse=sse,
        residuals=residuals,
        points=[dict(x=a, y=b, predicted=intercept + slope * a) for a, b in zip(x, y, strict=True)],
        x_span=max(x) - min(x),
    )


def controls(config):
    q = config["quality"]
    values = {
        k: finite(q[k], k)
        for k in (
            "minimum_r2",
            "minimum_x_span",
            "minimum_positive_slope",
            "max_loo_relative_change",
        )
    }
    if (
        not 0 <= values["minimum_r2"] <= 1
        or any(
            values[k] <= 0
            for k in ("minimum_x_span", "minimum_positive_slope", "max_loo_relative_change")
        )
        or not q.get("source")
    ):
        raise ValueError("Explicit sourced numerical quality controls required")
    return values


def crossings(points, line):
    trace = [
        dict(
            reading_id=p["id"],
            load_kN=p["load_kN"],
            observed_mm=p["settlement_mm"],
            criterion_mm=line(p["load_kN"]),
        )
        for p in points
    ]
    differences = [p["observed_mm"] - p["criterion_mm"] for p in trace]
    if differences[0] >= 0:
        return dict(
            outcome="insufficient_data",
            diagnostics=["Window begins at/above criterion; no observed lower bracket"],
            trace=trace,
        )
    roots = []
    for i in range(1, len(points)):
        a, b = differences[i - 1], differences[i]
        if a < 0 <= b:
            weight = -a / (b - a)
            q = points[i - 1]["load_kN"] + weight * (
                points[i]["load_kN"] - points[i - 1]["load_kN"]
            )
            s = points[i - 1]["settlement_mm"] + weight * (
                points[i]["settlement_mm"] - points[i - 1]["settlement_mm"]
            )
            roots.append(
                dict(load_kN=q, settlement_mm=s, bracket_ids=[points[i - 1]["id"], points[i]["id"]])
            )
        elif a > 0 and b < 0:
            roots.append(dict(reverse_crossing=True))
    if len(roots) > 1:
        return dict(
            outcome="inconclusive", trace=trace, diagnostics=["Multiple criterion crossings"]
        )
    if not roots:
        return dict(
            outcome="criterion_not_reached",
            trace=trace,
            diagnostics=["No observed intersection; maximum test load is not ultimate capacity"],
        )
    return dict(outcome="criterion_reached", trace=trace, **roots[0])


def interpret(rows, config):
    name = config.get("method")
    result = dict(
        method=name,
        method_version="1",
        source=REFERENCE,
        outcome="insufficient_data",
        diagnostics=[],
        assumptions=["Explicit selected branch/window; not an approved working load"],
        configuration=config,
    )
    try:
        if name not in METHODS:
            raise ValueError("Unsupported interpretation method")
        if (
            config.get("applicability_confirmed") is not True
            or not config.get("source")
            or not config.get("applicability_notes")
        ):
            raise ValueError(
                "Explicit source and method-specific applicability acknowledgement required"
            )
        points = window(rows, config["window_ids"])
        result["window_ids"] = [p["id"] for p in points]
        if name == "davisson":
            d = converted(config["diameter"], config["length_unit"], LENGTH_UNITS)
            length = converted(config["axial_length"], config["length_unit"], LENGTH_UNITS)
            area = converted(config["area"], config["area_unit"], AREA_UNITS)
            modulus = converted(config["modulus"], config["modulus_unit"], MODULUS_UNITS)
            if min(d, length, area, modulus) <= 0 or not config.get("stiffness_source"):
                raise ValueError(
                    "Positive explicitly sourced diameter/length/area/modulus required"
                )
            profile = config["profile"]
            if profile not in {"fhwa2006_metric", "fhwa_gec8_customary"}:
                raise ValueError("Choose metric4mm or customary0.15inch profile explicitly")
            offset = 0.004 if profile == "fhwa2006_metric" else 0.15 * 0.0254
            slope = length / (area * modulus) * 1000
            result.update(
                elastic_slope_mm_per_kN=slope,
                offset_mm=(offset + d / 120) * 1000,
                equation="s_mm=1000*(Q_kN*L_m/(A_m2*E_kPa)+offset_m+D_m/120)",
            )
            result.update(crossings(points, lambda q: slope * q + result["offset_mm"]))
        elif name == "diameter_fraction":
            diameter = converted(config["diameter"], config["length_unit"], LENGTH_UNITS) * 1000
            fraction = finite(config["fraction"])
            if diameter <= 0 or fraction <= 0:
                raise ValueError("Positive sourced diameter and explicit fraction required")
            result.update(
                threshold_mm=diameter * fraction,
                equation="movement_threshold_mm=explicit_fraction*diameter_mm",
            )
            result.update(crossings(points, lambda q: result["threshold_mm"]))
        elif name == "chin_kondner":
            quality = controls(config)
            if not 4 <= len(points) <= 200:
                raise ValueError("Select4–200 points for regression and leave-one-out checks")
            x = [p["settlement_mm"] for p in points]
            if min(x) <= 0 or any(p["load_kN"] <= 0 for p in points):
                raise ValueError("Positive movement/load required for s/Q")
            if any(b <= a for a, b in zip(x, x[1:], strict=False)):
                raise ValueError("Distinct increasing settlements required")
            dt = [
                (instant(b["timestamp"]) - instant(a["timestamp"])).total_seconds()
                for a, b in zip(points, points[1:], strict=False)
            ]
            tolerance = finite(config["time_increment_tolerance_seconds"])
            if tolerance < 0 or max(dt) - min(dt) > tolerance:
                raise ValueError(
                    "Selected time increments are not constant within supplied tolerance"
                )
            y = [p["settlement_mm"] / p["load_kN"] for p in points]
            model = fit(x, y, quality["minimum_x_span"], quality["minimum_positive_slope"])
            result.update(regression=model, equation="s/Q=a+b*s; extrapolated_asymptote_kN=1/b")
            if (
                model["intercept"] <= 0
                or model["r2"] is None
                or model["r2"] < quality["minimum_r2"]
            ):
                raise ValueError(
                    "Nonphysical intercept or fit below explicitly configured quality threshold"
                )
            estimate = 1 / model["slope"]
            loo = [
                1
                / fit(
                    x[:i] + x[i + 1 :],
                    y[:i] + y[i + 1 :],
                    quality["minimum_x_span"],
                    quality["minimum_positive_slope"],
                )["slope"]
                for i in range(len(x))
            ]
            sensitivity = max(abs(v - estimate) / estimate for v in loo)
            result.update(leave_one_out_kN=loo, relative_sensitivity=sensitivity)
            if sensitivity > quality["max_loo_relative_change"] or estimate <= max(
                p["load_kN"] for p in points
            ):
                raise ValueError("Unstable/non-extrapolative Chin window")
            result.update(
                outcome="extrapolated_estimate",
                load_kN=estimate,
                maximum_observed_load_kN=max(p["load_kN"] for p in points),
                extrapolation_ratio=estimate / max(p["load_kN"] for p in points),
                diagnostics=[
                    "Extrapolated asymptote may overestimate resistance; "
                    "high R2 alone does not establish reliability"
                ],
            )
        else:
            quality = controls(config)
            second = window(rows, config["second_window_ids"])
            window(rows, config["window_ids"] + config["second_window_ids"])
            if not 4 <= len(points) <= 200 or not 4 <= len(second) <= 200:
                raise ValueError("Each DeBeer window requires4–200 positive points")
            groups = []
            for group in (points, second):
                if any(p["load_kN"] <= 0 or p["settlement_mm"] <= 0 for p in group):
                    raise ValueError("Positive log-log inputs required")
                x = [math.log10(p["load_kN"]) for p in group]
                y = [math.log10(p["settlement_mm"]) for p in group]
                groups.append((x, y))
            models = [
                fit(x, y, quality["minimum_x_span"], quality["minimum_positive_slope"])
                for x, y in groups
            ]
            result.update(
                regressions=models,
                equation="log10(s)=a+b*log10(Q); fitted_yield_Q=10**((a2-a1)/(b1-b2))",
            )

            def intersection(a, b):
                if b["slope"] - a["slope"] <= quality["minimum_positive_slope"]:
                    raise ValueError("Parallel or inappropriate log-log slopes")
                value = 10 ** ((b["intercept"] - a["intercept"]) / (a["slope"] - b["slope"]))
                if not points[-1]["load_kN"] <= value <= second[0]["load_kN"]:
                    raise ValueError("Yield intersection outside observed gap between windows")
                return value

            if any(m["r2"] is None or m["r2"] < quality["minimum_r2"] for m in models):
                raise ValueError("DeBeer fits fail configured numerical quality controls")
            estimate = intersection(*models)
            loo = []
            for group, (x, y) in enumerate(groups):
                for i in range(len(x)):
                    replaced = models[:]
                    replaced[group] = fit(
                        x[:i] + x[i + 1 :],
                        y[:i] + y[i + 1 :],
                        quality["minimum_x_span"],
                        quality["minimum_positive_slope"],
                    )
                    loo.append(intersection(*replaced))
            sensitivity = max(abs(v - estimate) / estimate for v in loo)
            result.update(leave_one_out_kN=loo, relative_sensitivity=sensitivity)
            if sensitivity > quality["max_loo_relative_change"]:
                raise ValueError("DeBeer window sensitivity exceeds supplied analysis control")
            result.update(
                outcome="fitted_yield",
                load_kN=estimate,
                second_window_ids=config["second_window_ids"],
                diagnostics=["Fitted yield interpretation, not an observed ultimate capacity"],
            )
        return result
    except (KeyError, ValueError, TypeError, OverflowError, ZeroDivisionError) as error:
        result.pop("load_kN", None)
        result["outcome"] = (
            "inconclusive" if name in {"chin_kondner", "de_beer"} else "insufficient_data"
        )
        result["diagnostics"].append(str(error))
        return result
