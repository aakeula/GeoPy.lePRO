"""Explicit labelled synthetic PIT data; never field calibration or defaults."""

import math


def setup(installation, calibration_id):
    return dict(
        test_id="SYN-PIT-01",
        pile_uuid=installation.payload["pile_uuid"],
        installation_key=installation.key,
        installation_revision=installation.revision,
        test_datetime="2026-10-19T10:00:00+01:00",
        concrete_age_days=0,
        pile_type="solid_circular_concrete",
        configuration="uncapped_axial_head_pulse_echo",
        head_condition="SYNTHETIC accessible sound prepared head; not field evidence",
        instrument_id="SYN-INSTRUMENT",
        calibration_attachment_ids=[calibration_id],
        contractual_procedure="SYNTHETIC numerical demonstration; no compliance claim",
        contractual_edition="SYN-v1",
        contractual_adoption_reference="Synthetic demonstration only",
        withdrawn_standard_acknowledged=True,
        length_m=10.0,
        diameter_m=0.6,
        wave_speed_evidence="SYNTHETIC assumed 4000 m/s; not concrete measurement",
        quality=dict(
            sampling_relative_tolerance=0.000001,
            minimum_duration_s=0.02,
            noise_ratio_warning=0.2,
            repeat_correlation_warning=0.9,
        ),
        impacts=[
            dict(
                id=i,
                position=position,
                sensor_id="SYN-SENSOR",
                calibration_reference=calibration_id,
                time_unit="ms",
                signal_unit="mm/s",
                raw_unit="mm/s",
                positive_direction="down",
                signal_type="velocity",
                sampling_interval_s=0.0001,
                scale=1.0,
                offset=0.0,
                sensor_min_raw=-1000.0,
                sensor_max_raw=1000.0,
            )
            for i, position in (("SYN-I1", "Head position A"), ("SYN-I2", "Head position B"))
        ],
    )


def rows():
    return [
        dict(
            impact_id=impact,
            sample_index=j,
            time=j * 0.1,
            value=1
            + scale
            * (10 * math.exp(-(((j - 20) / 3) ** 2)) + 4 * math.exp(-(((j - 70) / 3) ** 2))),
        )
        for impact, scale in (("SYN-I1", 1.0), ("SYN-I2", 0.98))
        for j in range(256)
    ]


def profile(setup_key):
    return dict(
        name="SYN explicit pulse-echo pipeline",
        setup_key=setup_key,
        quality_acknowledgement="SYNTHETIC findings reviewed; no site acceptance inferred",
        selected_impacts=["SYN-I1", "SYN-I2"],
        exclusions={},
        per_impact={
            i: dict(
                time_zero_sample=20,
                baseline=dict(method="mean", window=[0, 10]),
                integration=dict(method="not_applicable"),
                filter=dict(type="lowpass", order=2, cutoff_Hz=[1000.0], pad_samples=16),
                amplification=dict(enabled=True, alpha_per_s=20.0, start_s=0.0, max_gain=5.0),
            )
            for i in ("SYN-I1", "SYN-I2")
        },
    )


def interpretation():
    return dict(
        wave_speed=dict(
            nominal_m_s=4000.0,
            lower_m_s=3600.0,
            upper_m_s=4400.0,
            source="SYNTHETIC assumption only",
            category="assumed",
        ),
        timing_uncertainty_s=0.0001,
        reflections=[
            dict(
                impact_id="SYN-I1",
                sample=70,
                note="Known synthetic pulse; unidentified candidate in application",
            )
        ],
        unobservable_intervals=[
            dict(impact_id=i, start_s=0.0, end_s=0.0005, reason="SYN input-pulse/head zone")
            for i in ("SYN-I1", "SYN-I2")
        ],
    )
