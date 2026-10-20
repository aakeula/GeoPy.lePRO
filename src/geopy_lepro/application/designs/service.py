"""Design orchestration with explicit project and numerical-executor ports."""

import copy
from collections.abc import Callable
from typing import Protocol
from uuid import uuid4

from geopy_lepro.application.projects.contracts import (
    OperationCancelled,
    ProjectError,
    ProjectSession,
    StaleRevision,
)
from geopy_lepro.application.validation.service import execution_gate
from geopy_lepro.engineering.foundationdesign_py.axial import (
    EQUATIONS,
    METHOD,
    REFERENCES,
    UNSUPPORTED,
    comparison_requests,
    validate_design,
)


class DesignExecutor(Protocol):
    def execute(
        self,
        candidates: list[tuple[str, dict]],
        cancelled: Callable[[], bool],
        progress: Callable[[int, int], None],
    ) -> dict: ...


class DesignService:
    def __init__(self, repository: ProjectSession, executor: DesignExecutor):
        self.repository, self.executor = repository, executor

    def inputs(self):
        return tuple(r for r in self.repository.list_records() if r.kind == "design:input")

    def context(self, payload):
        records = {r.key: r for r in self.repository.list_records()}
        model = records.get(payload.get("model_key"))
        water = records.get(payload.get("water_key"))
        if (
            not model
            or model.kind != "ground:model"
            or not water
            or water.kind != "ground:water"
            or water.payload.get("model_key") != model.key
        ):
            raise ProjectError("Choose a matching saved ground-model and groundwater scenario")
        dependencies = {
            **model.payload.get("dependencies", {}),
            **water.payload.get("dependencies", {}),
            model.key: model.revision,
            water.key: water.revision,
            "design_basis": records["design_basis"].revision,
        }
        pile_source = payload.get("design_pile_key")
        if pile_source:
            pile_record = records.get(pile_source)
            if not pile_record or pile_record.kind != "imported:design_piles":
                raise ProjectError(
                    "Pile source must be a design-pile record; surveyed coordinates are distinct"
                )
            dependencies[pile_source] = pile_record.revision
        request = {
            "design": copy.deepcopy(payload),
            "ground_model": model.payload,
            "water": water.payload,
            "verification_context": "synthetic"
            if records["project"].payload.get("synthetic")
            else "live",
            "review_state": "approved" if model.review == water.review == "approved" else "draft",
            "freshness": "current"
            if all(
                records.get(k) and records[k].revision == v and records[k].freshness == "current"
                for k, v in dependencies.items()
            )
            else "stale",
        }
        if not records["project"].payload.get("synthetic"):
            methods = ["bored-pile-axial-v1"]
            methods.extend(item.get("method", "") for item in payload.get("layer_methods", []))
            methods.append(payload.get("base", {}).get("method", ""))
            execution_gate(self.repository, list(dict.fromkeys(methods)))
            request["verification_context"] = "experimental_preliminary"
        return request, dependencies

    def save(self, key, payload, expected_revision, author):
        data = copy.deepcopy(payload)
        try:
            request, dependencies = self.context(data)
            findings = validate_design(request)
        except ProjectError as error:
            findings, dependencies = [str(error)], {}
        data.update(findings=findings, dependencies=dependencies)
        return self.repository.design_save(
            key or "design:input:" + str(uuid4()), data, expected_revision, author
        )

    def run(
        self,
        key,
        expected_revision,
        author,
        comparison=None,
        cancelled=lambda: False,
        progress=lambda done, total: None,
    ):
        execution_gate(self.repository, ["bored-pile-axial-v1"])
        record = self.repository.read_record(key)
        if not record or record.kind != "design:input" or record.revision != expected_revision:
            raise StaleRevision("Design form changed; reload and save before running")
        methods = ["bored-pile-axial-v1"]
        methods.extend(item.get("method", "") for item in record.payload.get("layer_methods", []))
        methods.append(record.payload.get("base", {}).get("method", ""))
        execution_gate(self.repository, list(dict.fromkeys(methods)))
        request, dependencies = self.context(record.payload)
        if not self.repository.read_record("project").payload.get("synthetic"):
            request["verification_context"] = "experimental_preliminary"
        dependencies[record.key] = record.revision
        details = {
            "operation": "pile_comparison" if comparison is not None else "pile_calculation",
            "input": request,
            "comparison": copy.deepcopy(comparison),
            "dependencies": dependencies,
            "source_input_id": record.record_id,
            "scenario": request["ground_model"]["name"] + " / " + request["water"]["name"],
            "label": "EXPERIMENTAL PRELIMINARY / Overall assessment incomplete",
            "method": METHOD,
            "references": REFERENCES,
            "unsupported_checks": UNSUPPORTED,
            "basis_snapshot": self.repository.read_record("design_basis").payload,
        }
        job = self.repository.design_begin(details, author)
        try:
            if record.freshness != "current":
                raise StaleRevision(
                    "Saved design is stale; explicitly reload/resave current source revisions"
                )
            if cancelled():
                raise OperationCancelled("Design cancelled before execution")
            candidates = comparison_requests(request, comparison)
            self.repository.design_running(job.key, job.revision, author)
            batch = self.executor.execute(candidates, cancelled, progress)
            if cancelled():
                raise OperationCancelled("Design cancelled before commit")
            all_valid = all(c["result"]["status"] == "succeeded" for c in batch["cases"])
            result = {
                "method": METHOD,
                "method_version": "1",
                "methods": list(
                    dict.fromkeys(
                        tuple(method)
                        for case in batch["cases"]
                        for method in case["result"]["methods"]
                    )
                ),
                "status": "succeeded" if all_valid else "incomplete",
                "overall_assessment": "incomplete",
                "formal_verification": "blocked",
                "serviceability": "Settlement assessment not implemented",
                "structural": "Structural assessment not implemented",
                "cases": batch["cases"],
                "worker": batch.get("worker", {}),
                "diagnostics": []
                if all_valid
                else ["One or more candidates incomplete; all candidate rows retained"],
                "equations": EQUATIONS[:],
                "references": REFERENCES[:],
                "unsupported_checks": UNSUPPORTED[:],
                "warnings": [
                    "SYNTHETIC numerical execution is not engineering acceptance",
                    "No formal code profile is enabled; overall assessment remains incomplete",
                ],
            }
            state = "succeeded" if all_valid else "failed"
        except OperationCancelled as error:
            state = "cancelled"
            result = {
                "status": state,
                "diagnostics": [str(error)],
                "cases": [],
                "overall_assessment": "incomplete",
            }
        except (RuntimeError, ValueError, ProjectError, OSError) as error:
            state = "failed"
            result = {
                "status": state,
                "diagnostics": [str(error)],
                "cases": [],
                "overall_assessment": "incomplete",
            }
        # Storage finalization is outside the calculation error handler. If it fails,
        # the durable running job remains recoverable and no result is fabricated.
        return self.repository.design_finish(job.key, result, state, author)
