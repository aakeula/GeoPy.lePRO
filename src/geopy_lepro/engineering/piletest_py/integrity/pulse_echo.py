"""Experimental pulse-echo numerical processing. No instrument I/O or acceptance logic."""

import math
from itertools import combinations

import numpy as np
from scipy import __version__ as scipy_version
from scipy.integrate import cumulative_trapezoid
from scipy.signal import butter, sosfiltfilt

METHOD = "pit-pulse-echo/1"
TIME = {"s": 1.0, "ms": 0.001, "us": 0.000001}
SIGNAL = {"acceleration": {"m/s2": 1.0, "g": 9.80665}, "velocity": {"m/s": 1.0, "mm/s": 0.001}}


def finite(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError("Finite numeric value required")
    return float(value)


def normalize(impact, quality):
    """Return SI signals and quality findings without repairing or discarding samples."""
    t = np.array([finite(v) for v in impact["time"]]) * TIME[impact["time_unit"]]
    raw = np.array([finite(v) for v in impact["value"]])
    indices = impact["sample_index"]
    if not 16 <= len(t) <= 20000 or len(t) != len(raw) or len(t) != len(indices):
        raise ValueError("Each impact requires 16..20000 complete samples")
    if any(type(i) is not int for i in indices) or indices != list(
        range(indices[0], indices[0] + len(indices))
    ):
        raise ValueError("Duplicate, missing or disordered sample index")
    dt = finite(impact["sampling_interval_s"])
    tolerance = finite(quality["sampling_relative_tolerance"])
    if dt <= 0 or not 0 <= tolerance < 0.1 or np.any(np.diff(t) <= 0):
        raise ValueError("Positive sampling interval and ordered times required")
    if np.max(np.abs(np.diff(t) - dt)) > dt * tolerance + 1e-15:
        raise ValueError("Nonuniform sampling; resampling is unavailable")
    scale, offset = finite(impact["scale"]), finite(impact["offset"])
    low, high = finite(impact["sensor_min_raw"]), finite(impact["sensor_max_raw"])
    if scale <= 0 or low >= high:
        raise ValueError("Explicit positive calibration scale and raw sensor range required")
    for field in ("position", "sensor_id", "calibration_reference", "raw_unit"):
        if not isinstance(impact[field], str) or not impact[field].strip():
            raise ValueError("Instrument/position/calibration reference required")
    if impact["positive_direction"] not in {"up", "down"}:
        raise ValueError("Explicit sensor polarity required")
    signal = (
        (raw * scale + offset)
        * SIGNAL[impact["signal_type"]][impact["signal_unit"]]
        * (1 if impact["positive_direction"] == "down" else -1)
    )
    if not np.isfinite(signal).all():
        raise ValueError("Nonfinite scaled signal")
    flags = []
    clipped = np.flatnonzero((raw <= low) | (raw >= high)).tolist()
    if clipped:
        flags.append(dict(code="clipping_or_saturation", samples=clipped, severity="warning"))
    duration = float(t[-1] - t[0])
    minimum = finite(quality["minimum_duration_s"])
    if minimum <= 0:
        raise ValueError("Explicit positive required duration")
    if duration < minimum:
        flags.append(
            dict(
                code="record_too_short", duration_s=duration, required_s=minimum, severity="warning"
            )
        )
    return t, signal, flags


def baseline_correct(t, raw_si, base, zero):
    """Explicit-window mean/linear correction; return coefficients and findings."""
    flags = []
    if base["method"] not in {"none", "mean", "linear"}:
        raise ValueError("Unsupported baseline")
    corrected = raw_si.copy()
    coeff = []
    if base["method"] != "none":
        start, stop = base["window"]
        if (
            type(start) is not int
            or type(stop) is not int
            or not 0 <= start < stop <= len(t)
            or stop - start < 2
        ):
            raise ValueError("Explicit valid baseline window required")
        if stop > zero:
            flags.append(dict(code="baseline_includes_post_zero_samples", severity="warning"))
        if base["method"] == "mean":
            coeff = [float(np.mean(raw_si[start:stop]))]
            corrected -= coeff[0]
        else:
            coeff = np.polynomial.polynomial.polyfit(
                t[start:stop] - t[0], raw_si[start:stop], 1
            ).tolist()
            corrected -= coeff[0] + coeff[1] * (t - t[0])
    return corrected, coeff, flags


def filter_velocity(velocity, sampling_interval_s, filt):
    """Explicit zero-phase Butterworth SOS filter; preserve boundary diagnostics."""
    flags = []
    edge = 0
    sos = []
    if filt["type"] != "none":
        if filt["type"] not in {"lowpass", "highpass", "bandpass"}:
            raise ValueError("Unsupported filter")
        order = filt["order"]
        edge = filt["pad_samples"]
        if (
            type(order) is not int
            or not 1 <= order <= 8
            or type(edge) is not int
            or not 0 < edge < len(velocity) - 1
        ):
            raise ValueError("Explicit filter order 1..8 and valid positive odd padding required")
        cutoffs = [finite(v) for v in filt["cutoff_Hz"]]
        if (
            len(cutoffs) != (2 if filt["type"] == "bandpass" else 1)
            or any(not 0 < c < 0.5 / sampling_interval_s for c in cutoffs)
            or cutoffs != sorted(set(cutoffs))
        ):
            raise ValueError("Filter cutoffs must be ordered and below Nyquist")
        coefficients = butter(
            order,
            cutoffs if len(cutoffs) > 1 else cutoffs[0],
            btype=filt["type"],
            fs=1 / sampling_interval_s,
            output="sos",
        )
        velocity = sosfiltfilt(coefficients, velocity, padtype="odd", padlen=edge)
        sos = coefficients.tolist()
        flags.append(
            dict(
                code="filter_boundary_uncertainty",
                first_samples=edge,
                last_samples=edge,
                severity="warning",
            )
        )
    return velocity, sos, edge, flags


def amplification_gain(relative, amp):
    """Return reversible display gain; never mutate velocity or raw evidence."""
    if type(amp["enabled"]) is not bool:
        raise ValueError("Explicit amplification choice required")
    gain = np.ones(len(relative))
    if amp["enabled"]:
        alpha, start, cap = (finite(amp[k]) for k in ("alpha_per_s", "start_s", "max_gain"))
        if alpha < 0 or start < 0 or not 1 <= cap <= 1000000:
            raise ValueError("Invalid explicit amplification limits")
        gain = np.exp(np.minimum(alpha * np.maximum(relative - start, 0), math.log(cap)))
    return gain


def time_zero_axis(t, zero):
    if type(zero) is not int or not 0 <= zero < len(t):
        raise ValueError("Explicit time-zero array index required")
    return t - t[zero]


def integrate_acceleration(acceleration, t, initial_velocity):
    """Trapezoidal integration, explicitly referenced to record-start velocity."""
    return cumulative_trapezoid(acceleration, t, initial=0) + finite(initial_velocity)


def pipeline(impact, settings, quality):
    t, raw_si, flags = normalize(impact, quality)
    zero = settings["time_zero_sample"]
    relative = time_zero_axis(t, zero)
    corrected, coeff, baseline_flags = baseline_correct(t, raw_si, settings["baseline"], zero)
    flags.extend(baseline_flags)
    if zero < 2:
        flags.append(dict(code="insufficient_pretrigger", severity="warning"))
    noise_count = max(zero, 1)
    noise = float(np.sqrt(np.mean(corrected[:noise_count] ** 2)))
    peak = float(np.max(np.abs(corrected)))
    ratio = noise / peak if peak else None
    threshold = finite(quality["noise_ratio_warning"])
    if not 0 <= threshold <= 1:
        raise ValueError("Noise warning ratio must be 0..1")
    if ratio is None or ratio > threshold:
        flags.append(dict(code="noise_proxy_or_zero_signal", ratio=ratio, severity="warning"))
    if impact["signal_type"] == "acceleration":
        if settings["integration"]["method"] != "trapezoid":
            raise ValueError("Only explicit trapezoidal integration supported")
        v0 = finite(settings["integration"]["initial_velocity_m_s"])
        velocity = integrate_acceleration(corrected, t, v0)
    else:
        if settings["integration"]["method"] != "not_applicable":
            raise ValueError("Velocity input must not be integrated")
        velocity = corrected.copy()
    velocity, sos, edge, filter_flags = filter_velocity(
        velocity, impact["sampling_interval_s"], settings["filter"]
    )
    flags.extend(filter_flags)
    gain = amplification_gain(relative, settings["amplification"])
    if not np.isfinite(velocity * gain).all():
        raise ValueError("Nonfinite processed velocity")
    return dict(
        id=impact["id"],
        position=impact["position"],
        signal_type=impact["signal_type"],
        time_s=t.tolist(),
        relative_time_s=relative.tolist(),
        raw_si=raw_si.tolist(),
        raw_si_unit="m/s2" if impact["signal_type"] == "acceleration" else "m/s",
        baseline_corrected_si=corrected.tolist(),
        baseline_coefficients=coeff,
        unamplified_velocity_m_s=velocity.tolist(),
        gain=gain.tolist(),
        displayed_velocity_m_s=(velocity * gain).tolist(),
        time_zero_s=float(t[zero]),
        edge_samples=edge,
        sos=sos,
        findings=flags,
        noise_proxy_ratio=ratio,
    )


def reflectors(processed, interpretation):
    wave = interpretation["wave_speed"]
    if wave is None:
        if interpretation["reflections"]:
            raise ValueError("Wave speed required for candidate depth")
        return []
    c, lo, hi = (finite(wave[k]) for k in ("nominal_m_s", "lower_m_s", "upper_m_s"))
    if (
        not 0 < lo <= c <= hi
        or not wave["source"]
        or wave["category"] not in {"assumed", "independently_supported"}
    ):
        raise ValueError("Explicit supported wave-speed bounds and provenance required")
    uncertainty = finite(interpretation["timing_uncertainty_s"])
    if uncertainty < 0:
        raise ValueError("Timing uncertainty must be nonnegative")
    output = []
    lookup = {p["id"]: p for p in processed}
    for marker in interpretation["reflections"]:
        p = lookup[marker["impact_id"]]
        i = marker["sample"]
        if type(i) is not int or not 0 <= i < len(p["relative_time_s"]):
            raise ValueError("Invalid reflection sample")
        delay = p["relative_time_s"][i]
        if delay <= 0 or not marker["note"]:
            raise ValueError("Causal user candidate and note required")
        hidden = any(
            v["impact_id"] == p["id"] and v["start_s"] <= delay <= v["end_s"]
            for v in interpretation["unobservable_intervals"]
        )
        output.append(
            dict(
                impact_id=p["id"],
                sample=i,
                delay_s=delay,
                candidate_depth_m=c * delay / 2,
                lower_m=lo * max(delay - uncertainty, 0) / 2,
                upper_m=hi * (delay + uncertainty) / 2,
                low_speed_depth_m=lo * delay / 2,
                high_speed_depth_m=hi * delay / 2,
                note=marker["note"],
                classification="unidentified candidate; not toe or defect diagnosis",
                warning="Unobservable interval"
                if hidden
                else "Filter boundary"
                if i < p["edge_samples"] or i >= len(p["time_s"]) - p["edge_samples"]
                else "Specialist interpretation required",
            )
        )
    return output


def compare_impacts(impacts, threshold):
    """Compare user-zero-aligned original grids; never average or infer a shift."""
    if not -1 <= finite(threshold) <= 1:
        raise ValueError("Explicit correlation threshold -1..1")
    comparisons = []
    for a, b in combinations(impacts, 2):
        ta = np.array(a["relative_time_s"])
        tb = np.array(b["relative_time_s"])
        value = None
        diagnostic = "Different sample grids; no resampling/alignment inferred"
        if len(ta) == len(tb) and np.max(np.abs(ta - tb)) <= 1e-12:
            x = np.array(a["unamplified_velocity_m_s"])
            y = np.array(b["unamplified_velocity_m_s"])
            if np.std(x) > 0 and np.std(y) > 0:
                value = float(np.corrcoef(x, y)[0, 1])
                diagnostic = "User-zero aligned; unamplified signals"
        comparisons.append(
            dict(
                first=a["id"],
                second=b["id"],
                correlation=value,
                diagnostic=diagnostic,
                warning=value is None or value < finite(threshold),
            )
        )
    return comparisons


def run(request, cancelled=lambda: False):
    result = dict(
        method=METHOD,
        method_version="1",
        scipy_version=scipy_version,
        numpy_version=np.__version__,
        sequence=[
            "Units, explicit calibration and polarity",
            "User time-zero coordinate",
            "Explicit baseline",
            "Trapezoid for acceleration only",
            "Explicit SOS velocity filter",
            "Optional displayed amplification",
            "User candidate estimates",
        ],
        status="failed",
        impacts=[],
        findings=[],
        reflections=[],
        repeatability=[],
        length_assessment="inconclusive; no toe identification or acceptance decision",
        engineering_validation="PENDING specialist and field evidence",
    )
    try:
        impacts = request["impacts"]
        selected = request["profile"]["selected_impacts"]
        exclusions = request["profile"]["exclusions"]
        if not isinstance(exclusions, dict):
            raise ValueError("Exclusions must map impact IDs to explicit text reasons")
        ids = [i["id"] for i in impacts]
        if (
            len(set(ids)) != len(ids)
            or not 1 <= len(ids) <= 20
            or sum(len(i["time"]) for i in impacts) > 20000
        ):
            raise ValueError("Unique impacts; 20 impacts / 20000 total samples maximum")
        if (
            not selected
            or len(set(selected)) != len(selected)
            or set(selected) | set(exclusions) != set(ids)
            or set(selected) & set(exclusions)
            or any(not isinstance(v, str) or not v.strip() for v in exclusions.values())
        ):
            raise ValueError("Every impact must be selected or visibly excluded with a reason")
        for impact in impacts:
            if cancelled():
                result["status"] = "cancelled"
                return result
            if impact["id"] in selected:
                result["impacts"].append(
                    pipeline(
                        impact, request["profile"]["per_impact"][impact["id"]], request["quality"]
                    )
                )
        interpretation = request["interpretation"]
        for interval in interpretation["unobservable_intervals"]:
            if (
                interval["impact_id"] not in selected
                or finite(interval["start_s"]) > finite(interval["end_s"])
                or not interval["reason"]
            ):
                raise ValueError("Unobservable intervals require valid impact, bounds and reason")
        result["reflections"] = reflectors(result["impacts"], interpretation)
        if interpretation["wave_speed"] is not None:
            speed = finite(interpretation["wave_speed"]["nominal_m_s"])
            for impact in result["impacts"]:
                if request.get("geometry_length_m") is not None:
                    required = (
                        2
                        * finite(request["geometry_length_m"])
                        / finite(interpretation["wave_speed"]["lower_m_s"])
                    )
                    impact["record_geometry_check"] = dict(
                        required_roundtrip_s=required,
                        post_zero_duration_s=impact["relative_time_s"][-1],
                        qualification="Time coverage only; no toe or observability guarantee",
                    )
                    if impact["relative_time_s"][-1] < required:
                        impact["findings"].append(
                            dict(code="known_geometry_return_outside_record", severity="warning")
                        )
                impact["estimated_depth_m"] = [
                    speed * t / 2 if t >= 0 else None for t in impact["relative_time_s"]
                ]
        result["interpretation_basis"] = interpretation
        result["repeatability"] = compare_impacts(
            result["impacts"], request["quality"]["repeat_correlation_warning"]
        )
        result["status"] = "processed"
    except (ValueError, KeyError, TypeError, IndexError, ArithmeticError) as error:
        result["findings"].append(str(error))
        result["impacts"] = []
        result["reflections"] = []
    return result
