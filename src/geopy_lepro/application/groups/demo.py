"""Clearly labelled artificial matrix fixtures; never field defaults or validation."""

import math
from uuid import uuid4

from geopy_lepro.engineering.foundationdesign_py.groups import EXCLUDED, interaction_basis


def synthetic_model():
    provenance = dict(
        category="assumed",
        source="SYNTHETIC matrix arithmetic only",
        uncertainty="No field calibration",
        applicability="Synthetic verification",
    )
    piles = [
        dict(
            uuid=str(uuid4()),
            id="SYN-GP" + str(i + 1),
            design_key="SYN-design-" + str(i),
            design_revision=1,
            x_m=x,
            y_m=y,
            diameter_m=0.5,
            length_m=4,
            EA_kN=30000000 * math.pi * 0.5**2 / 4,
        )
        for i, (x, y) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1)))
    ]
    value = dict(
        name="SYNTHETIC immediate elastic group",
        group_id="SYN-G1",
        cap_id="SYN-C1",
        cap_model="rigid_free_standing",
        pile_type="circular_bored",
        units=dict(length="m", force="kN", stress="kPa", moment="kN m", rotation="rad"),
        excluded_conditions_absent=dict.fromkeys(EXCLUDED, True),
        reference=dict(
            crs="SYNTHETIC local Cartesian metre grid",
            datum="Synthetic datum",
            axes="right_handed_z_down",
            coordinate_kind="design",
            x_m=0,
            y_m=0,
            head_level_m=10,
            load_basis="SYNTHETIC incremental applied loads; no self-weight",
        ),
        ground=dict(
            provenance,
            model="homogeneous_elastic_halfspace",
            Es_kPa=10000,
            nu=0.3,
            Es_parameter_id="SYN-Es",
            nu_parameter_id="SYN-nu",
        ),
        model_key="SYN-model",
        model_revision=1,
        water_key="SYN-water",
        water_revision=1,
        piles=piles,
        isolated=dict(
            provenance,
            stiffness_kN_per_m=10000,
            max_compression_kN=500,
            includes_pile_elasticity=True,
            evidence_ids=["SYN-EVIDENCE"],
            single_pile_run=None,
        ),
        interaction=dict(
            provenance,
            evidence_ids=["SYN-EVIDENCE"],
            alpha=[[1 if i == j else 0.2 for j in range(4)] for i in range(4)],
        ),
        actions=[
            dict(
                id="SYN concentric",
                V_kN=400,
                Mx_kNm=0,
                My_kNm=0,
                x_m=0,
                y_m=0,
                source="SYNTHETIC independent arithmetic",
            ),
            dict(
                id="SYN eccentric",
                V_kN=400,
                Mx_kNm=40,
                My_kNm=-80,
                x_m=0,
                y_m=0,
                source="SYNTHETIC eccentric arithmetic",
            ),
        ],
        settings=dict(force_kN=1e-7, moment_kNm=1e-7, compatibility_m=1e-10, condition_limit=1e10),
    )
    bind_basis(value)
    return value


def bind_basis(value):
    """Explicit helper for the synthetic fixture / user's conscious reassessment only."""
    value["interaction"]["basis"] = interaction_basis(value)
    p = value["piles"][0]
    value["isolated"]["basis"] = dict(
        diameter_m=p["diameter_m"],
        length_m=p["length_m"],
        EA_kN=p["EA_kN"],
        model_key=value["model_key"],
        model_revision=value["model_revision"],
        water_key=value["water_key"],
        water_revision=value["water_revision"],
    )


