"""Geometry/reference compatibility only; no invented settlement prediction."""

from geopy_lepro.domain.static_tests import LENGTH_UNITS, converted


def compare_prediction(setup, prediction):
    result = dict(
        status="unavailable",
        settlement_prediction="Settlement prediction not implemented",
        warning="Observed test loads and empirical resistance "
        "estimates are different quantities; no automatic "
        "capacity or acceptance ratio",
    )
    if not prediction:
        return dict(result, reason="No selected stored design prediction")
    payload = prediction["payload"]
    request = payload.get("input", {})
    design = request.get("design", {})
    pile = design.get("pile", {})
    result.update(
        design_uuid=prediction["uuid"],
        design_record_revision=prediction["revision"],
        design_freshness=prediction["freshness"],
        design_review=prediction["review"],
        ground_scenario=payload.get("scenario"),
        design_geometry=pile,
        test_geometry={
            k: setup.get(k)
            for k in (
                "diameter",
                "length",
                "geometry_unit",
                "pile_head_level",
                "pile_toe_level",
                "datum",
            )
        },
    )
    differences = []
    if payload.get("source_input_id") != setup.get("design_uuid"):
        differences.append("Different pile-design UUID")
    if payload.get("dependencies", {}).get(setup.get("design_key")) != setup.get("design_revision"):
        differences.append("Different selected design input revision")
    if pile.get("datum") != setup.get("datum"):
        differences.append("Different/unresolved vertical datum")
    cases = []
    for case in payload.get("result", {}).get("cases", []):
        value = case.get("result", {})
        geometry = value.get("geometry", {})
        case_differences = differences[:]
        try:
            expected = {
                key: converted(setup[field], setup["geometry_unit"], LENGTH_UNITS)
                for key, field in [
                    ("diameter_m", "diameter"),
                    ("length_m", "length"),
                    ("head_level_m", "pile_head_level"),
                    ("toe_level_m", "pile_toe_level"),
                ]
            }
            for key, number in expected.items():
                if key not in geometry or abs(number - geometry[key]) > 1e-8:
                    case_differences.append("Incompatible " + key)
        except (ValueError, KeyError, TypeError) as error:
            case_differences.append("Unresolved geometry reference: " + str(error))
        cases.append(
            dict(
                candidate=case.get("candidate"),
                compatible=not case_differences,
                differences=case_differences,
                stored_unfactored_resistance=value.get("resistance"),
                method_versions=value.get("methods"),
            )
        )
    result.update(cases=cases, differences=differences)
    result["status"] = (
        "compatible_reference_only"
        if any(c["compatible"] for c in cases)
        else "incompatible_or_missing_results"
    )
    if prediction["freshness"] != "current":
        result["status"] = "stale_historical_reference_only"
    return result
