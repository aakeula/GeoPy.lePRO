"""Version-bound group setup, execution and review through typed application ports."""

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
from geopy_lepro.engineering.foundationdesign_py.groups import METHOD, validate


class GroupRepository(ProjectSession, Protocol):
    def validation_result_evidence(self, data: dict, author: str) -> dict: ...

    def group_save(self, key, payload, revision, author): ...
    def group_begin(self, details, author): ...
    def group_running(self, key, revision, author): ...
    def group_finish(self, key, result, state, author): ...
    def group_benchmark_fixture(self) -> dict: ...


class GroupService:
    def __init__(self, repository: GroupRepository, executor: DesignExecutor):
        self.repository, self.executor = repository, executor

    def new_from_members(self, keys, model_key, water_key):
        from geopy_lepro.application.groups.demo import synthetic_model

        # A blank editor scaffold only: no synthetic engineering values are persisted.
        value = synthetic_model()
        model = self.repository.read_record(model_key)
        water = self.repository.read_record(water_key)
        if not model or not water:
            raise ProjectError("Select ground and groundwater records")
        value.update(
            name="New experimental group",
            group_id=str(uuid4()),
            cap_id=str(uuid4()),
            model_key=model.key,
            model_revision=model.revision,
            water_key=water.key,
            water_revision=water.revision,
        )
        value["excluded_conditions_absent"] = dict.fromkeys(
            value["excluded_conditions_absent"], False
        )
        value["reference"].update(
            crs="unresolved",
            datum=model.payload["vertical_datum"],
            head_level_m=model.payload["ground_elevation"],
            load_basis="",
            x_m=0,
            y_m=0,
        )
        empty = dict(category="assumed", source="", uncertainty="", applicability="")
        value["ground"] = dict(
            empty,
            model="homogeneous_elastic_halfspace",
            Es_kPa=None,
            nu=None,
            Es_parameter_id="",
            nu_parameter_id="",
        )
        value["isolated"] = dict(
            empty,
            stiffness_kN_per_m=None,
            max_compression_kN=None,
            includes_pile_elasticity=False,
            evidence_ids=[],
            basis={},
            single_pile_run=None,
        )
        value["piles"] = []
        for key in keys:
            record = self.repository.read_record(key)
            if not record or record.kind != "design:input":
                raise ProjectError("Select existing design members")
            p, basis = record.payload["pile"], record.payload.get("group_basis", {})
            value["piles"].append(
                dict(
                    uuid=record.record_id,
                    id=p["id"],
                    design_key=key,
                    design_revision=record.revision,
                    diameter_m=p["diameter"],
                    length_m=p["length"],
                    x_m=basis.get("x_m"),
                    y_m=basis.get("y_m"),
                    EA_kN=basis.get("EA_kN"),
                )
            )
            if basis.get("crs"):
                value["reference"]["crs"] = basis["crs"]
        value["interaction"] = dict(
            empty, evidence_ids=[], basis={}, alpha=[[None for _ in keys] for _ in keys]
        )
        value["actions"] = [
            dict(id="A1", V_kN=None, Mx_kNm=None, My_kNm=None, x_m=None, y_m=None, source="")
        ]
        return value

    def store_member_bases(self, payload, reason, author):
        if not str(reason).strip():
            raise ProjectError("Explain coordinate/material basis changes")
        value = copy.deepcopy(payload)
        for p in value["piles"]:
            record = self.repository.read_record(p["design_key"])
            if (
                not record
                or record.record_id != p["uuid"]
                or record.revision != p["design_revision"]
            ):
                raise ProjectError("Member design revision changed")
            basis = dict(
                x_m=p["x_m"],
                y_m=p["y_m"],
                EA_kN=p["EA_kN"],
                crs=value["reference"]["crs"],
                coordinate_kind="design",
            )
            if record.payload.get("group_basis") != basis:
                record = self.repository.design_save(
                    record.key,
                    dict(record.payload, group_basis=basis, group_basis_source=reason),
                    record.revision,
                    author,
                )
            p["design_revision"] = record.revision
        return value

    def reassess_basis(self, payload, reason):
        from geopy_lepro.application.groups.demo import bind_basis

        if not str(reason).strip():
            raise ProjectError("Explicit factor/stiffness applicability reassessment required")
        value = copy.deepcopy(payload)
        bind_basis(value)
        value.setdefault("basis_reassessments", []).append(str(reason))
        return value

    def context(self, value):
        gate = execution_gate(self.repository, [METHOD])
        dependencies = {}
        sources = {}
        for name, kind in (("model", "ground:model"), ("water", "ground:water")):
            r = self.repository.read_record(value[name + "_key"])
            if (
                not r
                or r.kind != kind
                or r.review != "approved"
                or r.freshness != "current"
                or r.revision != value[name + "_revision"]
            ):
                raise ProjectError("Exact approved current ground/water revisions required")
            dependencies.update(r.payload.get("dependencies", {}))
            dependencies[r.key] = r.revision
            sources[name] = r.payload
        ground, water = sources["model"], sources["water"]
        if water["model_key"] != value["model_key"] or water["model"] != "hydrostatic":
            raise ProjectError("Matching supported groundwater scenario required")
        ref = value["reference"]
        if (
            ground["length_unit"] != "m"
            or ground["vertical_datum"] != ref["datum"]
            or ground["ground_elevation"] != ref["head_level_m"]
        ):
            raise ProjectError("Compatible SI ground/cap level and datum required")
        # Interpret one explicitly approved homogeneous elastic layer only.
        if len(ground["layers"]) != 1:
            raise ProjectError(
                "One homogeneous approved layer required; layered elasticity unavailable"
            )
        layer = ground["layers"][0]
        params = {p["id"]: p for p in layer["parameters"]}
        for field, unit, parameter in (
            ("Es_kPa", "kPa", "Es_parameter_id"),
            ("nu", "1", "nu_parameter_id"),
        ):
            p = params.get(value["ground"][parameter])
            if (
                not p
                or p["unit"] != unit
                or p["value"] != value["ground"][field]
                or p["category"] not in {"representative", "characteristic", "design"}
            ):
                raise ProjectError("Elastic parameters must match selected approved ground records")
        for p in value["piles"]:
            design = self.repository.read_record(p["design_key"])
            if (
                not design
                or design.kind != "design:input"
                or design.record_id != p["uuid"]
                or design.revision != p["design_revision"]
                or design.freshness != "current"
            ):
                raise ProjectError("Exact current member UUID/design revision required")
            v = design.payload
            geometry = v["pile"]
            if (
                v["model_key"] != value["model_key"]
                or v["water_key"] != value["water_key"]
                or v["length_unit"] != "m"
                or geometry["type"] != "circular_bored"
                or geometry["id"] != p["id"]
                or geometry["diameter"] != p["diameter_m"]
                or geometry["length"] != p["length_m"]
                or geometry["head_level"] != ref["head_level_m"]
                or geometry["toe_level"] != ref["head_level_m"] - p["length_m"]
                or geometry["vertical_datum"] != ref["datum"]
            ):
                raise ProjectError("Member geometry/ground/reference mismatch")
            if layer["top"] != 0 or layer["bottom"] < p["length_m"]:
                raise ProjectError("Ground layer does not cover every pile")
            # Explicit versioned design coordinate/material basis; survey data is not substituted.
            if v.get("group_basis") != dict(
                x_m=p["x_m"],
                y_m=p["y_m"],
                EA_kN=p["EA_kN"],
                crs=ref["crs"],
                coordinate_kind="design",
            ):
                raise ProjectError("Store matching design group_basis coordinates/EA/CRS first")
            dependencies.update(v.get("dependencies", {}))
            dependencies[design.key] = design.revision
        ids = value["interaction"]["evidence_ids"]
        self.repository.validation_check_evidence(ids)
        self.repository.validation_check_evidence(value["isolated"]["evidence_ids"])
        if not value["isolated"]["evidence_ids"]:
            raise ProjectError("Isolated stiffness evidence required")
        basis = value["isolated"]["basis"]
        p = value["piles"][0]
        if basis != dict(
            diameter_m=p["diameter_m"],
            length_m=p["length_m"],
            EA_kN=p["EA_kN"],
            model_key=value["model_key"],
            model_revision=value["model_revision"],
            water_key=value["water_key"],
            water_revision=value["water_revision"],
        ):
            raise ProjectError("Isolated stiffness geometry/EA/ground basis mismatch")
        link = value["isolated"].get("single_pile_run")
        if link:
            run = self.repository.read_record(link["key"])
            if (
                not run
                or run.kind != "settlement:job"
                or run.revision != link["revision"]
                or run.freshness != "current"
                or run.execution != "succeeded"
            ):
                raise ProjectError("Selected single-pile result must be current and converged")
            inp = run.payload["input"]
            if (
                inp["model_key"] != value["model_key"]
                or inp["water_key"] != value["water_key"]
                or inp["diameter_m"] != p["diameter_m"]
                or inp["length_m"] != p["length_m"]
            ):
                raise ProjectError("Single-pile evidence geometry/scenario mismatch")
            dependencies[run.key] = run.revision
        # Captured statuses are separate from numerical execution and never promoted by a pass.
        status = next(
            r for r in self.repository.validation_reviews().inventory() if r["method_id"] == METHOD
        )
        return dependencies, dict(
            execution_policy=gate,
            method_status=status,
            software_build=self.repository.validation_reviews().build_id,
        )

    def save(self, key, payload, revision, author):
        value = copy.deepcopy(payload)
        try:
            validate(value)
            dependencies, validation = self.context(value)
        except (KeyError, TypeError, ValueError) as error:
            raise ProjectError(str(error)) from error
        value.update(dependencies=dependencies, validation=validation)
        return self.repository.group_save(
            key or "group:input:" + str(uuid4()), value, revision, author
        )

    def run(
        self, key, author, cancelled=lambda: False, progress=lambda a, b: None, sensitivity=None
    ):
        source = self.repository.read_record(key)
        if not source or source.kind != "group:input" or source.freshness != "current":
            raise ProjectError("Save a current group setup first")
        payload = source.payload
        dependencies, validation = self.context(payload)
        if payload.get("validation", {}).get("software_build") != validation["software_build"]:
            raise ProjectError("Software build changed: explicitly reassess/resave and recalculate")
        if dependencies != payload["dependencies"]:
            raise ProjectError("Sources changed: explicitly resave and reassess inputs")
        dependencies[key] = source.revision
        cases = [("Original group", payload)]
        for variant in sensitivity or []:
            value = copy.deepcopy(variant["model"])
            validate(value)
            deps, _ = self.context(value)
            dependencies.update(deps)
            cases.append((variant["label"], value))
        if not 1 <= len(cases) <= 5:
            raise ProjectError("At most four explicitly sourced sensitivity variants")
        details = dict(
            operation="group_analysis_and_baseline_comparison",
            method=METHOD,
            dependencies=dependencies,
            input=payload,
            validation=validation,
            case_inputs=[dict(label=label, model=model) for label, model in cases],
        )
        job = self.repository.group_begin(details, author)
        try:
            self.repository.group_running(job.key, job.revision, author)
            result = self.executor.execute(cases, cancelled, progress)
            if cancelled():
                raise OperationCancelled("Group analysis cancelled before commit")
            self.context(payload)  # Recheck the method gate before handing off a result.
            state = (
                "succeeded"
                if all(c["result"]["status"] == "converged" for c in result["cases"])
                else "failed"
            )
            result.update(
                method=METHOD,
                method_version="1",
                overall_assessment="incomplete",
                engineering_acceptance="PENDING; response is not acceptance",
            )
        except OperationCancelled as error:
            result, state = dict(cases=[], diagnostics=[str(error)]), "cancelled"
        except Exception as error:
            result, state = dict(cases=[], diagnostics=[str(error)]), "failed"
        return self.repository.group_finish(job.key, result, state, author)

    def request_review(self, key, notes, author):
        record = self.repository.read_record(key)
        if not record or record.kind != "group:job" or not str(notes).strip():
            raise ProjectError("Select a group run and record review/submission notes")
        return self.repository.group_save(
            "group:input:review:" + str(uuid4()),
            dict(
                operation="group_review_submission",
                dependencies={key: record.revision},
                input=record.payload["input"],
                result=record.payload.get("result", {}),
                validation=record.payload.get("validation", {}),
                review_notes=notes,
                review_decision="pending independent review; no acceptance",
            ),
            0,
            author,
        )

    def numerical_validation(self, author, cancelled=lambda: False, progress=lambda a, b: None):
        from geopy_lepro.application.groups.demo import published_comparator, synthetic_model

        if not self.repository.read_record("project").payload.get("synthetic"):
            raise ProjectError("Synthetic verification fixture only; no live approval")
        fixture = self.repository.group_benchmark_fixture()
        models = [synthetic_model(), published_comparator()]
        api = self.repository.validation_reviews()
        existing = [r for r in api.records("package") if r.payload["method_id"] == METHOD]
        if existing:
            raise ProjectError(
                "A group validation package already exists. Re-run its stored inputs "
                "through Validation & Reviews; changed builds require an impact "
                "assessment and a new package. Historical evidence is preserved."
            )
        # Persist independent expectations and their source BEFORE computing any actuals.
        original = self.repository.validation_result_evidence(fixture, author)
        benchmarks = [
            dict(
                c,
                inputs=models[0 if c["id"].startswith(("square", "eccentric")) else 1],
                generated_by_tested_implementation=False,
                source_evidence_id=original["attachment_id"],
            )
            for c in fixture["cases"]
        ]
        package = api.package(
            dict(
                method_id=METHOD,
                method_version="1",
                scope=(
                    "Synthetic numerical mechanics only; immediate elastic bored-pile "
                    "applicability NOT validated"
                ),
                exclusions=[
                    "Field validation",
                    "Resistance",
                    "Long-term settlement",
                    "Structural acceptance",
                ],
                equations=["w=FP=A d; A^T P=b"],
                references=[
                    "Elastic_Group_Interaction_v1.md",
                    "Poulos & Mattes1971 equations5–9 and AppendixC",
                ],
                adopted_standards=[
                    "None adopted; numerical verification, not standards compliance"
                ],
                validation_requirements=[
                    "Independent model/applicability assessment",
                    "Representative externally checked bored-pile group evidence",
                    "Source factor and isolated stiffness convergence/applicability review",
                ],
                benchmarks=benchmarks,
                evidence_ids=[original["attachment_id"]],
            ),
            author,
        )
        result = self.executor.execute(
            [("Analytical square", models[0]), ("Published mechanics comparator", models[1])],
            cancelled,
            progress,
        )
        source = result["cases"][0]["result"]
        published = result["cases"][1]["result"]
        if source["status"] != "converged" or published["status"] != "converged":
            raise ProjectError("Benchmark solver failure; package remains unverified")
        square = source["cases"][0]
        eccentric = next(
            c
            for c in source["cases"]
            if c["model"] == "Independent baseline" and c["action"] == "SYN eccentric"
        )
        pub = published["cases"][0]
        values = [
            square["cap_m"],
            square["piles"][0]["load_kN"],
            eccentric["theta_x_rad"],
            pub["cap_m"],
            pub["piles"][0]["load_kN"],
            pub["piles"][1]["load_kN"],
        ]
        actuals = {
            c["id"]: dict(value=v, unit=c["unit"])
            for c, v in zip(fixture["cases"], values, strict=True)
        }
        evidence = self.repository.validation_result_evidence(
            dict(actuals=actuals, response=result), author
        )
        run = api.benchmark_run(package.key, actuals, [evidence["attachment_id"]], author)
        api.review(package.key, dict(decision="pending", reviewer_name=None), author)
        return dict(
            package_key=package.key,
            run_key=run.key,
            status=api.status(package.key),
            actuals=actuals,
            warning="Synthetic mechanics verification is not engineering validation",
        )
