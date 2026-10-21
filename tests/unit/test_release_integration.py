"""Cross-module identity is independent of matching geometry or local declarations."""

from copy import deepcopy
from types import SimpleNamespace

import pytest

from geopy_lepro.application.settlement.demo import synthetic_model
from geopy_lepro.application.settlement.service import SettlementService


@pytest.mark.parametrize(
    "prediction_uuid,expected", [(None, False), ("other", False), ("same", True)]
)
def test_static_comparison_requires_persistent_pile_identity(prediction_uuid, expected):
    model = synthetic_model()
    if prediction_uuid:
        model["pile_uuid"] = prediction_uuid
    prediction = SimpleNamespace(
        kind="settlement:job",
        revision=1,
        freshness="current",
        payload=dict(state="succeeded", input=model, result=dict(cases=[])),
    )
    test = SimpleNamespace(
        kind="static:run",
        revision=1,
        execution="succeeded",
        payload=dict(
            input=dict(
                setup=dict(
                    diameter=model["diameter_m"],
                    length=model["length_m"],
                    geometry_unit="m",
                    datum=model["datum"],
                    pile_head_level=model["head_elevation_m"],
                    pile_toe_level=model["head_elevation_m"] - model["length_m"],
                    reference_id="frame",
                    pile_uuid="same",
                )
            ),
            result=dict(processed=[dict(branch="B1", event="loading")]),
        ),
    )

    class Repository:
        def read_record(self, key):
            return prediction if key == "prediction" else test

        def record_revision(self, key, revision):
            return test

        def settlement_save(self, key, details, revision, author):
            return details

    before = deepcopy(prediction.payload)
    result = SettlementService(Repository(), None).compare(
        "prediction",
        "test",
        1,
        dict(
            load_reference="compression",
            movement_reference="down",
            construction_differences="explicitly checked",
            purpose="comparison only",
            branch="B1",
            load_reference_compatible=True,
            movement_reference_compatible=True,
        ),
        "TEST ONLY",
    )
    assert result["result"]["compatible"] is expected
    assert result["record"]["geometry_checks"]["same_pile"] is expected
    assert prediction.payload == before
