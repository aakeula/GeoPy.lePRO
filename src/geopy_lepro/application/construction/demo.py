"""Explicitly labelled synthetic records, never used as live project defaults."""


def installation(design):
    text = "SYNTHETIC observed fixture; no site observation or engineering acceptance"
    return dict(
        design_key=design.key,
        design_revision=design.revision,
        role="trial",
        date="2026-10-19",
        shift="day",
        contractor="SYN contractor",
        rig="SYN rig",
        personnel="SYN site engineer",
        boring_start="2026-10-19T07:00:00+01:00",
        boring_end="2026-10-19T09:00:00+01:00",
        boring_start_depth=0,
        boring_end_depth=10,
        encountered_strata=text,
        base_cleaning=text,
        base_inspection_evidence=text,
        casing={"applicability": "not_applicable", "observations": text},
        support_fluid={"applicability": "not_applicable", "observations": text},
        cage_details=text,
        cage_checks=text,
        cover_observations=text,
        tremie=text,
        placement_start="2026-10-19T10:00:00+01:00",
        placement_end="2026-10-19T11:00:00+01:00",
        interruptions="SYN none observed",
        founding_decision="SYN recorded founding instruction only",
        founding_reviewer="SYN reviewer",
        reviewer_instructions=text,
        departures="",
        actual=dict(
            diameter=1,
            ground_level=10,
            platform_level=10,
            cutoff_level=9,
            founding_level=0,
            placement_top_level=10,
            unit="m",
            datum="SYN datum",
            coordinates={"easting": 100, "northing": 200},
            coordinate_reference="SYN local grid",
        ),
        attachment_ids=[],
    )


def ticket(pile_uuid, attachments=None):
    return dict(
        ticket_id="SYN-T001",
        supplier="SYN supplier",
        mix_reference="SYN mix",
        batch_reference="SYN batch",
        delivery_time="2026-10-19T09:40:00+01:00",
        discharge_time="2026-10-19T10:00:00+01:00",
        placement_time="2026-10-19T10:00:00+01:00",
        unit="m3",
        delivered=10,
        rejected=1,
        returned=0.5,
        unplaced=0.5,
        observations="SYN deductions are explicitly recorded",
        attachment_ids=attachments or [],
        allocations=[
            dict(
                allocation_id="SYN-A001",
                pile_uuid=pile_uuid,
                quantity=8,
                unit="m3",
                reason="SYN entire net load allocated to trial pile",
                placement_start="2026-10-19T10:00:00+01:00",
                placement_end="2026-10-19T11:00:00+01:00",
                extent=dict(top_level=10, toe_level=0, unit="m", datum="SYN datum"),
            )
        ],
    )


def configuration():
    return dict(
        selection="actual",
        extent="full_placement",
        allowance_m3=0.2,
        allowance_source="SYN recorded allowance only; not a recommended construction allowance",
        assumptions="SYN uniform circular diameter; common datum; recorded full placement extent",
        tickets_complete=True,
        synchronized=False,
        measurements=[],
    )
