"""Evidence transitions enforced independently of widgets. All approvals are local attribution."""

import copy
from datetime import date
from typing import Protocol
from uuid import uuid4

from geopy_lepro.application.projects.contracts import DraftRecord, ProjectError, ProjectSession
from geopy_lepro.domain.validation import (
    EngineeringValidation as EV,
)
from geopy_lepro.domain.validation import (
    IndependentReview as IR,
)
from geopy_lepro.domain.validation import (
    SoftwareVerification as SV,
)
from geopy_lepro.domain.validation import (
    benchmark_passes,
)

from .catalogue import method_catalogue


class ValidationRepository(ProjectSession, Protocol):
    def validation_write(self, kind: str, payload: dict, author: str) -> DraftRecord: ...
    def validation_check_evidence(self, attachment_ids: list[str]) -> list[dict]: ...
    def validation_example_data(self, author: str) -> dict: ...
    def validation_result_evidence(self, data: dict, author: str) -> dict: ...


NOTICE = (
    "Typed local attribution is not an authenticated digital signature. "
    "File hashes establish integrity, not reviewer authenticity. "
    "Synthetic benchmarks verify numerical behaviour, not field validation."
)


def require(data, fields):
    for field in fields:
        if data.get(field) is None or not str(data[field]).strip() or data[field] == []:
            raise ProjectError("Required evidence field: " + field)