def create_demo(repository, author):
    from geopy_lepro.application.investigation.demo import synthetic_model as ground_model
    from geopy_lepro.application.investigation.demo import synthetic_water
    from geopy_lepro.application.projects.contracts import ProjectError

    if not repository.read_record("project").payload.get("synthetic"):
        raise ProjectError("Synthetic group demonstration requires a labelled synthetic project")
    sources = repository.seed_investigation_demo(author)
    api = repository.investigation()

    def approve(record):
        for state in ("submitted", "checked", "approved"):
            record = api.review(
                record.key,
                record.revision,
                state,
                author + " SYN " + state,
                "SYNTHETIC local workflow simulation; not independent acceptance",
            )
        return record

    ground = ground_model(sources["model_evidence"])
    ground["name"] = "SYNTHETIC homogeneous elastic halfspace interpretation"
    ground["layers"] = [ground["layers"][0]]
    ground["layers"][0]["bottom"] = 5
    for name, val, unit, identifier in (("Es", 10000, "kPa", "SYN-Es"), ("nu", 0.3, "1", "SYN-nu")):
        ground["layers"][0]["parameters"].append(
            dict(
                id=identifier,
                name=name,
                value=val,
                unit=unit,
                category="representative",
                stress_role="",
                source="SYNTHETIC explicit elastic parameter",
                uncertainty="Not calibrated",
                notes="Synthetic halfspace idealization only",
                links=[sources["model_evidence"]],
                estimate=False,
            )
        )
    model = approve(api.save_model(None, ground, 0, author))
    water = approve(
        api.save_water(None, synthetic_water(model.key, sources["water_evidence"]), 0, author)
    )
    value = synthetic_model()
    value.update(
        model_key=model.key,
        model_revision=model.revision,
        water_key=water.key,
        water_revision=water.revision,
    )
    for pile in value["piles"]:
        # Registered member design geometry, not a fabricated successful capacity calculation.
        design = repository.design_save(
            "design:input:" + str(uuid4()),
            dict(
                name=pile["id"],
                model_key=model.key,
                water_key=water.key,
                length_unit="m",
                pile=dict(
                    id=pile["id"],
                    type="circular_bored",
                    diameter=pile["diameter_m"],
                    length=pile["length_m"],
                    head_level=10,
                    toe_level=6,
                    vertical_datum="Synthetic datum",
                ),
                group_basis=dict(
                    x_m=pile["x_m"],
                    y_m=pile["y_m"],
                    EA_kN=pile["EA_kN"],
                    crs=value["reference"]["crs"],
                    coordinate_kind="design",
                ),
                findings=["SYNTHETIC geometry only; capacity input incomplete"],
                dependencies={model.key: model.revision, water.key: water.revision},
            ),
            0,
            author,
        )
        pile.update(uuid=design.record_id, design_key=design.key, design_revision=design.revision)
    evidence = repository.validation_result_evidence(
        dict(
            label="SYNTHETIC group fixture; not engineering validation",
            isolated_stiffness="Explicit artificial10000kN/m includes pile elasticity",
            interaction="Artificial reciprocal.2 offdiagonal; no physical spacing law",
        ),
        author,
    )
    value["interaction"]["evidence_ids"] = [evidence["attachment_id"]]
    value["isolated"]["evidence_ids"] = [evidence["attachment_id"]]
    bind_basis(value)
    return value


def published_comparator():
    """1971 AppendixC normalized mechanics only, outside physical bored-pile scope."""
    import copy

    m = synthetic_model()
    template = m["piles"][0]
    m["piles"] = []
    for i, (x, y) in enumerate(((-5, -2.5), (0, -2.5), (5, -2.5), (-5, 2.5), (0, 2.5), (5, 2.5))):
        p = copy.deepcopy(template)
        p.update(uuid=str(uuid4()), id=str(i + 1), x_m=x, y_m=y, diameter_m=1, length_m=25)
        m["piles"].append(p)
    m["isolated"]["stiffness_kN_per_m"] = 1 / 0.0003048
    alpha = []
    for a in m["piles"]:
        row = []
        for b in m["piles"]:
            dx, dy = abs(a["x_m"] - b["x_m"]), abs(a["y_m"] - b["y_m"])
            row.append(
                1
                if dx == dy == 0
                else 0.42
                if dx + dy == 5
                else 0.35
                if dx == dy == 5
                else 0.27
                if dx + dy == 10
                else 0.25
            )
        alpha.append(row)
    m["interaction"]["alpha"] = alpha
    m["actions"] = [
        dict(
            id="Published mechanics only",
            V_kN=300,
            Mx_kNm=0,
            My_kNm=0,
            x_m=0,
            y_m=0,
            source="Poulos & Mattes1971 AppendixC; not field validation",
        )
    ]
    bind_basis(m)
    return m
