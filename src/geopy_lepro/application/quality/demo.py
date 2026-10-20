"""Explicit unsaved synthetic QA fixtures; never live project defaults."""

from uuid import uuid4

from geopy_lepro.application.construction.demo import installation


def prepare(api, author):
    if api.repository.read_record("project").payload.get("synthetic") is not True:
        raise ValueError("Synthetic fixture requires a synthetic project")
    piles = api.piles()
    if not piles:
        design = api.repository.design_save(
            "design:input:" + str(uuid4()),
            dict(
                pile=dict(
                    id="SYN-QA-P1",
                    diameter=0.6,
                    length=10,
                    head_level=10,
                    toe_level=0,
                    unit="m",
                    datum="SYN bench",
                ),
                dependencies={},
                findings=["SYN draft; ground-model evidence incomplete"],
            ),
            0,
            author,
        )
        api.repository.construction().save("installation", installation(design), author)
        piles = api.piles()
    pile = next(iter(piles))
    label = piles[pile]["label"]
    rows = []
    for role, e, n, z in [("design", 100, 200, 10), ("surveyed", 100.03, 200.04, 9.98)]:
        rows.append(
            dict(
                point_id="SYN-" + role,
                pile_id=label,
                pile_uuid=pile,
                role=role,
                point_kind="head",
                easting=e,
                northing=n,
                level=z,
                unit="m",
                crs="SYN local Cartesian",
                horizontal_datum="SYN origin",
                vertical_datum="SYN bench",
                reference_level="cutoff",
                survey_date="2026-10-19",
                surveyor="SYN surveyor",
                uncertainty=0,
                source="SYN arithmetic fixture",
                coordinate_type="projected_cartesian",
            )
        )
    profile = dict(
        version="SYN-1",
        source="SYN explicit project limit; not a standard",
        applicability="SYN pile only",
        limits=dict(radial_m=0.04, absolute_level_m=0.03),
    )
    requirements = dict(
        version="SYN-1",
        source="SYN project evidence policy",
        closure_authorities=["SYN Authority"],
        rules=[
            dict(
                category=k,
                minimum_state="reviewed" if k in {"design", "survey"} else "accepted",
                source="SYN explicitly configured requirement",
            )
            for k in [
                "design",
                "installation",
                "concrete",
                "material",
                "survey",
                "static_test",
                "integrity_test",
                "structural_review",
            ]
        ],
    )
    return dict(pile_uuid=pile, rows=rows, profile=profile, requirements=requirements)
