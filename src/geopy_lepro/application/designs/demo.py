"""Explicit synthetic configuration; never live-project engineering defaults."""

import copy
from uuid import uuid4

from geopy_lepro.application.investigation.demo import synthetic_model


def synthetic_pile_model(evidence):
    model = synthetic_model(evidence["model_evidence"])
    model["name"] = "SYNTHETIC pile investigation scenario"
    for layer, kind, value, unit in zip(
        model["layers"], ("su", "N60"), (50, 20), ("kPa", "blows/0.30m"), strict=True
    ):
        layer["parameters"].append(
            {
                "id": str(uuid4()),
                "name": kind,
                "category": "representative",
                "value": value,
                "unit": unit,
                "stress_role": "",
                "source": (
                    "SYNTHETIC independent arithmetic fixture; not a site measurement/correlation"
                ),
                "uncertainty": "Synthetic verification only; not quantified for design",
                "notes": (
                    "Explicit illustrative parameter; not automatically inferred from "
                    "imported descriptions"
                ),
                "links": ["entity:boreholes:syn-bh01"],
                "estimate": False,
            }
        )
    return model


def coefficient(value, cap, **changes):
    config = {
        "coefficient": value,
        "coefficient_min": 0.01,
        "coefficient_max": 10,
        "source": "SYNTHETIC explicit coefficient; not a standard default",
        "assumptions": "Conventional uncased shaft; preliminary synthetic configuration only",
        "limit": cap,
        "limit_unit": "kPa",
        "limit_source": "SYNTHETIC cap, not an adopted engineering limit",
        "diameter_min": 0.1,
        "diameter_max": 2,
        "depth_min": 0,
        "depth_max": 5,
        "parameter_min": 0,
        "parameter_max": 1000,
    }
    config.update(changes)
    return config


def synthetic_design(model_record, water_record):
    layers = []
    for index, layer in enumerate(model_record.payload["layers"]):
        soil = "clay" if index == 0 else "sand"
        parameter_name = "su" if soil == "clay" else "N60"
        identifier = next(p["id"] for p in layer["parameters"] if p["name"] == parameter_name)
        layers.append(
            dict(
                coefficient(0.5 if soil == "clay" else 0.25, 100),
                layer_id=layer["id"],
                soil_type=soil,
                method="alpha-explicit-v1" if soil == "clay" else "beta-explicit-v1",
                parameter_id=identifier,
            )
        )
    return {
        "name": "SYNTHETIC pile P-001",
        "model_key": model_record.key,
        "water_key": water_record.key,
        "scope_confirmed": True,
        "unsupported_conditions": [],
        "length_unit": "m",
        "pile": {
            "id": "SYN-P-001",
            "type": "circular_bored",
            "diameter": 0.5,
            "length": 4,
            "head_level": 10,
            "toe_level": 6,
            "vertical_datum": "Synthetic datum",
        },
        "material": {
            "name": "SYNTHETIC concrete; structural calculation unavailable",
            "source": "Synthetic material descriptor, not a design strength",
        },
        "construction": {
            "condition": "conventional_uncased_clean_base",
            "source": "SYNTHETIC construction assumption, not a site certificate",
            "assumptions": (
                "Clean base and uncased permanent shaft explicitly assumed; no "
                "slurry/grouting/scour effects"
            ),
            "top_exclusion": 0,
            "toe_exclusion": 0,
            "exclusion_source": (
                "SYNTHETIC B3 zero-exclusion arithmetic fixture, not a recommendation"
            ),
        },
        "actions": [
            {
                "id": "SYN-A",
                "permanent": 100,
                "variable": 50,
                "other": 20,
                "unit": "kN",
                "source": (
                    "SYNTHETIC load; permanent includes assumed effective pile weight;"
                    " not site design actions"
                ),
                "convention": "compression_positive_including_effective_pile_weight",
            },
            {
                "id": "SYN-B",
                "permanent": 200,
                "variable": 50,
                "other": 0,
                "unit": "kN",
                "source": (
                    "SYNTHETIC alternative action including weight; no favourable-"
                    "action classification"
                ),
                "convention": "compression_positive_including_effective_pile_weight",
            },
        ],
        "layer_methods": layers,
        "base": dict(
            coefficient(
                0.60,
                30,
                limit_unit="tsf",
                coefficient_max=0.60,
                parameter_max=50,
                source="FHWA-NHI-18-024 (2018),eq10-14:0.60 tsf/blow; synthetic verification only",
                limit_source="FHWA2018 eq10-14 upper cap30tsf; not an adopted code factor",
            ),
            method="base-sand-n60-fhwa2018-v1",
            uniform_bearing_zone_confirmed=True,
            zone_assumptions="SYNTHETIC uniform N60=20 in sand2-5m; toe4m plus2D ends5m",
        ),
        "basis": {
            "adoption": "Unadopted SYNTHETIC preliminary arithmetic only",
            "profile_version": "SYNTHETIC-factor-arithmetic-v1; formal code profile unavailable",
            "standard_edition": "Not adopted",
            "annex": "Not adopted",
            "clauses": "Not supplied",
            "reviewer": "PENDING",
            "review_evidence": "PENDING",
        },
        "factor_profile": {
            "geometry_basis": {
                "diameter": 0.5,
                "length": 4,
                "head_level": 10,
                "toe_level": 6,
                "length_unit": "m",
                "vertical_datum": "Synthetic datum",
            },
            "id": "SYN-ARITHMETIC",
            "version": "1",
            "framework": "synthetic_partial_factor_arithmetic",
            "source": "SYNTHETIC B5 arithmetic factors; not Eurocode/AASHTO factors",
            "characteristic_shaft": 300,
            "characteristic_base": 200,
            "force_unit": "kN",
            "characteristic_source": (
                "INDEPENDENT SYNTHETIC supplied values; NOT derived from unfactored resistance"
            ),
            "assumptions": (
                "Demonstrates factor location only; characteristic selection and "
                "code acceptance not verified"
            ),
            "gamma_shaft": 1.5,
            "gamma_base": 2,
            "combinations": [
                {
                    "id": "SYN-C1",
                    "permanent": 1.2,
                    "variable": 1.5,
                    "other": 1,
                    "source": "SYNTHETIC independent arithmetic B5; no adopted standard",
                }
            ],
        },
        "notes": (
            "SYNTHETIC calculation demonstration; settlement and structural "
            "assessment unavailable; no foundation acceptance"
        ),
    }


def copy_design(value):
    return copy.deepcopy(value)
