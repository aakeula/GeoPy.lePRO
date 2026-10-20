"""Explicit synthetic fixture; no region-derived engineering properties."""


def synthetic_model():
    provenance = dict(
        category="assumed",
        source="SYNTHETIC numerical fixture only",
        uncertainty="Not field calibrated",
        applicability="Synthetic verification",
    )
    return dict(
        name="SYN axial load-transfer",
        excluded_conditions_absent=dict.fromkeys(
            (
                "groups",
                "cyclic",
                "consolidation",
                "downdrag",
                "lateral",
                "time_dependent",
                "rock_socket",
                "cracking",
                "body_force",
            ),
            True,
        ),
        pile_type="circular_bored",
        loading="monotonic_compression",
        units=dict(length="m", force="kN", stress="kPa"),
        diameter_m=0.5,
        length_m=4.0,
        elastic_modulus_kPa=30000000.0,
        pile_id="SYN-11A-P1",
        geometry_provenance=provenance,
        stiffness_provenance=provenance,
        head_elevation_m=10.0,
        datum="Synthetic datum",
        base=dict(provenance, points=[[0, 0], [0.02, 1000], [0.1, 2000]]),
        layers=[
            dict(
                layer_id="SYN-L1",
                top_m=0.0,
                bottom_m=2.0,
                curve=dict(provenance, points=[[0, 0], [0.005, 40], [0.02, 60]]),
            ),
            dict(
                layer_id="SYN-L2",
                top_m=2.0,
                bottom_m=4.0,
                curve=dict(provenance, points=[[0, 0], [0.005, 60], [0.02, 90]]),
            ),
        ],
        loads_kN=[0, 100, 200, 300, 400, 500, 600, 700],
        assumptions="Stationary soil, incremental head load, no body force; synthetic",
        settings=dict(
            mesh_m=0.25,
            force_absolute_kN=1e-6,
            force_relative=1e-9,
            movement_m=1e-10,
            max_iterations=60,
        ),
    )
