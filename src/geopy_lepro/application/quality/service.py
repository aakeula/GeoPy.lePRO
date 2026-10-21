"""As-built and QA orchestration through typed persistence and file ports."""

import copy
from datetime import UTC, datetime
from pathlib import Path
from typing import Protocol
from uuid import uuid4

from geopy_lepro.application.projects.contracts import (
    OperationCancelled,
    ProjectError,
    ProjectSession,
)
from geopy_lepro.application.validation.service import execution_gate
from geopy_lepro.domain.quality import (
    CATEGORIES,
    DECISIONS,
    EVIDENCE_STATES,
    SURVEY_FIELDS,
    point_identity,
    survey_findings,
)
from geopy_lepro.engineering.pileqaqc_py.survey_deviations import normalized, reconcile


class SurveyFiles(Protocol):
    def read(self, path: Path, filename: str, cancelled, progress) -> dict: ...
    def template(self, destination: Path | None) -> Path | None: ...


class QualityService:
    def __init__(self, repository: ProjectSession, files: SurveyFiles):
        self.repository, self.files = repository, files

    def records(self, kind=None):
        return tuple(
            r
            for r in self.repository.list_records()
            if r.kind.startswith("qa:") and (kind is None or r.kind == "qa:" + kind)
        )

    def piles(self):
        result = {}
        candidates = {}
        for r in self.repository.list_records():
            if r.kind == "design:input":
                ref = self.repository.construction().pile_reference(r.key, r.revision)
                candidates.setdefault(ref["pile_uuid"], []).append(ref)
        for pile, options in candidates.items():
            selected = options[0]
            ambiguous = len(options) > 1
            basis_key = None
            choices = [
                r
                for r in self.records("basis")
                if r.payload.get("pile_uuid") == pile
                and r.review == "approved"
                and r.freshness == "current"
            ]
            if not choices and any(
                r.payload.get("pile_uuid") == pile for r in self.records("basis")
            ):
                ambiguous = True
            if choices:
                choice = choices[0]
                selected = self.repository.construction().pile_reference(
                    choice.payload["design_key"], choice.payload["design_revision"]
                )
                ambiguous = False
                basis_key = choice.key
            result[pile] = dict(
                selected,
                label=selected["planned"].get("id", pile),
                ambiguous_design=ambiguous,
                design_candidates=[r["design_key"] for r in options],
                basis_key=basis_key,
            )
        return result

    def _design_basis(self, pile):
        ref = self.piles().get(pile)
        if not ref or ref["ambiguous_design"]:
            raise ProjectError(
                "Explicit applicable-design basis required for competing design records"
            )
        return ref

    def _attachments(self, data):
        known = {a["attachment_id"] for a in self.repository.attachments()}
        if any(a not in known for a in data.get("attachment_ids", [])):
            raise ProjectError("Unknown original evidence attachment UUID")

    def save(self, kind, payload, author, key=None, revision=0):
        if kind not in {"basis", "survey", "profile", "requirements", "evidence", "issue"}:
            raise ProjectError("Unsupported editable QA record")
        data = copy.deepcopy(payload)
        known = self.piles()
        if kind in {"survey", "evidence"} and data.get("pile_uuid") not in known:
            raise ProjectError("Explicit existing persistent pile UUID required")
        deps = {}
        if kind == "basis":
            ref = self.repository.construction().pile_reference(
                data.get("design_key"), int(data.get("design_revision", 0))
            )
            if ref["pile_uuid"] != data.get("pile_uuid") or not data.get("source"):
                raise ProjectError(
                    "Basis requires a matching pile UUID, exact design revision and source"
                )
            if any(
                r.key != key and r.payload.get("pile_uuid") == data["pile_uuid"]
                for r in self.records("basis")
            ):
                raise ProjectError("Load and revise the existing applicable-design basis")
            deps[ref["design_key"]] = self.repository.read_record(ref["design_key"]).revision
        elif kind == "survey":
            ref = self._design_basis(data["pile_uuid"])
            data["design_reference"] = {
                k: ref[k] for k in ("design_key", "design_uuid", "design_revision")
            }
            deps[ref["design_key"]] = self.repository.read_record(ref["design_key"]).revision
            if ref.get("basis_key"):
                deps[ref["basis_key"]] = self.repository.read_record(ref["basis_key"]).revision
            data["findings"] = survey_findings(data)
            if data.get("coordinate_type") != "projected_cartesian":
                data["findings"].append("Explicit projected Cartesian coordinate type required")
            # Revisions preserve old original files and row lineage in immutable history.
            old = self.repository.read_record(key) if key else None
            if old and any(
                data.get(k) != old.payload.get(k) for k in ("pile_uuid", "role", "point_id")
            ):
                raise ProjectError(
                    "Point identity/role/pile are immutable; create a distinct point"
                )
            for row in self.records("survey"):
                if row.key != key and point_identity(row.payload) == point_identity(data):
                    raise ProjectError(
                        "Duplicate point ID/role: revise explicitly, never overwrite silently"
                    )
            data.setdefault("lineage", dict(source="manual entry", original=copy.deepcopy(payload)))
        elif kind == "profile":
            prior = self.repository.read_record(key) if key else None
            if prior and data.get("version") == prior.payload.get("version"):
                raise ProjectError("Changed tolerance profiles require a new visible version label")
            if not data.get("source") or not data.get("applicability") or not data.get("version"):
                raise ProjectError(
                    "Tolerance source, applicability and identifiable version required"
                )
            from geopy_lepro.domain.static_tests import finite

            if not data.get("limits") or any(
                k not in {"radial_m", "absolute_level_m", "inclination_ratio"} or finite(v) < 0
                for k, v in data["limits"].items()
            ):
                raise ProjectError(
                    "Explicit supported nonnegative limits required (m or dimensionless ratio)"
                )
        elif kind == "requirements":
            if (
                not data.get("source")
                or not data.get("version")
                or not data.get("closure_authorities")
            ):
                raise ProjectError(
                    "Requirements source/version and named local closure authorities required"
                )
            for rule in data.get("rules", []):
                if (
                    rule.get("category") not in CATEGORIES
                    or rule.get("minimum_state") not in {"reviewed", "accepted"}
                    or not rule.get("source")
                ):
                    raise ProjectError(
                        "Explicit evidence category, minimum state and source required"
                    )
            if not data.get("rules"):
                raise ProjectError("Configure evidence requirements explicitly")
        elif kind == "evidence":
            if (
                data.get("category") not in CATEGORIES
                or data.get("evidence_state") not in EVIDENCE_STATES
            ):
                raise ProjectError("Explicit evidence category and status required")
            if not data.get("description") or not data.get("source"):
                raise ProjectError("Evidence description and source required")
            if data["evidence_state"] in {"reviewed", "accepted"} and not data.get(
                "attachment_ids"
            ):
                raise ProjectError(
                    "Reviewed/accepted external evidence requires original attachment"
                )
            ref = self._design_basis(data["pile_uuid"])
            data["design_reference"] = {
                k: ref[k] for k in ("design_key", "design_uuid", "design_revision")
            }
            deps[ref["design_key"]] = self.repository.read_record(ref["design_key"]).revision
            if ref.get("basis_key"):
                deps[ref["basis_key"]] = self.repository.read_record(ref["basis_key"]).revision
            data["findings"] = [
                "Missing external evidence " + f
                for f in ("attribution", "report_revision")
                if not data.get(f)
            ]
            data["engine_verification"] = (
                "External attributed evidence only; no unimplemented engine verification"
            )
            for ref in data.get("record_references", []):
                record = self.repository.record_revision(ref["key"], int(ref["revision"]))
                if not record:
                    raise ProjectError("Evidence reference revision is unavailable")
                deps[record.key] = self.repository.read_record(record.key).revision
        elif kind == "issue":
            for field in ("description", "classification", "responsible_person", "source"):
                if not data.get(field):
                    raise ProjectError("Missing issue " + field)
            if not data.get("affected_piles") or any(
                p not in known for p in data["affected_piles"]
            ):
                raise ProjectError("Affected existing pile UUIDs required")
            if key:
                raise ProjectError("Use the issue decision/reopen workflow to revise an issue")
            for reference in data.get("affected_records", []):
                original = self.repository.record_revision(
                    reference["key"], int(reference["revision"])
                )
                if not original:
                    raise ProjectError("Affected record revision is unavailable")
                deps[original.key] = self.repository.read_record(original.key).revision
            data.update(
                issue_state="open",
                history=[],
                engineering_disposition="pending",
                attachment_ids=data.get("attachment_ids", []),
            )
        self._attachments(data)
        if key:
            old = self.repository.read_record(key)
            data["attachment_ids"] = list(
                dict.fromkeys(
                    old.payload.get("attachment_ids", []) + data.get("attachment_ids", [])
                )
            )
        data["dependencies"] = deps
        return self.repository.qa_write(
            [(key or "qa:" + kind + ":" + str(uuid4()), kind, data, revision)], author
        )[0]

    def review(self, key, revision, target, author, reason):
        return self.repository.qa_review(key, revision, target, author, reason)

    def issue_decision(
        self,
        key,
        revision,
        action,
        author,
        reason,
        requirements_key,
        decision=None,
        evidence_ids=(),
        replacement_pile_uuid=None,
        responsible_person=None,
    ):
        issue = self.repository.read_record(key)
        policy = self.repository.read_record(requirements_key)
        if (
            not issue
            or issue.kind != "qa:issue"
            or issue.revision != revision
            or not reason.strip()
        ):
            raise ProjectError("Reload issue and supply an explicit decision reason")
        if (
            not policy
            or policy.kind != "qa:requirements"
            or policy.review != "approved"
            or policy.freshness != "current"
        ):
            raise ProjectError("Current locally approved closure-authority requirements required")
        data = issue.payload
        if action not in {"assign", "propose", "review", "close", "reopen"}:
            raise ProjectError("Unsupported issue transition")
        if action == "reopen":
            if data["issue_state"] != "closed":
                raise ProjectError("Only a closed issue can be explicitly reopened")
            data["issue_state"] = "open"
        elif data["issue_state"] == "closed":
            raise ProjectError("Reopen the issue before a new decision")
        elif action == "assign":
            if not responsible_person or not responsible_person.strip():
                raise ProjectError("Explicit accountable responsible person required")
            data["responsible_person"] = responsible_person
        elif action == "propose":
            if decision not in DECISIONS:
                raise ProjectError("Choose an explicit disposition; no remedy is automatic")
            data.update(proposed_action=decision, proposed_by=author, issue_state="proposed")
        elif action == "review":
            if data["issue_state"] != "proposed" or data.get("proposed_by") == author:
                raise ProjectError("A different named local reviewer must review a proposal")
            data.update(issue_state="reviewed", reviewed_by=author)
        else:
            if (
                data["issue_state"] != "reviewed"
                or author not in policy.payload["closure_authorities"]
            ):
                raise ProjectError(
                    "Reviewed disposition and configured named local closure authority required"
                )
            if not evidence_ids:
                raise ProjectError("Supporting original closure evidence required")
            if data.get("proposed_action") == "replacement":
                if (
                    replacement_pile_uuid not in self.piles()
                    or replacement_pile_uuid in data["affected_piles"]
                ):
                    raise ProjectError("Replacement must link a distinct existing pile UUID")
                data["replacement_pile_uuid"] = replacement_pile_uuid
            data.update(
                issue_state="closed",
                engineering_disposition=data["proposed_action"],
                closed_by=author,
            )
        data["attachment_ids"] = list(
            dict.fromkeys(data.get("attachment_ids", []) + list(evidence_ids))
        )
        self._attachments(data)
        data.setdefault("history", []).append(
            dict(
                timestamp=datetime.now(UTC).isoformat(),
                action=action,
                author=author,
                reason=reason,
                decision=decision,
                evidence_ids=list(evidence_ids),
                requirements_revision=policy.revision,
            )
        )
        dependencies = data.get("dependencies", {}).copy()
        if action == "reopen":
            data.setdefault("basis_history", []).append(copy.deepcopy(dependencies))
            dependencies = {
                k: self.repository.read_record(k).revision
                for k in dependencies
                if self.repository.read_record(k)
            }
        dependencies[policy.key] = policy.revision
        data.update(revision_reason=reason, dependencies=dependencies)
        return self.repository.qa_write([(key, "issue", data, revision)], author)[0]

    def start_import(self, path, author, cancelled=lambda: False, progress=lambda *a: None):
        data = dict(
            filename=Path(path).name,
            state="started",
            attachment_ids=[],
            template_version="survey-qa-1",
        )
        attempt = self.repository.qa_write(
            [("qa:import:" + str(uuid4()), "import", data, 0)], author
        )[0]
        try:
            attachment = self.repository.add_attachment(Path(path), author, cancelled)
            data.update(
                attachment_ids=[attachment["attachment_id"]], source_sha256=attachment["sha256"]
            )
            data["tables"] = self.files.read(
                self.repository.attachment_path(attachment["attachment_id"]),
                Path(path).name,
                cancelled,
                progress,
            )
            data["state"] = "loaded"
        except Exception as error:
            data.update(state="cancelled" if cancelled() else "failed", findings=[str(error)])
        return self.repository.qa_write([(attempt.key, "import", data, attempt.revision)], author)[
            0
        ]

    def validate_import(self, key, sheet, config, author):
        attempt = self.repository.read_record(key)
        data = attempt.payload
        if data.get("state") == "committed":
            raise ProjectError("Committed batches cannot be reused")
        if (
            not config.get("units_confirmed")
            or not config.get("references_confirmed")
            or config.get("decimal") not in {"dot", "comma"}
        ):
            raise ProjectError(
                "Explicit decimal, units and coordinate references confirmation required"
            )
        if "synthetic" in sheet.casefold() and (
            not config.get("synthetic_confirmed")
            or not self.repository.read_record("project").payload.get("synthetic")
        ):
            raise ProjectError("Synthetic sheet requires explicit consent in synthetic project")
        table = data.get("tables", {}).get(sheet)
        if not table:
            raise ProjectError("Select a source sheet")
        known = self.piles()
        rows = []
        details = []
        findings = []
        identities = set()
        existing = {point_identity(r.payload) for r in self.records("survey")}
        for row in table.get("rows", []):
            raw = row["values"]
            number = str(row["row"])
            decision = config.get("decisions", {}).get(number, {})
            entry = dict(row=row["row"], original=raw, decision=decision)
            details.append(entry)
            if decision.get("action") == "exclude":
                if not str(decision.get("reason", "")).strip():
                    findings.append("Row " + number + ": exclusion reason required")
                entry["excluded"] = True
                continue
            mapped = {k: raw.get(config.get("mapping", {}).get(k, ""), "") for k in SURVEY_FIELDS}
            mapped["coordinate_type"] = config.get("coordinate_type")
            mapped["pile_uuid"] = config.get("matches", {}).get(str(mapped["pile_id"]))
            errors = list(row.get("errors", []))
            if mapped["pile_uuid"] not in known:
                errors.append("Explicit point-to-persistent-pile matching required")
            if config["decimal"] == "comma":
                for field in ("easting", "northing", "level", "uncertainty"):
                    text = str(mapped[field])
                    if "." in text and "," in text:
                        errors.append("Mixed ambiguous decimal separators")
                    mapped[field] = text.replace(",", ".")
            errors.extend(survey_findings(mapped))
            if mapped["pile_uuid"] in known and known[mapped["pile_uuid"]]["ambiguous_design"]:
                errors.append("Competing designs require a locally approved explicit QA basis")
            identity = point_identity(mapped)
            if identity in identities or identity in existing:
                errors.append(
                    "Duplicate point ID/role; explicitly exclude or revise existing "
                    "point outside import"
                )
            identities.add(identity)
            if mapped["coordinate_type"] != "projected_cartesian":
                errors.append("Projected Cartesian type required")
            entry.update(mapped=mapped, normalized=None, findings=errors, excluded=False)
            if not errors:
                entry["normalized"] = normalized(mapped)
            findings.extend("Row " + number + ": " + e for e in errors)
            mapped["lineage"] = dict(
                batch_id=attempt.record_id,
                filename=data["filename"],
                sha256=data.get("source_sha256"),
                sheet=sheet,
                row=row["row"],
                original=raw,
            )
            mapped["attachment_ids"] = data["attachment_ids"]
            if mapped["pile_uuid"] in known:
                ref = known[mapped["pile_uuid"]]
                mapped["design_reference"] = {
                    k: ref[k] for k in ("design_key", "design_uuid", "design_revision")
                }
                mapped["dependencies"] = {
                    ref["design_key"]: self.repository.read_record(ref["design_key"]).revision
                }
                if ref.get("basis_key"):
                    mapped["dependencies"][ref["basis_key"]] = self.repository.read_record(
                        ref["basis_key"]
                    ).revision
            rows.append(mapped)
        if table.get("error"):
            findings.append(table["error"])
        if not rows:
            findings.append("No included rows")
        data.update(
            state="validated",
            sheet=sheet,
            configuration=copy.deepcopy(config),
            rows=rows,
            source_rows=details,
            findings=findings,
            ready=not findings,
            mapping_version="qa-survey-mapping-1",
            template_version=table.get("template_version", "external/unidentified"),
        )
        return self.repository.qa_write([(key, "import", data, attempt.revision)], author)[0]

    def manual(self, rows, author):
        batch_id = str(uuid4())
        findings = []
        details = []
        included = []
        seen = set()
        known = self.piles()
        existing = {point_identity(r.payload) for r in self.records("survey")}
        for number, original in enumerate(rows, 1):
            row = copy.deepcopy(original)
            errors = survey_findings(row)
            if row.get("pile_uuid") not in known:
                errors.append("Explicit existing pile UUID required")
            elif known[row["pile_uuid"]]["ambiguous_design"]:
                errors.append("Competing designs require a locally approved explicit QA basis")
            identity = point_identity(row)
            if identity in seen or identity in existing:
                errors.append("Duplicate point ID/role; explicitly revise existing survey")
            seen.add(identity)
            if row.get("coordinate_type") != "projected_cartesian":
                errors.append("Explicit projected Cartesian coordinate type required")
            details.append(
                dict(
                    row=number,
                    original=original,
                    mapped=row,
                    normalized=normalized(row) if not errors else None,
                    findings=errors,
                    excluded=False,
                )
            )
            findings.extend("Row " + str(number) + ": " + e for e in errors)
            row["lineage"] = dict(
                batch_id=batch_id, source="manual entry", row=number, original=original
            )
            if row.get("pile_uuid") in known:
                ref = known[row["pile_uuid"]]
                row["design_reference"] = {
                    k: ref[k] for k in ("design_key", "design_uuid", "design_revision")
                }
                row["dependencies"] = {
                    ref["design_key"]: self.repository.read_record(ref["design_key"]).revision
                }
                if ref.get("basis_key"):
                    row["dependencies"][ref["basis_key"]] = self.repository.read_record(
                        ref["basis_key"]
                    ).revision
            included.append(row)
        if not rows:
            findings.append("No entered rows")
        data = dict(
            filename="Manual survey entry",
            state="validated",
            rows=included,
            source_rows=details,
            findings=findings,
            ready=not findings,
            template_version="survey-qa-1",
            attachment_ids=[],
        )
        return self.repository.qa_write([("qa:import:" + batch_id, "import", data, 0)], author)[0]

    def commit_import(self, key, author, cancelled=lambda: False):
        attempt = self.repository.read_record(key)
        if (
            not attempt
            or attempt.payload.get("state") != "validated"
            or not attempt.payload.get("ready")
        ):
            raise ProjectError("Validate and explicitly resolve every row before confirmation")
        entries = []
        for row in attempt.payload["rows"]:
            entries.append(("qa:survey:" + str(uuid4()), "survey", row, 0))
        data = dict(attempt.payload, state="committed")
        entries.append((attempt.key, "import", data, attempt.revision))
        try:
            return self.repository.qa_write(entries, author, cancelled)
        except OperationCancelled:
            self.cancel_import(key, author)
            raise

    def cancel_import(self, key, author):
        record = self.repository.read_record(key)
        if record and record.payload.get("state") != "committed":
            return self.repository.qa_write(
                [(key, "import", dict(record.payload, state="cancelled"), record.revision)], author
            )[0]

    def compare(
        self,
        design_key,
        measured_key,
        profile_key,
        author,
        shaft_keys=(),
        inclination_source="",
        inclination_confirmed=False,
        cancelled=lambda: False,
    ):
        records = [self.repository.read_record(k) for k in (design_key, measured_key, profile_key)]
        design, measured, profile = records
        if not design or not measured or design.kind != "qa:survey" or measured.kind != "qa:survey":
            raise ProjectError("Select explicit saved design and measured survey points")
        basis = self._design_basis(design.payload["pile_uuid"])
        for point in (design, measured):
            reference = point.payload.get("design_reference", {})
            if any(reference.get(k) != basis[k] for k in ("design_key", "design_revision")):
                raise ProjectError(
                    "Point basis differs from applicable design; explicitly revise/relink originals"
                )
        if any(r.freshness != "current" for r in records if r):
            raise ProjectError(
                "Selected source is stale; explicitly review/revise current references"
            )
        if shaft_keys and len(shaft_keys) != 2:
            raise ProjectError("Select exactly two suitable shaft-centre points")
        pair = [self.repository.read_record(k) for k in shaft_keys]
        if any(not r or r.kind != "qa:survey" or r.freshness != "current" for r in pair):
            raise ProjectError("Select current shaft survey records")
        gate = execution_gate(self.repository, ["cartesian-as-built-v1"])
        request = dict(
            synthetic=self.repository.read_record("project").payload.get("synthetic") is True,
            experimental_preliminary=gate["mode"] == "EXPERIMENTAL PRELIMINARY",
            design=design.payload,
            measured=measured.payload,
            design_review=design.review,
            profile=profile.payload if profile else None,
            profile_review=profile.review if profile else None,
            shaft_pair=[r.payload for r in pair],
            inclination_source=inclination_source,
            inclination_confirmed=inclination_confirmed,
        )
        result = reconcile(request)
        deps = {r.key: r.revision for r in records + pair if r}
        entries = []
        if result.get("tolerance_outcome") == "review_required":
            issue = dict(
                affected_piles=[design.payload["pile_uuid"]],
                classification="survey_review",
                description="Survey tolerance exceedance/uncertainty/missing inclination "
                "requires engineering review",
                source="As-built reconciliation",
                responsible_person="Unassigned — assign accountable reviewer",
                issue_state="open",
                history=[],
                engineering_disposition="pending",
                dependencies=deps,
            )
            entries.append(("qa:issue:" + str(uuid4()), "issue", issue, 0))
        data = dict(
            operation="survey_deviation_check",
            pile_uuid=design.payload["pile_uuid"],
            input=request,
            result=result,
            execution="succeeded" if result.get("status") == "measured" else "failed",
            dependencies=deps,
            attachment_ids=list(
                dict.fromkeys(
                    design.payload.get("attachment_ids", [])
                    + measured.payload.get("attachment_ids", [])
                )
            ),
        )
        entries.append(("qa:run:" + str(uuid4()), "run", data, 0))
        try:
            return self.repository.qa_write(entries, author, cancelled)[-1]
        except OperationCancelled:
            data.update(
                execution="cancelled",
                result=dict(
                    status="cancelled",
                    measurements={},
                    warnings=["Cancelled; no successful numerical result committed"],
                ),
            )
            return self.repository.qa_write([("qa:run:" + str(uuid4()), "run", data, 0)], author)[0]

    def evidence_register(self, pile_uuid, requirements_key=None):
        if pile_uuid not in self.piles():
            raise ProjectError("Unknown pile UUID")
        records = self.repository.list_records()
        related = [
            r
            for r in records
            if r.payload.get("pile_uuid") == pile_uuid
            or r.payload.get("replacement_pile_uuid") == pile_uuid
            or pile_uuid in r.payload.get("affected_piles", [])
            or any(a.get("pile_uuid") == pile_uuid for a in r.payload.get("allocations", []))
        ]
        design_ref = self.piles()[pile_uuid]
        design = self.repository.record_revision(
            design_ref["design_key"], design_ref["design_revision"]
        )
        if design and all(r.key != design.key for r in related):
            related.append(design)
        category_by_kind = {
            "design:input": "design",
            "construction:installation": "installation",
            "construction:reconciliation": "concrete",
            "static:run": "static_test",
            "static:setup": "static_test_setup",
            "qa:survey": "survey",
        }
        evidence = []
        issues = []
        for r in related:
            if r.kind in {"qa:issue", "construction:issue"}:
                state = r.payload.get("issue_state", r.payload.get("issue_status", "open"))
                issues.append(
                    dict(
                        key=r.key,
                        uuid=r.record_id,
                        revision=r.revision,
                        state=state,
                        review=r.review,
                        freshness=r.freshness,
                        payload=r.payload,
                    )
                )
                continue
            if r.kind in {"qa:dossier", "qa:run", "qa:import"}:
                continue
            category = r.payload.get("category", category_by_kind.get(r.kind))
            if r.kind == "qa:survey" and r.payload.get("role") != "surveyed":
                category = "design_position"
            if r.kind == "construction:evidence":
                category = (
                    "material"
                    if r.payload.get("evidence_kind") in {"strength_certificate", "concrete_sample"}
                    else "inspection"
                )
            if not category:
                continue
            state = r.payload.get("evidence_state", r.payload.get("evidence_status", "pending"))
            findings = r.payload.get("findings", [])
            if (
                r.freshness != "current"
                or findings
                or r.execution in {"failed", "cancelled", "queued", "running"}
            ):
                state = "incomplete"
            elif r.kind == "static:run":
                result = r.payload.get("result", {})
                if any(
                    m.get("outcome")
                    in {"inconclusive", "insufficient_data", "criterion_not_reached"}
                    for m in result.get("interpretations", [])
                ):
                    state = "inconclusive"
                elif result.get("execution_completeness") != "complete_observations":
                    state = "incomplete"
                else:
                    state = "reviewed" if r.review == "approved" else "pending"
            elif state in {"reviewed", "accepted"} and r.review != "approved":
                state = "pending"
            elif r.review == "approved" and state == "pending":
                state = "reviewed"
            evidence.append(
                dict(
                    category=category,
                    state=state,
                    key=r.key,
                    uuid=r.record_id,
                    revision=r.revision,
                    review=r.review,
                    freshness=r.freshness,
                    updated_at=r.updated_at,
                    payload=r.payload,
                )
            )
        for item in evidence:
            payload = item["payload"]
            item["source_dependencies"] = [
                dict(
                    key=k,
                    revision=v,
                    current_revision=(
                        self.repository.read_record(k).revision
                        if self.repository.read_record(k)
                        else None
                    ),
                )
                for k, v in payload.get("dependencies", {}).items()
            ]
        policy = self.repository.read_record(requirements_key or "")
        missing = []
        if (
            not policy
            or policy.kind != "qa:requirements"
            or policy.review != "approved"
            or policy.freshness != "current"
        ):
            missing.append("Missing current locally approved project evidence requirements")
        else:
            for rule in policy.payload["rules"]:
                allowed = (
                    {"accepted"}
                    if rule["minimum_state"] == "accepted"
                    else {"reviewed", "accepted"}
                )
                if not any(
                    e["category"] == rule["category"] and e["state"] in allowed for e in evidence
                ):
                    missing.append(
                        rule["category"]
                        + ": requires "
                        + rule["minimum_state"]
                        + " — "
                        + rule["source"]
                    )
        if design_ref.get("ambiguous_design"):
            missing.append(
                "Competing applicable designs are unresolved; approve an explicit QA basis"
            )
        current_checks = [
            r
            for r in self.records("run")
            if r.payload.get("pile_uuid") == pile_uuid
            and r.freshness == "current"
            and r.payload.get("result", {}).get("status") == "measured"
            and r.payload.get("result", {}).get("checks")
            and not r.payload.get("result", {}).get("findings")
        ]
        if not current_checks:
            missing.append("No current compatible survey reconciliation with configured tolerances")
        if any(
            any(
                c.get("outcome") == "exceeds_review_required"
                for c in r.payload["result"].get("checks", [])
            )
            for r in current_checks
        ) and not any(
            e["category"] == "structural_review" and e["state"] in {"reviewed", "accepted"}
            for e in evidence
        ):
            missing.append(
                "External checked structural/group/cap review required for positional exceedance"
            )
        open_issues = [i for i in issues if i["state"] != "closed" or i["freshness"] != "current"]
        timeline = []
        for item in evidence + issues:
            for revision in range(1, item["revision"] + 1):
                original = self.repository.record_revision(item["key"], revision)
                if original:
                    timeline.append(
                        dict(
                            key=original.key,
                            uuid=original.record_id,
                            revision=revision,
                            date=original.updated_at,
                            review=original.review,
                            provenance=original.provenance,
                            state=original.payload.get(
                                "issue_state", original.payload.get("evidence_state", "recorded")
                            ),
                        )
                    )
        return dict(
            pile_uuid=pile_uuid,
            label=design_ref["label"],
            design_reference=design_ref,
            evidence=evidence,
            issues=issues,
            open_issues=open_issues,
            missing_evidence=missing,
            readiness="incomplete" if missing or open_issues else "ready_for_accountable_review",
            engineering_disposition="Not certified; accountable engineering review required",
            unsupported_checks=[
                "Dynamic testing unavailable; experimental PIT requires separate specialist review",
                "Formal structural/cap acceptance unavailable; external "
                "checked review required",
                "Head-only survey provides no shaft inclination",
            ],
            timeline=sorted(timeline, key=lambda x: x["date"]),
        )

    def dossier(self, pile_uuid, requirements_key, author, cancelled=lambda: False):
        summary = self.evidence_register(pile_uuid, requirements_key)
        # Capture sources; new-record additions also invalidate summaries in storage.
        deps = {
            r.key: r.revision
            for r in self.repository.list_records()
            if not r.kind.startswith(("qa:dossier", "qa:run", "qa:import"))
        }
        deviations = [
            dict(uuid=r.record_id, revision=r.revision, freshness=r.freshness, payload=r.payload)
            for r in self.records("run")
            if r.payload.get("pile_uuid") == pile_uuid
        ]
        data = dict(
            operation="draft_completion_dossier",
            pile_uuid=pile_uuid,
            result=dict(
                summary,
                deviations=deviations,
                tolerance_profiles=[
                    dict(
                        key=r.key,
                        revision=r.revision,
                        version=r.payload.get("version"),
                        source=r.payload.get("source"),
                        review=r.review,
                        freshness=r.freshness,
                    )
                    for r in self.records("profile")
                ],
            ),
            dependencies=deps,
            attachment_ids=list(
                dict.fromkeys(
                    a for e in summary["evidence"] for a in e["payload"].get("attachment_ids", [])
                )
            ),
        )
        return self.repository.qa_write(
            [("qa:dossier:" + str(uuid4()), "dossier", data, 0)], author, cancelled
        )[0]
