"""Stored axial action contract: source head loads are not element forces/cap moments."""

from types import SimpleNamespace

import pytest

from geopy_lepro.application.projects.contracts import ProjectError
from geopy_lepro.application.structural.demo import blank_model
from geopy_lepro.application.structural.service import StructuralService


def test_scaffold_has_no_engineering_defaults():
    m = blank_model()
    assert m["diameter_m"] is None and not m["actions"] and not m["bars"]
    assert all(m[k]["E_kPa"] is None for k in ("concrete", "steel"))
    assert all(v is None for v in m["settings"].values())


@pytest.mark.parametrize(
    "kind,payload,link,expected",
    [
        (
            "settlement:job",
            dict(
                result=dict(
                    cases=[dict(result=dict(steps=[dict(load_kN=123.0, forces_kN=[120.0, 110.0])]))]
                )
            ),
            dict(variant=0, step=0),
            123.0,
        ),
        (
            "group:job",
            dict(
                result=dict(
                    cases=[
                        dict(
                            result=dict(
                                cases=[
                                    dict(
                                        supported=True,
                                        Mx_kNm=800.0,
                                        piles=[dict(uuid="pile-a", load_kN=321.0)],
                                    )
                                ]
                            )
                        )
                    ]
                )
            ),
            dict(variant=0, case=0, pile_uuid="pile-a"),
            321.0,
        ),
    ],
)
def test_exact_stored_axial(kind, payload, link, expected):
    record = SimpleNamespace(
        kind=kind, payload=payload, revision=3, freshness="current", execution="succeeded"
    )
    repository = SimpleNamespace(read_record=lambda _: record)
    service = StructuralService(repository, None)
    query = dict(link, key="source", revision=3)
    assert service.source_axial(query) == expected
    with pytest.raises(ProjectError):
        service.source_axial(dict(query, revision=2))
    with pytest.raises(ProjectError):
        service.source_axial(dict(query, variant=-1))


def test_as_built_contract_keeps_axes_sources_and_original(monkeypatch):
    """Synthetic DTOs exercise service guards; no real review/evidence is created."""
    import copy

    import geopy_lepro.application.structural.service as module
    from geopy_lepro.application.structural.demo import synthetic_model
    from geopy_lepro.engineering.foundationdesign_py.structural.sections import METHOD

    monkeypatch.setattr(
        module, "execution_gate", lambda *args: dict(mode="SYNTHETIC contract test")
    )
    original = synthetic_model()
    original["pile_uuid"] = "SYN-pile"
    value = copy.deepcopy(original)
    value.update(
        assessment_kind="separate_as_built_section",
        original_analysis=dict(key="old", revision=3),
        survey_axis_map="x_northing_y_easting_z_down",
        reinforcement_source="SYN attributed reinforcement",
        as_built_geometry_reconciliation="SYN checked same diameter/head-level; no redistribution",
        evidence_ids=["SYN-unit-test-only-not-a-real-attachment"],
        source_links=[
            dict(key="survey", revision=3, role="survey"),
            dict(key="installation", revision=3, role="installation"),
        ],
    )
    value["section_reference"]["y"] = 0.1
    value["actions"][0]["target_reference"]["y"] = 0.1

    def record(key, kind, payload):
        return SimpleNamespace(
            key=key, kind=kind, revision=3, freshness="current", review="approved", payload=payload
        )

    records = dict(
        old=record("old", "structural:job", dict(input=original)),
        survey=record(
            "survey",
            "qa:survey",
            dict(
                role="surveyed",
                point_kind="head",
                pile_uuid="SYN-pile",
                easting=0.1,
                northing=0.0,
                unit="m",
                level=10.0,
                vertical_datum="SYN datum",
                crs="SYN local",
                findings=[],
            ),
        ),
        installation=record(
            "installation",
            "construction:installation",
            dict(
                pile_uuid="SYN-pile",
                actual=dict(diameter=1.0, unit="m", datum="SYN datum", cutoff_level=10.0),
            ),
        ),
    )
    baseline = copy.deepcopy(original)
    api = SimpleNamespace(build_id="SYN unit contract", inventory=lambda: [dict(method_id=METHOD)])
    repo = SimpleNamespace(
        read_record=lambda key: records.get(key),
        validation_reviews=lambda: api,
        validation_check_evidence=lambda ids: None,
    )
    service = StructuralService(repo, None)
    assert service.context(value)[0] == dict(survey=3, installation=3, old=3)
    assert original == baseline
    value["source_links"].append(dict(key="survey", revision=3, role="survey"))
    with pytest.raises(ProjectError, match="exactly one"):
        service.context(value)
    value["source_links"].pop()
    for field in ("reinforcement_source", "as_built_geometry_reconciliation"):
        prior = value[field]
        value[field] = None
        with pytest.raises(ProjectError):
            service.context(value)
        value[field] = prior
    records["survey"].payload["northing"] = 0.2
    value["section_reference"]["x"] = 0.2
    with pytest.raises(ProjectError, match="Second-axis"):
        service.context(value)
    records["survey"].payload["northing"] = 0.0
    value["section_reference"]["x"] = 0.0
    records["installation"].payload["actual"]["diameter"] = 0.9
    with pytest.raises(ProjectError, match="diameter"):
        service.context(value)
