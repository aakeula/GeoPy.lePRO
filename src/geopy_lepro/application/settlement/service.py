"""Explicit experimental load-transfer orchestration through typed ports."""

import copy
from typing import Protocol
from uuid import uuid4

from geopy_lepro.application.designs.service import DesignExecutor
from geopy_lepro.application.projects.contracts import (
    OperationCancelled,
    ProjectError,
    ProjectSession,
)
from geopy_lepro.application.validation.service import execution_gate
from geopy_lepro.engineering.foundationdesign_py.settlement import METHOD, validate


class SettlementRepository(ProjectSession, Protocol):
    def settlement_save(self, key, payload, expected_revision, author): ...
    def settlement_begin(self, details, author): ...
    def settlement_running(self, key, expected_revision, author): ...
    def settlement_finish(self, key, result, state, author): ...


class SettlementService:
    def __init__(self, repository: SettlementRepository, executor: DesignExecutor):
        self.repository, self.executor = repository, executor

    def inputs(self):
        return tuple(r for r in self.repository.list_records() if r.kind == "settlement:input")

    def context(self, payload):
        execution_gate(self.repository, ["axial-piecewise-load-transfer/1"])
        dependencies = {}
        for key, kind in (
            (payload["model_key"], "ground:model"),
            (payload["water_key"], "ground:water"),
        ):
            record = self.repository.read_record(key)
            if (
                not record
                or record.kind != kind
                or record.review != "approved"
                or record.freshness != "current"
            ):
                raise ProjectError("Approved current ground and groundwater revisions required")
            dependencies.update(record.payload.get("dependencies", {}))
            dependencies[key] = record.revision
        ground = self.repository.read_record(payload["model_key"]).payload
        water = self.repository.read_record(payload["water_key"]).payload
        if payload.get("pile_uuid"):
            design = self.repository.read_record(payload.get("design_key", ""))
            if (
                not design
                or design.kind != "design:input"
                or design.record_id != payload["pile_uuid"]
                or design.payload.get("pile", {}).get("id") != payload["pile_id"]
                or design.freshness != "current"
            ):
                raise ProjectError("Prediction pile identity requires its current design record")
            dependencies[design.key] = design.revision
        if water.get("model_key") != payload["model_key"]:
            raise ProjectError("Groundwater must belong to selected model")
        if ground.get("length_unit") != "m" or payload["datum"] != ground.get("vertical_datum"):
            raise ProjectError("Explicit compatible SI ground reference required")
        if abs(payload["head_elevation_m"] - ground["ground_elevation"]) > 1e-9:
            raise ProjectError("Only pile heads at ground level supported")
        for layer in payload["layers"]:
            source = next((r for r in ground["layers"] if r["id"] == layer["layer_id"]), None)
            if not source or layer["top_m"] < source["top"] or layer["bottom_m"] > source["bottom"]:
                raise ProjectError(
                    "Load-transfer layers must follow selected approved ground layers"
                )
        for item in payload.get("calibration_history", []):
            test = self.repository.read_record(item["static_key"])
            if not test or test.revision != item["static_revision"] or test.freshness != "current":
                raise ProjectError(
                    "Calibration source changed; explicitly create a new model revision"
                )
            dependencies[item["static_key"]] = item["static_revision"]
        return dependencies

    def save(self, key, payload, revision, author):
        value = copy.deepcopy(payload)
        old = self.repository.read_record(key)
        if old and old.payload.get("calibration_history", []) != value.get(
            "calibration_history", []
        ):
            raise ProjectError("Calibration history is immutable; use Create calibrated copy")
        try:
            validate(value)
            value["dependencies"] = self.context(value)
        except (KeyError, ValueError, TypeError) as error:
            raise ProjectError(str(error)) from error
        return self.repository.settlement_save(key, value, revision, author)

    def run(
        self, key, author, cancelled=lambda: False, progress=lambda a, b: None, sensitivity=None
    ):
        source = self.repository.read_record(key)
        if not source or source.kind != "settlement:input" or source.freshness != "current":
            raise ProjectError("Save a current experimental input first")
        payload = source.payload
        dependencies = self.context(payload)
        if dependencies != payload["dependencies"]:
            raise ProjectError("Source revisions changed; save and review inputs explicitly")
        dependencies[key] = source.revision
        cases = [("Original prediction", payload)]
        for label, settings, loads in sensitivity or []:
            variant = copy.deepcopy(payload)
            variant["settings"], variant["loads_kN"] = settings, loads
            validate(variant)
            cases.append((label, variant))
        if len(cases) > 5:
            raise ProjectError("At most four sensitivity variants")
        details = dict(
            operation="axial_load_settlement",
            method=METHOD,
            dependencies=dependencies,
            input=payload,
            case_inputs=[dict(label=label, model=model) for label, model in cases],
        )
        job = self.repository.settlement_begin(details, author)
        try:
            self.repository.settlement_running(job.key, job.revision, author)
            result = self.executor.execute(cases, cancelled, progress)
            state = (
                "succeeded"
                if all(c["result"]["status"] == "converged" for c in result["cases"])
                else "failed"
            )
            result.update(
                method=METHOD,
                method_version="1",
                validation="Independent engineering acceptance pending",
                serviceability="Not assessed",
            )
        except OperationCancelled as error:
            result, state = dict(diagnostics=[str(error)], cases=[]), "cancelled"
        except Exception as error:
            result, state = dict(diagnostics=[str(error)], cases=[]), "failed"
        return self.repository.settlement_finish(job.key, result, state, author)

    def compare(self, prediction_key, static_key, static_revision, declarations, author):
        prediction = self.repository.read_record(prediction_key)
        test = self.repository.record_revision(static_key, static_revision)
        if (
            not prediction
            or prediction.kind != "settlement:job"
            or prediction.payload.get("state") != "succeeded"
        ):
            raise ProjectError("A completed prediction is required")
        if not test or test.kind != "static:run" or test.execution != "succeeded":
            raise ProjectError("Select a stored static-test job revision")
        for field in (
            "load_reference",
            "movement_reference",
            "construction_differences",
            "purpose",
        ):
            if not declarations.get(field):
                raise ProjectError("Comparison declaration required: " + field)
        value = prediction.payload["input"]
        setup = test.payload["input"]["setup"]
        checks = {
            field: setup.get(field)
            for field in (
                "diameter",
                "length",
                "geometry_unit",
                "datum",
                "pile_head_level",
                "pile_toe_level",
                "reference_id",
            )
        }
        checks["prediction_pile_uuid"] = value.get("pile_uuid")
        checks["test_pile_uuid"] = setup.get("pile_uuid")
        checks["same_pile"] = bool(value.get("pile_uuid")) and (
            value["pile_uuid"] == setup.get("pile_uuid")
        )
        compatible = (
            checks["same_pile"]
            and declarations.get("load_reference_compatible") is True
            and declarations.get("movement_reference_compatible") is True
            and checks["geometry_unit"] == "m"
            and checks["diameter"] == value["diameter_m"]
            and checks["length"] == value["length_m"]
            and checks["datum"] == value["datum"]
            and checks["pile_head_level"] == value["head_elevation_m"]
            and checks["pile_toe_level"] == value["head_elevation_m"] - value["length_m"]
        )
        branches = {
            row.get("branch")
            for row in test.payload.get("result", {}).get("processed", [])
            if row.get("event") == "loading"
        }
        branch = declarations.get("branch")
        if branch not in branches:
            raise ProjectError("Explicit loading branch selection required")
        rows = [
            row
            for row in test.payload.get("result", {}).get("processed", [])
            if row.get("branch") == branch and row.get("event") == "loading"
        ]
        details = dict(
            operation="static_prediction_comparison",
            method=METHOD,
            dependencies={prediction_key: prediction.revision, static_key: static_revision},
            record=dict(
                prediction=prediction.payload,
                static_test=test.payload,
                declarations=declarations,
                geometry_checks=checks,
                prediction_freshness=prediction.freshness,
                stored_test_revision=static_revision,
                current_test_revision=self.repository.read_record(static_key).revision,
                compatible=compatible,
                warning=(
                    "Comparison only; calibration data cannot be independent validation; "
                    "construction and reference differences require engineering review"
                ),
            ),
            result=dict(
                observations=rows,
                compatible=compatible,
                method=METHOD,
                cases=prediction.payload["result"]["cases"],
            ),
        )
        return self.repository.settlement_save(
            "settlement:input:comparison:" + str(uuid4()), details, 0, author
        )

    def calibrate(self, original_key, adjusted, static_key, static_revision, reason, author):
        original = self.repository.read_record(original_key)
        test = self.repository.record_revision(static_key, static_revision)
        if (
            not original
            or original.kind != "settlement:input"
            or not test
            or test.kind != "static:run"
            or test.execution != "succeeded"
            or original.freshness != "current"
            or not reason
        ):
            raise ProjectError(
                "Original input, stored test revision and calibration rationale required"
            )
        value = copy.deepcopy(original.payload)
        allowed = {"elastic_modulus_kPa", "stiffness_provenance", "layers", "base"}
        if set(adjusted) - allowed:
            raise ProjectError("Calibration may adjust stiffness and curves only")
        if not adjusted:
            raise ProjectError("Calibration requires at least one explicit adjustment")
        for key in adjusted:
            value[key] = copy.deepcopy(adjusted[key])
        old_layers = [
            (r["layer_id"], r["top_m"], r["bottom_m"]) for r in original.payload["layers"]
        ]
        if old_layers != [(r["layer_id"], r["top_m"], r["bottom_m"]) for r in value["layers"]]:
            raise ProjectError("Calibration cannot change geometry or layer boundaries")
        if "elastic_modulus_kPa" in adjusted:
            value["stiffness_provenance"]["category"] = "calibrated"
        if "layers" in adjusted:
            for layer in value["layers"]:
                layer["curve"]["category"] = "calibrated"
        if "base" in adjusted:
            value["base"]["category"] = "calibrated"
        history = list(value.get("calibration_history", []))
        history.append(
            dict(
                parent_key=original.key,
                parent_revision=original.revision,
                parent_snapshot=original.payload,
                static_key=static_key,
                static_revision=static_revision,
                static_snapshot=test.payload,
                adjustments={k: dict(before=original.payload[k], after=value[k]) for k in adjusted},
                reason=reason,
                warning="Non-unique fit; calibration observations are not independent validation",
            )
        )
        value["calibration_history"] = history
        value["name"] += " / calibrated copy"
        return self.save("settlement:input:" + str(uuid4()), value, 0, author)
