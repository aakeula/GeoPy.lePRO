"""Implemented method inventory, not an engineering approval allowlist."""

from geopy_lepro.engineering.registry import investigation_methods, pile_methods


def method_catalogue():
    records = list(investigation_methods()) + list(pile_methods())
    for identifier, scope, reference in (
        ("monitoring-differences/1", "Offline scalar differences, exact-epoch differential "
         "movement and explicit UTC interval rates; no adequacy inference",
         "Monitoring_Movements_v1.md"),
        (
            "circular-explicit-strain-section/1",
            "Generic circular RC strain compatibility; no code acceptance",
            "Structural_Sections_v1.md",
        ),
        (
            "bored-pile-axial-v1",
            "Explicit circular bored-pile axial resistance",
            "Axial_Piles_v1.md",
        ),
        (
            "concrete-cylinder-ledger-v1",
            "Circular volume and ticket ledger identities",
            "Concrete_Reconciliation_v1.md",
        ),
        (
            "cartesian-as-built-v1",
            "Common Cartesian reference survey differences",
            "As_Built_v1.md",
        ),
        (
            "static-compression-processing-v1",
            "Explicit branches and calibrated readings",
            "Static_Tests_v1.md",
        ),
        (
            "davisson",
            "Selected static loading branch, explicit offset/stiffness",
            "Static_Tests_v1.md",
        ),
        ("diameter_fraction", "Explicit diameter fraction intersection", "Static_Tests_v1.md"),
        ("chin_kondner", "Selected bounded regression/extrapolation", "Static_Tests_v1.md"),
        ("de_beer", "Selected two-branch log regression", "Static_Tests_v1.md"),
        (
            "axial-piecewise-load-transfer/1",
            "Single circular bored pile, monotonic compression",
            "Nonlinear_Axial_Load_Transfer_v1.md",
        ),
        ("elastic-group-interaction/1", "Immediate elastic identical vertical bored-pile group",
         "Elastic_Group_Interaction_v1.md"),
        (
            "pit-pulse-echo/1",
            "Low-strain uncapped solid circular concrete pulse echo",
            "PIT_Pulse_Echo_v1.md",
        ),
    ):
        records.append(dict(method_id=identifier, version="1", scope=scope, reference=reference))
    return tuple(records)
