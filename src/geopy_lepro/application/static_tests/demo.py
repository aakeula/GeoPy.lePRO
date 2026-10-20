"""Clearly labelled synthetic observations/settings; never live project defaults."""

from datetime import datetime, timedelta


def setup(installation, design, attachment_id):
    return dict(
        test_id="SYN-ST01",
        test_type="top_down_compression",
        classification="trial_preliminary",
        installation_key=installation.key,
        installation_revision=installation.revision,
        design_key=design.key,
        design_revision=design.revision,
        test_date="2026-10-19",
        pile_age_days=0,
        diameter=0.6,
        length=10,
        geometry_unit="m",
        reference_level=10,
        pile_head_level=10,
        pile_toe_level=0,
        datum="SYN datum",
        geometry_source="SYN arithmetic fixture only; not a site measurement",
        procedure="SYN project procedure; no ASTM/EN compliance claim",
        procedure_edition="SYN-v1",
        reaction_system="SYN reaction system observation",
        reference_frame="SYN independent frame observation",
        reference_id="SYN-REF",
        schedule_review="approved",
        attachment_ids=[attachment_id],
        instruments=[
            dict(
                id=name,
                kind=kind,
                unit=unit,
                positive=positive,
                calibration_status="verified",
                calibration_attachment_id=attachment_id,
                valid_from="2026-01-01",
                valid_until="2027-01-01",
            )
            for name, kind, unit, positive in [
                ("SYN-LOAD", "load", "kN", "compression"),
                ("G1", "displacement", "mm", "down"),
                ("G2", "displacement", "mm", "down"),
            ]
        ],
        schedule=[
            dict(
                id=key,
                event=event,
                target_load=target,
                load_unit="kN",
                load_tolerance=0.001,
                minimum_hold_seconds=hold,
                source="SYN loading schedule only; no standard increment/hold assumed",
            )
            for key, event, target, hold in [
                ("S1", "loading", 150, 0),
                ("S2", "holding", 150, 120),
                ("S3", "unloading", 0, 0),
                ("S4", "reloading", 100, 0),
            ]
        ],
    )


def readings():
    rows = []
    origin = datetime.fromisoformat("2026-10-19T10:00:00+01:00")
    values = [
        (0, 0, "S1", "loading", "B1"),
        (50, 10, "S1", "loading", "B1"),
        (100, 20, "S1", "loading", "B1"),
        (150, 30, "S1", "loading", "B1"),
        (150, 30, "S2", "holding", "B1"),
        (150, 31, "S2", "holding", "B1"),
        (150, 31.5, "S2", "holding", "B1"),
        (100, 20, "S3", "unloading", "U1"),
        (50, 10, "S3", "unloading", "U1"),
        (0, 2, "S3", "unloading", "U1"),
        (50, 12, "S4", "reloading", "B2"),
        (100, 22, "S4", "reloading", "B2"),
    ]
    for index, (load, movement, stage, event, branch) in enumerate(values):
        rows.append(
            dict(
                id="R" + str(index),
                timestamp=(origin + timedelta(minutes=index)).isoformat(),
                stage=stage,
                event=event,
                branch=branch,
                load=load,
                load_unit="kN",
                load_source="SYN-LOAD",
                gauges={"G1": movement + 0.2, "G2": movement - 0.2},
                reference="SYN-REF",
                control_observations="SYN control observation only",
                observations="SYNTHETIC algebra fixture, not measured site data",
                interruption="",
            )
        )
    return rows


def settings(setup_key):
    common = dict(
        window_ids=["R0", "R1", "R2", "R3"],
        source="SYN method arithmetic fixture; FHWA references in method dossier",
        applicability_confirmed=True,
        applicability_notes="SYN illustrative free-column arithmetic, not "
        "independent bored-pile validation",
        diameter=0.6,
        length_unit="m",
    )
    return dict(
        setup_key=setup_key,
        gauge_method="arithmetic_mean",
        selected_gauges=["G1", "G2"],
        missing_channel_policy="all_required",
        minimum_channels=2,
        gauge_disagreement_mm=1,
        gauge_disagreement_source="SYN project fixture threshold; no universal tolerance",
        zero_adjustments={
            k: dict(value=0, unit="mm", source="SYN explicit initial zero decision")
            for k in ["G1", "G2"]
        },
        load_zero_adjustments={
            "SYN-LOAD": dict(value=0, unit="kN", source="SYN explicit load zero")
        },
        channel_exclusions={},
        exclusions={},
        reference_adjustments={},
        interruption_decisions={},
        creep_windows=[dict(start_id="R5", end_id="R6")],
        interpretations=[
            dict(
                common,
                method="davisson",
                profile="fhwa2006_metric",
                axial_length=10,
                area=0.2,
                area_unit="m2",
                modulus=500000,
                modulus_unit="kPa",
                stiffness_source="SYN EA=100000kN effective axial stiffness arithmetic only",
            ),
            dict(common, method="diameter_fraction", fraction=0.01),
        ],
    )


def requirements(setup_key):
    return dict(
        setup_key=setup_key,
        source="SYN project requirements, not standard acceptance limits",
        rules=[
            dict(
                id="SYN-S100",
                kind="settlement_at_load",
                load_kN=100,
                load_tolerance_kN=0.001,
                branch="B1",
                limit=25,
                unit="mm",
                source="SYN supplied project criterion",
            ),
            dict(
                id="SYN-residual",
                kind="residual_movement",
                limit=3,
                unit="mm",
                source="SYN supplied residual criterion",
            ),
            dict(
                id="SYN-creep",
                kind="creep_rate",
                stage="S2",
                limit=1,
                unit="mm/min",
                source="SYN supplied creep criterion",
            ),
        ],
    )
