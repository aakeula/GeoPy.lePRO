"""One-dimensional piecewise self-weight stresses for a single hydrostatic water table."""

import copy
import math

from .units import convert

METHOD = "stress-hydrostatic-1d-v1"
REFERENCES = [
    "FHWA NHI-06-088 (2006), sections 2.2-2.3, Example 2-1/Figure 2-7",
    "FHWA NHI-16-072, equation 11.28: hydrostatic assumption only",
]


def stress_profile(request):
    result = {
        "method": METHOD,
        "method_version": "1",
        "status": "incomplete",
        "rows": [],
        "segments": [],
        "raw": copy.deepcopy(request),
        "diagnostics": [],
        "equations": [
            "sigma_v = sum(gamma_moist*h_above + gamma_sat*h_below)",
            "u = gamma_water * max(0,z-water_depth)",
            "sigma_effective = sigma_v - u",
        ],
        "references": REFERENCES[:],
        "warnings": [
            "PRELIMINARY: independent engineering acceptance pending.",
            "Depth positive down; elevation = ground elevation - depth. No loads/suction/seepage.",
        ],
    }
    try:
        if request.get("review_state") != "approved" or request.get("freshness") != "current":
            raise ValueError("Current locally approved model and groundwater scenario are required")
        datum = request.get("vertical_datum", "").strip()
        water = request.get("water", {})
        if (
            not datum
            or datum.casefold() in {"unresolved", "unknown"}
            or water.get("vertical_datum") != datum
        ):
            raise ValueError("Explicit compatible vertical datum is required")
        if water.get("model") != "hydrostatic" or not water.get("assumption", "").strip():
            raise ValueError(
                "Perched/artesian/nonhydrostatic conditions are unsupported; "
                "confirm hydrostatic model"
            )
        length_unit = request.get("length_unit")
        ground = convert(request.get("ground_elevation"), length_unit, "length", "ground elevation")
        water_ground = convert(
            water.get("reference_ground_elevation"),
            water.get("length_unit"),
            "length",
            "water reference ground",
        )
        if not math.isclose(ground, water_ground, abs_tol=1e-10, rel_tol=0):
            raise ValueError("Water depth reference ground elevation differs from model")
        zw = convert(water.get("depth"), water.get("length_unit"), "length", "water depth")
        if zw < 0:
            raise ValueError("Above-ground/artesian head is unsupported by this simple model")
        gamma_w = convert(
            water.get("unit_weight"),
            water.get("unit_weight_unit"),
            "unit_weight",
            "water unit weight",
        )
        if gamma_w <= 0 or not water.get("source", "").strip():
            raise ValueError("Positive explicit water unit weight and source required")
        layers = request.get("layers", [])
        if not layers or len(layers) > 200:
            raise ValueError("Supply 1-200 ordered layers")
        normalized = []
        previous = 0.0
        for layer in layers:
            top = convert(layer.get("top"), length_unit, "length", "layer top")
            bottom = convert(layer.get("bottom"), length_unit, "length", "layer bottom")
            if not math.isclose(top, previous, abs_tol=1e-10, rel_tol=0) or bottom <= top:
                raise ValueError(
                    "Layers must start at zero, be ordered/contiguous, and not overlap"
                )
            gamma = convert(
                layer.get("gamma_moist"),
                layer.get("unit_weight_unit"),
                "unit_weight",
                "moist total unit weight",
            )
            saturated = convert(
                layer.get("gamma_sat"),
                layer.get("unit_weight_unit"),
                "unit_weight",
                "saturated total unit weight",
            )
            if gamma <= 0 or saturated <= 0 or not layer.get("source", "").strip():
                raise ValueError(
                    "Each layer needs positive sourced total moist/saturated unit weights"
                )
            normalized.append((layer.get("id", ""), top, bottom, gamma, saturated))
            previous = bottom
        depths = {0.0, previous}
        depths.update(point for _, top, bottom, _, _ in normalized for point in (top, bottom))
        if zw <= previous:
            depths.add(zw)
        for value in request.get("depths", []):
            depth = convert(value, length_unit, "length", "requested depth")
            if depth < 0 or depth > previous:
                raise ValueError("Requested depth is outside the model; no extrapolation")
            depths.add(depth)
        if len(depths) > 2000:
            raise ValueError("At most 2,000 profile depths are supported")
        for depth in sorted(depths):
            total = 0.0
            segments = []
            for identifier, top, bottom, gamma, saturated in normalized:
                end = min(depth, bottom)
                if end <= top:
                    continue
                above = max(0.0, min(end, zw) - top)
                below = end - top - above
                contribution = gamma * above + saturated * below
                total += contribution
                segments.append(
                    {
                        "layer": identifier,
                        "top_m": top,
                        "bottom_m": end,
                        "above_water_m": above,
                        "below_water_m": below,
                        "gamma_moist_kN_m3": gamma,
                        "gamma_sat_kN_m3": saturated,
                        "contribution_kPa": contribution,
                    }
                )
            pore = gamma_w * max(0, depth - zw)
            effective = total - pore
            if effective < -1e-9:
                raise ValueError(
                    "Negative effective stress: simple model is inapplicable; no clipped result"
                )
            result["rows"].append(
                {
                    "depth_m": depth,
                    "elevation_m": ground - depth,
                    "total_kPa": total,
                    "pore_kPa": pore,
                    "effective_kPa": effective,
                }
            )
            result["segments"].append({"depth_m": depth, "contributions": segments})
        result["status"] = "succeeded"
    except (ValueError, TypeError) as exc:
        result.update(rows=[], segments=[], diagnostics=[str(exc)])
    return result
