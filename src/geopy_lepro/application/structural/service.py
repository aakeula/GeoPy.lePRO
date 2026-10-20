"""Explicit experimental section workflows and non-adopting standard profiles."""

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
from geopy_lepro.engineering.foundationdesign_py.structural.actions import convert
from geopy_lepro.engineering.foundationdesign_py.structural.sections import METHOD, validate


class StructuralRepository(ProjectSession, Protocol):
    def structural_save(self, key, payload, revision, author): ...
    def structural_begin(self, details, author): ...
    def structural_running(self, key, revision, author): ...
    def structural_finish(self, key, result, state, author): ...
    def structural_benchmark_fixture(self) -> dict: ...
    def validation_result_evidence(self, data: dict, author: str) -> dict: ...


class StructuralService:
    def __init__(self, repository: StructuralRepository, executor: DesignExecutor):
        self.repository, self.executor = repository, executor

    def require_formal_use(self):
        raise ProjectError(
            "Code-specific structural conclusions and cap checks unavailable: approved "
            "edition, Annex/project provisions, licensed clauses and independent review pending"
        )

    def save_basis(self, profile, author):
        value = copy.deepcopy(profile)
        for field in ("profile_id", "profile_version", "standards_family"):
            if not isinstance(value[field], str) or not value[field].strip():
                raise ProjectError("Versioned standard-family profile identity required")
        if value["status"] != "draft" or value["code_specific_verification"] != (
            "blocked pending approved basis"
        ):
            self.require_formal_use()
        for record in self.repository.list_records():
            if record.kind == "structural:basis":
                prior = record.payload["profile"]
                identity = ("profile_id", "profile_version")
                if all(prior[k] == value[k] for k in identity) and prior != value:
                    raise ProjectError(
                        "Changed edition/provisions require a separate profile version"
                    )
        # Append only: another edition/version is never the same profile record.
        return self.repository.structural_save(
            "structural:input:basis:" + str(uuid4()),
            dict(
                operation="structural_basis_draft",
                profile=value,
                warning="Recorded draft only; no adoption or verified code factors",
            ),
            0,
            author,
        )

    def source_axial(self, link):
        """Read a selected stored action, never infer member bending from cap moments."""
        record = self.repository.read_record(link["key"])
        if (
            not record
            or record.revision != link["revision"]
            or record.freshness != "current"
            or record.execution != "succeeded"
        ):
            raise ProjectError("Exact current successful source revision required")
        if record.kind == "group:job":
            for field in ("variant", "case"):
                if type(link[field]) is not int or link[field] < 0:
                    raise ProjectError("Nonnegative integer result selectors required")
            case = record.payload["result"]["cases"][link["variant"]]["result"]["cases"][
                link["case"]
            ]
            member = next(p for p in case["piles"] if p["uuid"] == link["pile_uuid"])
            if not case["supported"]:
                raise ProjectError("Unsupported group action cannot be adopted")
            return member["load_kN"]
        if record.kind == "settlement:job":
            for field in ("variant", "step"):
                if type(link[field]) is not int or link[field] < 0:
                    raise ProjectError("Nonnegative integer result selectors required")
            step = record.payload["result"]["cases"][link["variant"]]["result"]["steps"][
                link["step"]
            ]
            return step["load_kN"]
        raise ProjectError("Only selected 11A/11C axial result sources supported")

    def context(self, value):
        gate = execution_gate(self.repository, [METHOD])
        basis = value["basis"]
        if (
            basis["status"] != "draft"
            or basis["code_specific_verification"] != "blocked pending approved basis"
        ):
            self.require_formal_use()
        if value["assessment_kind"] not in {"design_section", "separate_as_built_section"}:
            raise ProjectError("Explicit design or separate as-built assessment required")
        deps = {}
        for link in value["source_links"]:
            record = self.repository.read_record(link["key"])
            if not record or record.revision != link["revision"] or record.freshness != "current":
                raise ProjectError("Linked source changed or unavailable")
            deps[record.key] = record.revision
            deps.update(record.payload.get("dependencies", {}))
            if link["role"] == "axial_action":
                expected = self.source_axial(link)
                action = next(a for a in value["actions"] if a["id"] == link["action_id"])
                component = next(c for c in action["components"] if c["id"] == link["component_id"])
                if abs(convert(component["N"], component["force_unit"], "force") - expected) > 1e-7:
                    raise ProjectError("Raw axial component must match selected stored head action")
            elif link["role"] not in {"geometry", "survey", "installation", "context"}:
                raise ProjectError("Unrecognized source-link role")
        original = value["original_analysis"]
        if value["assessment_kind"] == "separate_as_built_section":
            r = self.repository.read_record(original["key"])
            if not r or r.kind != "structural:job" or r.revision != original["revision"]:
                raise ProjectError(
                    "Separate as-built assessment must preserve an exact original run"
                )
            source_roles = [link["role"] for link in value["source_links"]]
            roles = set(source_roles)
            if not {"survey", "installation"} <= roles:
                raise ProjectError(
                    "As-built section requires surveyed and installed geometry evidence"
                )
            if any(source_roles.count(role) != 1 for role in ("survey", "installation")):
                raise ProjectError("Select exactly one survey and one installation source")
            if value.get("survey_axis_map") != "x_northing_y_easting_z_down":
                raise ProjectError("Explicit right-handed survey axis mapping required")
            reinforcement_source = value.get("reinforcement_source")
            if (
                not value["evidence_ids"]
                or not isinstance(reinforcement_source, str)
                or not reinforcement_source.strip()
            ):
                raise ProjectError("Actual reinforcement evidence and source required")
            actuals = {}
            for link in value["source_links"]:
                if link["role"] in {"survey", "installation"}:
                    actual = self.repository.read_record(link["key"])
                    expected_kind = {
                        "survey": "qa:survey",
                        "installation": "construction:installation",
                    }[link["role"]]
                    if actual.review != "approved" or actual.kind != expected_kind:
                        raise ProjectError("Approved actual geometry/survey records required")
                    actuals[link["role"]] = actual.payload
                    if link["role"] == "survey" and actual.payload.get("role") != "surveyed":
                        raise ProjectError(
                            "Actual surveyed coordinates must remain distinct from design"
                        )
                    if link["role"] == "installation":
                        geometry = actual.payload["actual"]
                        if (
                            convert(geometry["diameter"], geometry["unit"], "length")
                            != value["diameter_m"]
                        ):
                            raise ProjectError(
                                "Section diameter must match approved installed geometry"
                            )
            measured, installed = actuals["survey"], actuals["installation"]
            if (
                measured["pile_uuid"] != installed["pile_uuid"]
                or measured["pile_uuid"] != value["pile_uuid"]
            ):
                raise ProjectError("Actual sources must identify the same pile UUID")
            ref, old = value["section_reference"], r.payload["input"]["section_reference"]
            geometry = installed["actual"]
            if (
                measured["point_kind"] != "head"
                or measured.get("findings")
                or measured["vertical_datum"] != geometry["datum"]
                or ref["system"] != measured["crs"]
                or old["system"] != ref["system"]
            ):
                raise ProjectError(
                    "Compatible checked head survey, datum and section reference required"
                )
            for ordinate, field in (("x", "northing"), ("y", "easting")):
                if convert(ref[ordinate], ref["unit"], "length") != convert(
                    measured[field], measured["unit"], "length"
                ):
                    raise ProjectError(
                        "As-built centroid must match the selected measured head point"
                    )
            if convert(old["x"], old["unit"], "length") != convert(ref["x"], ref["unit"], "length"):
                raise ProjectError(
                    "Second-axis as-built offset requires unavailable biaxial analysis"
                )
            if convert(measured["level"], measured["unit"], "length") != convert(
                geometry["cutoff_level"], geometry["unit"], "length"
            ):
                raise ProjectError("Survey head and actual cutoff reference levels differ")
            if r.payload["input"].get("pile_uuid") != value["pile_uuid"]:
                raise ProjectError("Original analysis must identify the same pile UUID")
            reconciliation = value.get("as_built_geometry_reconciliation")
            if not isinstance(reconciliation, str) or not reconciliation.strip():
                raise ProjectError("Explicit actual geometry reconciliation and scope required")
            deps[r.key] = r.revision
        self.repository.validation_check_evidence(value["evidence_ids"])
        status = next(
            r for r in self.repository.validation_reviews().inventory() if r["method_id"] == METHOD
        )
        return deps, dict(
            execution_policy=gate,
            method_status=status,
            software_build=self.repository.validation_reviews().build_id,
        )

    def save(self, key, payload, revision, author):
        value = copy.deepcopy(payload)
        try:
            validate(value)
            dependencies, validation = self.context(value)
        except (KeyError, TypeError, ValueError, StopIteration, IndexError) as error:
            raise ProjectError(
                "Incomplete/invalid explicit section input: " + str(error)
            ) from error
        value.update(dependencies=dependencies, validation=validation)
        return self.repository.structural_save(
            key or "structural:input:" + str(uuid4()), value, revision, author
        )

    def run(
        self, key, author, cancelled=lambda: False, progress=lambda a, b: None, sensitivity=None
    ):
        source = self.repository.read_record(key)
        if not source or source.kind != "structural:input" or source.freshness != "current":
            raise ProjectError("Save a current complete section setup first")
        payload = source.payload
        dependencies, validation = self.context(payload)
        if (
            dependencies != payload["dependencies"]
            or validation["software_build"] != payload["validation"]["software_build"]
        ):
            raise ProjectError("Source/build changed: explicitly reassess, save and recalculate")
        dependencies[source.key] = source.revision
        cases = [("Original section", payload)]
        for variant in sensitivity or []:
            value = copy.deepcopy(variant["model"])
            validate(value)
            deps, _ = self.context(value)
            for key, rev in deps.items():
                if key in dependencies and dependencies[key] != rev:
                    raise ProjectError("Inconsistent sensitivity source revisions")
                dependencies[key] = rev
            cases.append((variant["label"], value))
        if not 1 <= len(cases) <= 5:
            raise ProjectError("At most four explicit sensitivity variants")
        details = dict(
            operation="structural_section_analysis",
            method=METHOD,
            dependencies=dependencies,
            input=payload,
            validation=validation,
            case_inputs=[dict(label=label, model=m) for label, m in cases],
        )
        job = self.repository.structural_begin(details, author)
        try:
            self.repository.structural_running(job.key, job.revision, author)
            result = self.executor.execute(cases, cancelled, progress)
            if cancelled():
                raise OperationCancelled("Section cancelled before commit")
            self.context(payload)
            state = (
                "succeeded"
                if all(c["result"]["status"] == "converged" for c in result["cases"])
                else "failed"
            )
            result.update(
                method=METHOD,
                method_version="1",
                overall_assessment="incomplete",
                engineering_acceptance="DISABLED; generic numerical mechanics only",
            )
        except OperationCancelled as error:
            result, state = dict(cases=[], diagnostics=[str(error)]), "cancelled"
        except Exception as error:
            result, state = dict(cases=[], diagnostics=[str(error)]), "failed"
        return self.repository.structural_finish(job.key, result, state, author)

    def request_review(self, key, notes, author):
        r = self.repository.read_record(key)
        if not r or r.kind != "structural:job" or not str(notes).strip():
            raise ProjectError("Select a section run and record review notes")
        return self.repository.structural_save(
            "structural:input:review:" + str(uuid4()),
            dict(
                operation="structural_review_submission",
                dependencies={key: r.revision},
                input=r.payload["input"],
                result=r.payload.get("result", {}),
                validation=r.payload["validation"],
                review_notes=notes,
                review_decision="pending; no independent acceptance",
            ),
            0,
            author,
        )

    def numerical_validation(self, author, cancelled=lambda: False, progress=lambda a, b: None):
        from geopy_lepro.application.structural.demo import synthetic_model
        from geopy_lepro.engineering.foundationdesign_py.structural.sections import response

        if not self.repository.read_record("project").payload.get("synthetic"):
            raise ProjectError("Synthetic numerical verification fixture only")
        fixture = self.repository.structural_benchmark_fixture()
        api = self.repository.validation_reviews()
        if any(r.payload["method_id"] == METHOD for r in api.records("package")):
            raise ProjectError(
                "Existing package preserved; use Validation & Reviews impact/rerun workflow"
            )
        original = self.repository.validation_result_evidence(fixture, author)
        cases = [
            dict(
                c,
                inputs=dict(model=synthetic_model(), strain_plane=c["strain_plane"]),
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
                    "Synthetic analytical numerical verification only; no structural "
                    "code validation"
                ),
                exclusions=[
                    "Code resistance",
                    "Member stability",
                    "Pile caps",
                    "Physical validation",
                ],
                equations=["epsilon=epsilon0+kappa*y; N=integral sigma dA; M=integral y*sigma dA"],
                references=["Structural_Sections_v1.md; independent circular-segment closed forms"],
                adopted_standards=["None adopted; intended EC2 edition/Annex pending"],
                validation_requirements=[
                    "Independent section/material applicability review",
                    "Published/external circular-section benchmark verification",
                    "Approved structural basis and scope-specific independent review",
                ],
                benchmarks=cases,
                evidence_ids=[original["attachment_id"]],
            ),
            author,
        )
        actuals = {}
        for i, c in enumerate(fixture["cases"]):
            if cancelled():
                raise OperationCancelled(
                    "Numerical verification cancelled; package remains unverified"
                )
            q = response(synthetic_model(), *c["strain_plane"])
            actuals[c["id"]] = dict(value=q[c["output"]], unit=c["unit"])
            progress(i + 1, len(cases))
        evidence = self.repository.validation_result_evidence(dict(actuals=actuals), author)
        run = api.benchmark_run(package.key, actuals, [evidence["attachment_id"]], author)
        api.review(package.key, dict(decision="pending", reviewer_name=None), author)
        return dict(
            package_key=package.key,
            run_key=run.key,
            actuals=actuals,
            status=api.status(package.key),
        )
