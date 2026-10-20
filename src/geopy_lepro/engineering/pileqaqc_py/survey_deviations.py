"""Cartesian point differences only; no transformations or structural acceptance."""

import math

from geopy_lepro.domain.quality import survey_findings
from geopy_lepro.domain.static_tests import finite

FACTORS = {"m": 1.0, "mm": 0.001, "ft": 0.3048}
REFERENCES = ("crs", "horizontal_datum", "vertical_datum", "reference_level")


def normalized(point):
    errors = survey_findings(point)
    if errors:
        raise ValueError("; ".join(errors))
    return {
        k: finite(finite(point[k]) * FACTORS[point["unit"]])
        for k in ("easting", "northing", "level", "uncertainty")
    }


def compatible(a, b):
    if a.get("pile_uuid") != b.get("pile_uuid") or not a.get("pile_uuid"):
        raise ValueError("Explicit matching pile UUID required")
    for field in REFERENCES:
        if a.get(field) != b.get(field):
            raise ValueError("Incompatible " + field + "; no coordinate transformation")
    if (
        a.get("coordinate_type") != "projected_cartesian"
        or b.get("coordinate_type") != "projected_cartesian"
    ):
        raise ValueError(
            "Explicit projected Cartesian coordinates required; geographic unavailable"
        )


def inclination(top, bottom, source, confirmed):
    if not source or confirmed is not True:
        raise ValueError("Explicit shaft measurement method/source and suitability required")
    compatible(top, bottom)
    if any(p.get("point_kind") != "shaft" or p.get("role") != "surveyed" for p in (top, bottom)):
        raise ValueError("Two measured shaft centres required; head survey proves no inclination")
    a, b = normalized(top), normalized(bottom)
    dz = abs(a["level"] - b["level"])
    if dz <= 0:
        raise ValueError("Distinct shaft-centre elevations required")
    horizontal = math.hypot(b["easting"] - a["easting"], b["northing"] - a["northing"])
    ratio = finite(horizontal / dz)
    return dict(
        ratio=ratio,
        angle_degrees=math.degrees(math.atan(ratio)),
        vertical_separation_m=dz,
        horizontal_separation_m=horizontal,
        source=source,
        limitation="Two-point shaft chord only; not proof of full shaft axis",
        inputs=[top, bottom],
    )


def reconcile(request):
    result = dict(
        method="cartesian-as-built-v1",
        method_version="1",
        status="incomplete",
        measurements={},
        checks=[],
        findings=[],
        warnings=[
            "No automatic foundation acceptance",
            "Structural/group/cap/Pe checks unavailable; external structural review required",
            "EXPERIMENTAL PRELIMINARY; named independent engineering acceptance pending",
        ],
        engineering_disposition="pending_accountable_review",
        inclination=dict(
            status="unavailable", reason="Head-only survey cannot establish inclination"
        ),
        equations=[
            "dE=measured E-design E; dN=measured N-design N; dZ=measured "
            "elevation-design elevation",
            "radial=hypot(dE,dN); elevations positive upward; metres internally",
            "uncertainty band = sum of stated absolute coordinate "
            "uncertainties; bounded screening only",
        ],
        method_reference="docs/engineering/methods/As_Built_v1.md",
    )
    try:
        if (
            request.get("synthetic") is not True
            and request.get("experimental_preliminary") is not True
        ):
            raise ValueError(
                "Live numerical reconciliation unavailable pending independent validation"
            )
        design, measured = request["design"], request["measured"]
        compatible(design, measured)
        if (
            design.get("role") not in {"design", "revised_design"}
            or measured.get("role") != "surveyed"
        ):
            raise ValueError("Select distinct design and surveyed roles")
        if design.get("point_kind") != measured.get("point_kind"):
            raise ValueError("Head/shaft point comparison is incompatible")
        if design.get("role") == "revised_design" and request.get("design_review") != "approved":
            raise ValueError("Revised position needs explicit local approval")
        a, b = normalized(design), normalized(measured)
        de, dn, dz = (b[k] - a[k] for k in ("easting", "northing", "level"))
        if not all(math.isfinite(v) for v in (de, dn, dz, math.hypot(de, dn))):
            raise ValueError("Nonfinite coordinate difference")
        result["measurements"] = dict(
            dE_m=de,
            dN_m=dn,
            radial_m=math.hypot(de, dn),
            dZ_m=dz,
            uncertainty_bound_m=finite(a["uncertainty"] + b["uncertainty"]),
        )
        result["plan"] = dict(
            design=[a["easting"], a["northing"]],
            measured=[b["easting"], b["northing"]],
            pile_uuid=design["pile_uuid"],
            references={k: design[k] for k in REFERENCES},
            unit="m",
        )
        result["status"] = "measured"
        if request.get("shaft_pair"):
            try:
                pair = request["shaft_pair"]
                if len(pair) != 2 or pair[0].get("pile_uuid") != design["pile_uuid"]:
                    raise ValueError("Two shaft measurements on the compared pile required")
                result["inclination"] = dict(
                    status="measured",
                    **inclination(
                        pair[0],
                        pair[1],
                        request.get("inclination_source"),
                        request.get("inclination_confirmed"),
                    ),
                )
            except (ValueError, KeyError, TypeError) as error:
                result["inclination"] = dict(status="unavailable", reason=str(error))
        profile = request.get("profile")
        if (
            not profile
            or request.get("profile_review") != "approved"
            or not profile.get("source")
            or not profile.get("applicability")
        ):
            result["findings"].append("Missing current locally approved sourced tolerance profile")
            return result
        for kind in ("radial_m", "absolute_level_m", "inclination_ratio"):
            if kind not in profile.get("limits", {}):
                continue
            limit = finite(profile["limits"][kind])
            if limit < 0:
                raise ValueError("Nonnegative explicit tolerance required")
            value = (
                result["measurements"]["radial_m"]
                if kind == "radial_m"
                else abs(dz)
                if kind == "absolute_level_m"
                else result["inclination"].get("ratio")
            )
            state = (
                "incomplete"
                if value is None
                else "exceeds_review_required"
                if value > limit
                else "within_configured_tolerance"
            )
            bound = (
                result["measurements"]["uncertainty_bound_m"]
                if kind != "inclination_ratio"
                else None
            )
            if value is not None and kind == "inclination_ratio":
                state = "inconclusive"  # no invented angular uncertainty propagation
            elif value is not None and bound and max(0, value - bound) <= limit <= value + bound:
                state = "inconclusive"
            result["checks"].append(
                dict(
                    kind=kind,
                    value=value,
                    limit=limit,
                    outcome=state,
                    source=profile["source"],
                    uncertainty_bound=bound,
                    limitation="Angular uncertainty unavailable; inconclusive comparison"
                    if kind == "inclination_ratio"
                    else "Conservative stated-uncertainty bound; not statistical confidence",
                )
            )
        result["tolerance_outcome"] = (
            "not_configured"
            if not result["checks"]
            else "review_required"
            if any(c["outcome"] != "within_configured_tolerance" for c in result["checks"])
            else "within_configured_tolerances_pending_other_evidence"
        )
    except (ValueError, KeyError, TypeError, OverflowError) as error:
        result["findings"].append(str(error))
        result["status"] = "incomplete"
    return result
