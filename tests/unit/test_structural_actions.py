"""Independent mechanical expectations declared in Structural_Sections_v1 before coding."""

import copy

import pytest

from geopy_lepro.engineering.foundationdesign_py.structural.actions import (
    convert,
    prepare_action,
)


def fixture():
    return dict(
        id="SYNTHETIC mechanical action",
        axes="right_handed_z_down_bending_x",
        factoring_state="characteristic",
        source_eccentricities_complete=True,
        included_eccentricity_ids=[],
        components=[
            dict(
                id="SYN1",
                N=10,
                M=1,
                force_unit="kN",
                moment_unit="kN m",
                factor=2,
                factor_source="SYNTHETIC arithmetic; not code factor",
                source="Artificial component",
                bending_source="Explicit artificial moment",
            ),
            dict(
                id="SYN2",
                N=6,
                M=2,
                force_unit="kN",
                moment_unit="kN m",
                factor=3,
                factor_source="SYNTHETIC arithmetic; not code factor",
                source="Artificial component",
                bending_source="Explicit artificial moment",
            ),
        ],
        source_reference=dict(id="Old", system="SYN local system", x=0, y=0.5, unit="m"),
        target_reference=dict(id="New", system="SYN local system", x=0, y=0, unit="m"),
        eccentricity_additions=[],
    )


def test_independent_balance_and_explicit_eccentricity():
    value = fixture()
    original = copy.deepcopy(value)
    result = prepare_action(value)
    assert result["N_kN"] == pytest.approx(38, abs=1e-10)
    assert result["Mx_kNm"] == pytest.approx(27, abs=1e-10)
    assert value == original
    value["eccentricity_additions"] = [
        dict(
            id="SYN-e",
            source="Artificial0.1m offset",
            x=0,
            y=0.1,
            unit="m",
            already_in_source=False,
        )
    ]
    assert prepare_action(value)["Mx_kNm"] == pytest.approx(30.8, abs=1e-10)
    value["included_eccentricity_ids"] = ["SYN-e"]
    with pytest.raises(ValueError, match="already included"):
        prepare_action(value)


def test_already_factored_units_and_no_double_factoring():
    value = fixture()
    value["factoring_state"] = "already_factored"
    value["components"] = [
        dict(
            id="Design action",
            N=38000,
            M=8000000,
            force_unit="N",
            moment_unit="N mm",
            source="SYN design action already factored",
            bending_source="Artificial moment",
        )
    ]
    result = prepare_action(value)
    assert result["N_kN"] == pytest.approx(38, abs=1e-10)
    assert result["Mx_kNm"] == pytest.approx(27, abs=1e-10)
    assert result["steps"][0]["factor_applied"] is None
    value["components"][0]["factor"] = 1
    with pytest.raises(ValueError, match="Already factored"):
        prepare_action(value)
    assert convert(1, "kip", "force") == pytest.approx(4.4482216152605, rel=1e-12)
    assert convert(1, "in", "length") == pytest.approx(0.0254, rel=1e-12)
    assert convert(1, "MPa", "stress") == 1000


@pytest.mark.parametrize(
    "error",
    [
        "moment",
        "classification",
        "basis",
        "biaxial",
        "factor",
        "nan",
        "boolean",
        "ambiguous",
        "undeclared_e",
        "duplicate",
    ],
)
def test_missing_or_unsupported_actions(error):
    value = fixture()
    if error == "moment":
        value["components"][0]["M"] = None
    if error == "classification":
        value["factoring_state"] = "unknown"
    if error == "basis":
        value["target_reference"]["system"] = "Different system"
    if error == "biaxial":
        value["target_reference"]["x"] = 0.1
    if error == "factor":
        value["components"][0]["factor"] = 0
    if error == "nan":
        value["components"][0]["N"] = float("nan")
    if error == "boolean":
        value["components"][0]["N"] = True
    if error == "ambiguous":
        value["components"][0]["N"] = "1,234"
    if error == "undeclared_e":
        value["source_eccentricities_complete"] = False
    if error == "duplicate":
        value["components"][1]["id"] = value["components"][0]["id"]
    with pytest.raises((ValueError, KeyError)):
        prepare_action(value)
