"""Explicit synthetic workflow descriptors. Never defaults for actual project records."""

from uuid import uuid4


def synthetic_model(link):
    layers = []
    for identifier, top, bottom, moist, saturated, boundary in (
        ("SYN-L1", 0, 2, 18, 20, "observed"),
        ("SYN-L2", 2, 5, 19, 21, "interpreted"),
    ):
        parameters = []
        for role, value in (("gamma_moist", moist), ("gamma_sat", saturated)):
            parameters.append(
                {
                    "id": str(uuid4()),
                    "name": role,
                    "category": "representative",
                    "value": value,
                    "unit": "kN/m3",
                    "stress_role": role,
                    "source": "SYNTHETIC independent hand-balance benchmark B5",
                    "uncertainty": "Synthetic fixture; not site-measured uncertainty",
                    "notes": "Example only; not inferred from soil description or region",
                    "links": ["entity:laboratory:syn-l01", "entity:samples:syn-s01"],
                    "estimate": False,
                }
            )
        # An observation is a separate parameter record, not silently promoted to a design value.
        parameters.append(
            {
                "id": str(uuid4()),
                "name": "Synthetic observation",
                "category": "measured",
                "value": 12,
                "unit": "%",
                "stress_role": "",
                "source": "SYNTHETIC imported laboratory SYN-L01 (not a real measurement)",
                "uncertainty": "Not quantified; synthetic example",
                "notes": "Separate measured-category fixture, not an approved design parameter",
                "links": ["entity:laboratory:syn-l01", "entity:samples:syn-s01"],
                "estimate": False,
            }
        )
        layers.append(
            {
                "id": identifier,
                "top": top,
                "bottom": bottom,
                "boundary_kind": boundary,
                "boundary_notes": "SYNTHETIC boundary; interpretation not a measured cross-section",
                "links": [
                    link,
                    "entity:boreholes:syn-bh01",
                    "entity:samples:syn-s01",
                    "entity:laboratory:syn-l01",
                ],
                "parameters": parameters,
            }
        )
    return {
        "name": "SYNTHETIC ground scenario A",
        "ground_elevation": 10,
        "length_unit": "m",
        "vertical_datum": "Synthetic datum",
        "notes": "SYNTHETIC layered hand-balance verification B5",
        "layers": layers,
    }


def synthetic_water(model_key, observation_links=()):
    return {
        "name": "SYNTHETIC design water A",
        "model_key": model_key,
        "model": "hydrostatic",
        "depth": 1,
        "length_unit": "m",
        "unit_weight": 10,
        "unit_weight_unit": "kN/m3",
        "reference_ground_elevation": 10,
        "vertical_datum": "Synthetic datum",
        "source": "SYNTHETIC hand-balance B5; explicit 10 kN/m3, not a standard default",
        "assumption": (
            "Single horizontal no-flow water table; no perched/artesian/suction conditions"
        ),
        "design_basis": (
            "SYNTHETIC alternative design scenario; intentionally differs from observed water depth"
        ),
        "observation_links": list(observation_links),
    }


def synthetic_spt_configuration():
    return {
        "drive_convention": "3x150mm",
        "energy_value": 80,
        "energy_unit": "percent",
        "energy_source": "SYNTHETIC decomposition of FHWA GEC6 p.33 example",
        "energy_override_reason": "No override; synthetic raw records specify 80 percent",
        "factors": {
            key: {
                "value": 1,
                "source": "Explicit unity in SYNTHETIC published-example decomposition",
                "assumption": "SYNTHETIC configuration only; no automatic equipment factor",
            }
            for key in ("CB", "CR", "CS")
        },
    }
