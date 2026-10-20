"""Clearly labelled artificial inputs; never project material defaults."""

import copy


def pending_basis():
    return dict(
        profile_id="EC2-intended-unadopted",
        profile_version="1",
        standards_family="Eurocode 2",
        edition=None,
        national_annex=None,
        project_provisions=None,
        licensed_copy_location=None,
        reviewer=None,
        status="draft",
        code_specific_verification="blocked pending approved basis",
    )


def synthetic_model():
    p = dict(
        model="elastic_perfectly_plastic",
        category="assumed",
        source="SYNTHETIC analytical fixture; not a code design value",
        uncertainty="Artificial; physical variability not assessed",
        applicability="Numerical mechanics demonstration only",
    )
    ref = dict(id="SYN section centroid", system="SYN local", x=0.0, y=0.0, unit="m")
    return dict(
        name="SYNTHETIC circular section",
        scope="circular_rc_static_uniaxial",
        units="m_kN_kPa",
        diameter_m=1.0,
        geometry_source="SYNTHETIC geometry",
        concrete=dict(p, E_kPa=20000000.0, plateau_kPa=20000.0, limit_strain=0.002),
        steel=dict(p, E_kPa=200000000.0, plateau_kPa=200000.0, limit_strain=0.01),
        bars=[
            dict(id=f"B{i}", x_m=x, y_m=y, diameter_m=0.02)
            for i, (x, y) in enumerate(((0.3, 0.0), (-0.3, 0.0), (0.0, 0.3), (0.0, -0.3)), 1)
        ],
        settings=dict(
            edge_subdivisions=12,
            max_iterations=200,
            optimizer_tolerance=1e-14,
            N_tolerance_kN=1e-4,
            M_tolerance_kNm=1e-5,
        ),
        actions=[
            dict(
                id="SYN action",
                axes="right_handed_z_down_bending_x",
                factoring_state="already_factored",
                source_eccentricities_complete=True,
                included_eccentricity_ids=[],
                source_reference=ref,
                target_reference=copy.deepcopy(ref),
                eccentricity_additions=[],
                components=[
                    dict(
                        id="SYN supplied pair",
                        N=7967.078969503715,
                        M=0.0,
                        force_unit="kN",
                        moment_unit="kN m",
                        source="SYN analytical uniform compression",
                        bending_source="Explicit SYN symmetry assumption",
                    )
                ],
            )
        ],
        source_links=[],
        section_reference=copy.deepcopy(ref),
        evidence_ids=[],
        basis=pending_basis(),
        assessment_kind="design_section",
        original_analysis=None,
    )


def create_demo(session, author):
    if not session.read_record("project").payload.get("synthetic"):
        raise ValueError("Synthetic fixture requires a clearly labelled synthetic project")
    return synthetic_model()


def blank_model():
    """Schema scaffold only. No synthetic engineering values enter a real setup."""
    m = synthetic_model()
    m.update(
        name="New experimental section",
        diameter_m=None,
        geometry_source="",
        bars=[],
        actions=[],
        source_links=[],
        section_reference=dict(id="", system="", x=None, y=None, unit="m"),
    )
    for key in ("concrete", "steel"):
        m[key].update(
            E_kPa=None,
            plateau_kPa=None,
            limit_strain=None,
            category="",
            source="",
            uncertainty="",
            applicability="",
        )
    m["settings"] = dict.fromkeys(m["settings"], None)
    return m
