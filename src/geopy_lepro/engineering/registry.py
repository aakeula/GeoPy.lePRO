"""Explicit engineering method allowlist.

No production geotechnical methods have passed an independent validation gate.
The dependency diagnostic is intentionally excluded from this registry.
"""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class MethodCapability:
    """An eventual supported method must identify its version and evidence."""

    method_id: str
    version: str
    supported_scope: str
    validation_evidence: tuple[str, ...]


_SUPPORTED_CAPABILITIES: tuple[MethodCapability, ...] = ()


def supported_capabilities() -> tuple[MethodCapability, ...]:
    """Return the immutable allowlist; bootstrap supports no engineering methods."""
    return _SUPPORTED_CAPABILITIES


def unsupported_capabilities() -> tuple[str, ...]:
    """Keep unimplemented design, interpretation and review scope explicit."""
    return (
        "Formal reviewed engineering use: genuine independent evidence/acceptance not supplied",
        "Authenticated digital signatures and organizational identity enforcement",
        "Standards compliance and independently authorized code-factor profiles",
        "Unsupported soil correlations, perched/artesian groundwater and cross-sections",
        "Group resistance/long-term settlement, lateral/structural solvers, "
        "high-strain testing and CSL",
        "Automatic foundation acceptance or serviceability approval",
    )


def investigation_methods() -> tuple[dict, ...]:
    return (
        {
            "method_id": "spt-explicit-v1",
            "version": "1",
            "scope": "3x150mm full measured drive; explicit factors",
            "reference": "FHWA-IF-03-017 (2003), eq.3.1; GEC6 eq.4-1",
            "execution": "synthetic verification only",
            "reviewer": None,
            "limitation": (
                "No refusal extrapolation, default factors, test compliance or acceptance"
            ),
        },
        {
            "method_id": "spt-cn-sand-sqrt-v1",
            "version": "1",
            "scope": "Sand; explicit Pa/stress/range/cap",
            "reference": "FHWA-IF-03-017 (2003), eq.3.3 sand exponent 0.5",
            "execution": "synthetic verification only",
            "reviewer": None,
            "limitation": "Empirical normalization; no adopted range/cap supplied by software",
        },
        {
            "method_id": "stress-hydrostatic-1d-v1",
            "version": "1",
            "scope": "1D self-weight, reviewed horizontal layers, single hydrostatic water table",
            "reference": "FHWA NHI-06-088 (2006), sec.2.2-2.3; NHI-16-072 eq.11.28",
            "execution": "synthetic verification only",
            "reviewer": None,
            "limitation": "No perched/artesian/flow, loads, suction or extrapolation",
        },
    )


def correlation_registry() -> tuple[dict, ...]:
    return (
        {
            "method_id": "candidate-spt-friction-angle",
            "version": "unimplemented",
            "source": "FHWA-IF-03-017 (2003), Figure 3.3/Table 3.5 (candidate reference only)",
            "soil_types": ["cohesionless soils; detailed applicability not adopted"],
            "input_definitions": [
                "Original uncorrected SPT N versus corrected N must not be interchanged"
            ],
            "validity_range": None,
            "enabled": False,
            "reason": (
                "Exact applicability/range, numerical implementation and "
                "independent reviewer not verified"
            ),
        },
        {
            "method_id": "candidate-spt-relative-density",
            "version": "unimplemented",
            "source": "FHWA GEC6, Table 4-1/Figure 4-1 (candidate reference only)",
            "soil_types": ["sands; detailed applicability not adopted"],
            "input_definitions": [
                "Recorded SPT convention/energy/overburden basis must match adopted correlation"
            ],
            "validity_range": None,
            "enabled": False,
            "reason": (
                "No verified bounded implementation or independently reviewed benchmark dossier"
            ),
        },
    )


def pile_methods() -> tuple[dict, ...]:
    return tuple(
        {
            "method_id": identifier,
            "version": "1",
            "scope": scope,
            "reference": "FHWA-NHI-18-024 (2018), section10.3.5; Axial_Piles_v1 dossier",
            "execution": "synthetic verification only",
            "reviewer": None,
            "limitation": "Independent acceptance PENDING; no formal code or settlement pass",
        }
        for identifier, scope in (
            ("alpha-explicit-v1", "Short-term undrained clay; explicit alpha/su/caps/exclusions"),
            ("beta-explicit-v1", "Drained sand; explicit beta and hydrostatic effective stress"),
            (
                "base-clay-nc-explicit-v1",
                "Explicit Nc and uniform interpreted su zone to2D below toe",
            ),
            (
                "base-sand-n60-fhwa2018-v1",
                "Clean-base sand, N60>0 and<=50; resistance at5%D, not settlement",
            ),
        )
    )


def accepted_code_profiles() -> tuple[dict, ...]:
    """Typed project metadata never enables an independently unaccepted rule set."""
    return ()