class ValidationService:
    def __init__(self, repository: ValidationRepository, build_id: str):
        self.repository, self.build_id = repository, build_id

    def records(self, kind=None):
        return tuple(
            r
            for r in sorted(self.repository.list_records(), key=lambda item: item.created_at)
            if r.kind.startswith("validation:") and (not kind or r.kind == "validation:" + kind)
        )

    def _write(self, kind, data, author):
        if not author.strip():
            raise ProjectError("Attributed local operator required")
        data = copy.deepcopy(data)
        if data.get("package_key"):
            package = self._package(data["package_key"]).payload
            data["method_basis"] = package
            for field in ("method_id", "method_version", "build_id", "scope"):
                data.setdefault(field, package[field])
        return self.repository.validation_write(kind, data, author)

    def _evidence(self, ids):
        if not isinstance(ids, list) or not ids:
            raise ProjectError("Managed evidence attachments required")
        return self.repository.validation_check_evidence(ids)

    def _package(self, key):
        record = self.repository.read_record(key)
        if not record or record.kind != "validation:package":
            raise ProjectError("Exact saved validation package required")
        return record

    def package(self, data, author):
        data = copy.deepcopy(data)
        if not isinstance(data.get("method_version"), str):
            raise ProjectError("Method version must be an explicit string")
        for field in ("exclusions", "equations", "references", "validation_requirements"):
            if (
                not isinstance(data.get(field), list)
                or not data[field]
                or any(not isinstance(value, str) or not value.strip() for value in data[field])
            ):
                raise ProjectError("Explicit nonempty text list required: " + field)
        if not isinstance(data.get("benchmarks"), list):
            raise ProjectError("Benchmark definitions must be a list")
        require(
            data,
            (
                "method_id",
                "method_version",
                "scope",
                "exclusions",
                "equations",
                "references",
                "adopted_standards",
                "benchmarks",
                "validation_requirements",
            ),
        )
        if (data["method_id"], data["method_version"]) not in {
            (m["method_id"], m["version"]) for m in method_catalogue()
        }:
            # A changed version can be documented but is not automatically executable.
            if not any(m["method_id"] == data["method_id"] for m in method_catalogue()):
                raise ProjectError("Unimplemented method; cannot register as an executable method")
        previous = [
            r for r in self.records("package") if r.payload["method_id"] == data["method_id"]
        ]
        if previous:
            impact = self.repository.read_record(data.get("impact_assessment_key", ""))
            if (
                not impact
                or impact.kind != "validation:impact"
                or impact.payload["previous_package"] != previous[-1].key
            ):
                raise ProjectError("Documented impact assessment against latest package required")
            if impact.payload["new_version"] != data["method_version"]:
                raise ProjectError("Impact assessment version mismatch")
        evidence = self._evidence(data.get("evidence_ids"))
        seen = set()
        for case in data["benchmarks"]:
            if not isinstance(case, dict) or not isinstance(case.get("inputs"), dict):
                raise ProjectError("Benchmark definition and inputs must be structured objects")
            require(
                case,
                (
                    "id",
                    "inputs",
                    "expected",
                    "unit",
                    "origin",
                    "source_reference",
                    "independence_explanation",
                    "source_evidence_id",
                ),
            )
            if case["id"] in seen:
                raise ProjectError("Duplicate benchmark identifier")
            seen.add(case["id"])
            if case["origin"] not in {
                "independent analytical derivation",
                "published benchmark",
                "external checked result",
            }:
                raise ProjectError("Expected results must have an independent origin")
            if case.get("generated_by_tested_implementation") is not False:
                raise ProjectError("Explicit independent expected-result declaration required")
            if case["source_evidence_id"] not in data["evidence_ids"]:
                raise ProjectError("Benchmark source evidence absent")
            try:
                benchmark_passes(
                    case["expected"],
                    case["expected"],
                    case["absolute_tolerance"],
                    case["relative_tolerance"],
                )
            except (ValueError, KeyError) as exc:
                raise ProjectError(str(exc)) from exc
        data.update(
            build_id=self.build_id, evidence=evidence, notice=NOTICE, package_id=str(uuid4())
        )
        return self._write("package", data, author)

    def benchmark_run(self, package_key, actuals, evidence_ids, author):
        package = self._package(package_key).payload
        if package["build_id"] != self.build_id:
            raise ProjectError(
                "Changed build requires impact assessment and a new validation package"
            )
        evidence = self._evidence(evidence_ids)
        cases = package["benchmarks"]
        if set(actuals) != {c["id"] for c in cases}:
            raise ProjectError("Every benchmark needs an actual result; no omitted or extra cases")
        results = []
        for case in cases:
            actual = actuals[case["id"]]
            if actual.get("unit") != case["unit"]:
                raise ProjectError("Benchmark units must match explicitly")
            try:
                passed = (
                    False
                    if actual.get("execution_error")
                    else benchmark_passes(
                        case["expected"],
                        actual["value"],
                        case["absolute_tolerance"],
                        case["relative_tolerance"],
                    )
                )
            except (ValueError, KeyError) as exc:
                raise ProjectError(str(exc)) from exc
            results.append(
                dict(
                    benchmark_id=case["id"],
                    expected=case["expected"],
                    actual=actual,
                    absolute_tolerance=case["absolute_tolerance"],
                    relative_tolerance=case["relative_tolerance"],
                    passed=passed,
                )
            )
        return self._write(
            "run",
            dict(
                package_key=package_key,
                build_id=self.build_id,
                software_verification=SV.PASSED if all(r["passed"] for r in results) else SV.FAILED,
                results=results,
                evidence=evidence,
                origin=(
                    "Recorded software results; source attachment required; "
                    "not independent approval"
                ),
            ),
            author,
        )

    def synthetic_example(self, author):
        if self.repository.read_record("project").payload.get("synthetic") is not True:
            raise ProjectError("Synthetic benchmark example requires a labelled synthetic project")
        return self.package(self.repository.validation_example_data(author), author)

    def run_spt_benchmarks(self, package_key, author):
        """Run SPT; other methods use attributed external numerical-run evidence."""
        from geopy_lepro.engineering.geoprobe_py.spt import correct_spt

        package = self._package(package_key).payload
        if (package["method_id"], package["method_version"]) != ("spt-explicit-v1", "1"):
            raise ProjectError(
                "Automatic runner supports explicit SPT v1 only; "
                "record external runs for other methods"
            )
        if package["build_id"] != self.build_id:
            raise ProjectError("Current build package required")
        actuals = {}
        results = {}
        for case in package["benchmarks"]:
            if case["unit"] != "blows/0.30m":
                raise ProjectError("Automatic SPT runner requires explicit blows/0.30m")
            result = correct_spt(copy.deepcopy(case["inputs"]))
            results[case["id"]] = result
            actual = dict(value=result["n60"], unit=case["unit"])
            if result["n60"] is None:
                actual["execution_error"] = result["diagnostics"] or ["Incomplete numerical inputs"]
            actuals[case["id"]] = actual
        attachment = self.repository.validation_result_evidence(
            dict(
                package_key=package_key,
                build_id=self.build_id,
                actuals=actuals,
                results=results,
                notice=(
                    "Actuals generated by tested implementation; expected values "
                    "remain in prior independent source"
                ),
            ),
            author,
        )
        return self.benchmark_run(package_key, actuals, [attachment["attachment_id"]], author)

    def assess(self, package_key, status, rationale, evidence_ids, author):
        self._package(package_key)
        status = EV(status)
        require(dict(rationale=rationale), ("rationale",))
        evidence = self._evidence(evidence_ids)
        if status == EV.VALIDATED:
            if self.status(package_key)["software_verification"] != SV.PASSED:
                raise ProjectError("Passing current software benchmark run required")
            raise ProjectError(
                "Validated scope is established only by an authorized accepted review"
            )
        return self._write(
            "assessment",
            dict(
                package_key=package_key,
                engineering_validation=status,
                rationale=rationale,
                evidence=evidence,
            ),
            author,
        )

    def authority(self, registrars, rationale, evidence_ids, author):
        if (
            not isinstance(registrars, list)
            or not registrars
            or any(not isinstance(n, str) or not n.strip() for n in registrars)
        ):
            raise ProjectError("Explicit local review registrars required")
        require(dict(rationale=rationale), ("rationale",))
        prior = self.records("authority")
        if prior and author not in prior[-1].payload["registrars"]:
            raise ProjectError("Only a configured local registrar may revise review authority")
        return self._write(
            "authority",
            dict(
                registrars=registrars,
                rationale=rationale,
                evidence=self._evidence(evidence_ids),
                notice=NOTICE,
            ),
            author,
        )

    def review(self, package_key, data, author):
        package = self._package(package_key).payload
        data = copy.deepcopy(data)
        decision = IR(data["decision"])
        if decision == IR.NOT_REQUESTED:
            raise ProjectError("Use a pending record to request review")
        if decision != IR.PENDING:
            require(
                data,
                (
                    "reviewer_name",
                    "organization",
                    "qualifications",
                    "registration",
                    "relationship",
                    "conflicts",
                    "independence_rationale",
                    "scope",
                    "build_id",
                    "findings",
                    "date",
                    "review_document_id",
                    "evidence_reviewed_ids",
                ),
            )
            date.fromisoformat(data["date"])
            for field in (
                "reviewer_name",
                "organization",
                "qualifications",
                "registration",
                "relationship",
                "conflicts",
                "independence_rationale",
                "scope",
                "build_id",
                "findings",
                "date",
            ):
                if not isinstance(data[field], str):
                    raise ProjectError("Review field must be text: " + field)
            if not isinstance(data.get("restrictions"), list) or any(
                not isinstance(value, str) or not value.strip() for value in data["restrictions"]
            ):
                raise ProjectError("Explicit restriction list required; use [] when none apply")
            if data["scope"] != package["scope"] or data["build_id"] != package["build_id"]:
                raise ProjectError("Review must match exact package scope and build")
            if not isinstance(data.get("unresolved_issues"), list):
                raise ProjectError("Explicit unresolved issue list required")
            data["evidence"] = self._evidence(
                list(dict.fromkeys([data["review_document_id"], *data["evidence_reviewed_ids"]]))
            )
            authority = self.records("authority")
            if not authority or author not in authority[-1].payload["registrars"]:
                raise ProjectError("Configured authorized local registrar required")
            data["authority_key"] = authority[-1].key
        if decision in {IR.ACCEPTED, IR.RESTRICTED}:
            status = self.status(package_key)
            if status["software_verification"] != SV.PASSED or package["build_id"] != self.build_id:
                raise ProjectError(
                    "Current passing verification required; "
                    "failed or changed builds cannot be approved"
                )
            if data["unresolved_issues"]:
                raise ProjectError(
                    "Unresolved issues prevent acceptance; record pending or rejected"
                )
            if decision == IR.RESTRICTED and not data.get("restrictions"):
                raise ProjectError("Accepted-with-restrictions requires visible restrictions")
            if decision == IR.ACCEPTED and data.get("restrictions"):
                raise ProjectError("Use accepted with restrictions when restrictions exist")
            if data.get("independent") is not True:
                raise ProjectError("Explicit independent-review declaration required")
            # Every configured requirement needs a genuine evidence attachment and disposition.
            dispositions = data.get("requirement_dispositions", {})
            for requirement in package["validation_requirements"]:
                item = dispositions.get(requirement, {})
                require(item, ("finding", "evidence_id"))
                if item["evidence_id"] not in data["evidence_reviewed_ids"]:
                    raise ProjectError(
                        "Required validation evidence was not reviewed: " + requirement
                    )
            required_ids = {e["attachment_id"] for e in package["evidence"]}
            run = self.repository.read_record(status["verification_run_key"])
            required_ids.update(e["attachment_id"] for e in run.payload["evidence"])
            if not required_ids.issubset(set(data["evidence_reviewed_ids"])):
                raise ProjectError("Review must cover package evidence and passing run evidence")
            data["verification_run_key"] = run.key
        data.update(
            package_key=package_key,
            method_id=package["method_id"],
            method_version=package["method_version"],
            notice=NOTICE,
        )
        data.setdefault("build_id", package["build_id"])
        data.setdefault("scope", package["scope"])
        return self._write("review", data, author)

    def impact(
        self, previous_package, new_version, changes, assessment, revalidation_required, author
    ):
        self._package(previous_package)
        require(
            dict(new_version=new_version, changes=changes, assessment=assessment),
            ("new_version", "changes", "assessment"),
        )
        if not isinstance(revalidation_required, bool):
            raise ProjectError("Explicit revalidation decision required")
        return self._write(
            "impact",
            dict(
                previous_package=previous_package,
                new_version=new_version,
                changes=changes,
                assessment=assessment,
                revalidation_required=revalidation_required,
                notice="Historical approvals do not apply to changed packages/builds",
            ),
            author,
        )

    def status(self, package_key):
        package = self._package(package_key).payload
        events = [r for r in self.records() if r.payload.get("package_key") == package_key]
        runs = [r for r in events if r.kind == "validation:run"]
        assessments = [r for r in events if r.kind == "validation:assessment"]
        reviews = [r for r in events if r.kind == "validation:review"]
        software = runs[-1].payload["software_verification"] if runs else SV.NOT_RUN
        review = reviews[-1].payload["decision"] if reviews else IR.NOT_REQUESTED
        accepted = review in {IR.ACCEPTED, IR.RESTRICTED}
        engineering = (
            assessments[-1].payload["engineering_validation"] if assessments else EV.NOT_ASSESSED
        )
        current = package["build_id"] == self.build_id
        latest_packages = [
            r for r in self.records("package") if r.payload["method_id"] == package["method_id"]
        ]
        latest = latest_packages[-1].key == package_key
        executable = any(
            (m["method_id"], m["version"]) == (package["method_id"], package["method_version"])
            for m in method_catalogue()
        )
        integrity = True
        try:
            evidence = list(package["evidence"])
            if runs:
                evidence.extend(runs[-1].payload["evidence"])
            if reviews:
                evidence.extend(reviews[-1].payload.get("evidence", []))
            self.repository.validation_check_evidence([e["attachment_id"] for e in evidence])
        except (ProjectError, OSError):
            integrity = False
        if accepted:
            matching_run = runs and reviews[-1].payload.get("verification_run_key") == runs[-1].key
            if (
                matching_run
                and software == SV.PASSED
                and current
                and not (assessments and assessments[-1].created_at > reviews[-1].created_at)
            ):
                engineering = EV.VALIDATED
            else:
                engineering = EV.UNRESOLVED
        missing = []
        if software != SV.PASSED:
            missing.append("Passing software benchmark evidence for this package/build")
        if not current:
            missing.append("Build changed: impact assessment and revalidation package required")
        if not latest:
            missing.append("Historical package superseded; approval does not transfer")
        if not executable:
            missing.append("Documented method version is not an executable implementation")
        if not integrity:
            missing.append("Managed evidence missing or integrity check failed")
        if not accepted:
            missing.append(
                "Authorized independent accepted review document and requirement dispositions"
            )
        if engineering != EV.VALIDATED:
            missing.extend(package["validation_requirements"])
        return dict(
            software_verification=software,
            engineering_validation=engineering,
            independent_review=review,
            restrictions=reviews[-1].payload.get("restrictions", []) if reviews else [],
            verification_run_key=runs[-1].key if runs else None,
            reviewed_use=accepted
            and engineering == EV.VALIDATED
            and software == SV.PASSED
            and current
            and latest
            and executable
            and integrity,
            outstanding_requirements=missing,
            scope=package["scope"],
            build_id=package["build_id"],
            notice=NOTICE,
        )

    def dossier(self, author):
        rows = [
            dict(package_key=r.key, package=r.payload, status=self.status(r.key))
            for r in self.records("package")
        ]
        return self._write(
            "dossier",
            dict(
                operation="validation_dossier",
                build_id=self.build_id,
                packages=rows,
                history=[
                    dict(
                        key=r.key,
                        kind=r.kind,
                        author=r.provenance,
                        timestamp=r.created_at,
                        payload=r.payload,
                    )
                    for r in self.records()
                    if r.kind != "validation:dossier"
                ],
                catalogue=method_catalogue(),
                inventory=self.inventory(),
                evidence=list(
                    {
                        e["attachment_id"]: e
                        for r in self.records()
                        for e in r.payload.get("evidence", [])
                    }.values()
                ),
                notice=NOTICE,
            ),
            author,
        )

    def inventory(self):
        rows = []
        for method in method_catalogue():
            packages = [
                r
                for r in self.records("package")
                if (r.payload["method_id"], r.payload["method_version"])
                == (method["method_id"], method["version"])
            ]
            rows.append(
                dict(
                    method,
                    package_key=packages[-1].key if packages else None,
                    status=self.status(packages[-1].key)
                    if packages
                    else dict(
                        software_verification=SV.NOT_RUN,
                        engineering_validation=EV.NOT_ASSESSED,
                        independent_review=IR.NOT_REQUESTED,
                        reviewed_use=False,
                        outstanding_requirements=[
                            "Version/build-specific validation package",
                            "Independent evidence and authorized review",
                        ],
                    ),
                )
            )
        return rows

    def preliminary_policy(self, method_ids, acknowledgement, author):
        known = {m["method_id"] for m in method_catalogue()}
        if not method_ids or not set(method_ids).issubset(known) or acknowledgement is not True:
            raise ProjectError(
                "Select implemented methods and explicitly acknowledge experimental use"
            )
        return self._write(
            "preliminary",
            dict(
                method_ids=list(method_ids),
                build_id=self.build_id,
                acknowledgement="EXPERIMENTAL PRELIMINARY; not engineering approval",
                notice=NOTICE,
            ),
            author,
        )

    def require_experimental(self, method_ids):
        """No numerical prerequisites are relaxed; failed verification blocks even synthetic use."""
        synthetic = self.repository.read_record("project").payload.get("synthetic") is True
        policies = self.records("preliminary")
        selected = policies[-1].payload if policies else {}
        for method_id in method_ids:
            method = next((m for m in method_catalogue() if m["method_id"] == method_id), None)
            if method is None:
                raise ProjectError("Unsupported method: " + method_id)
            packages = [r for r in self.records("package") if r.payload["method_id"] == method_id]
            status = self.status(packages[-1].key) if packages else None
            if status and status["software_verification"] == SV.FAILED:
                raise ProjectError("Failed software verification blocks execution: " + method_id)
            if packages and packages[-1].payload["method_version"] != method["version"]:
                raise ProjectError(
                    "Registered method version differs from executable implementation"
                )
            if status and any("integrity" in item for item in status["outstanding_requirements"]):
                raise ProjectError("Managed verification evidence integrity failed: " + method_id)
            if synthetic:
                continue
            if status and status["independent_review"] == IR.REJECTED:
                raise ProjectError(
                    "Rejected independent review blocks non-synthetic preliminary use"
                )
            if not (
                selected.get("build_id") == self.build_id
                and method_id in selected.get("method_ids", [])
            ):
                raise ProjectError(
                    "Engineering review/acceptance is separate; explicit preliminary-use "
                    "acknowledgement required in Validation & Reviews: " + method_id
                )
            if (
                not status
                or status["software_verification"] != SV.PASSED
                or status["build_id"] != self.build_id
            ):
                raise ProjectError(
                    "Current passing numerical evidence required for preliminary use: " + method_id
                )
            if packages[-1].payload["method_version"] != method["version"]:
                raise ProjectError(
                    "Registered method version differs from executable implementation"
                )
        return dict(
            mode="SYNTHETIC VERIFICATION" if synthetic else "EXPERIMENTAL PRELIMINARY",
            notice=(
                "Missing independent acceptance; "
                "no automatic serviceability or engineering approval"
            ),
        )


def execution_gate(repository, method_ids):
    return repository.validation_reviews().require_experimental(method_ids)
