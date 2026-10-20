"""Construction capture and snapshot orchestration; no database or file operations."""

import copy
from datetime import date
from uuid import uuid4

from geopy_lepro.application.projects.contracts import ProjectError, ProjectSession
from geopy_lepro.application.validation.service import execution_gate
from geopy_lepro.domain.construction import (
    EVIDENCE_KINDS,
    PILE_ROLES,
    installation_findings,
    ticket_ledger,
    timestamp,
)
from geopy_lepro.engineering.pilebuild_py.concrete_reconciliation import reconcile


class ConstructionService:
    def __init__(self, repository: ProjectSession):
        self.repository = repository

    def records(self, kind=None):
        return tuple(
            r
            for r in self.repository.list_records()
            if r.kind.startswith("construction:")
            and r.kind != "construction:ledger"
            and (kind is None or r.kind == "construction:" + kind)
        )

    def pile_reference(self, design_key, revision):
        design = self.repository.record_revision(design_key, revision)
        if not design or design.kind != "design:input":
            raise ProjectError("Select an existing pile-design UUID and saved revision")
        imported = self.repository.read_record(design.payload.get("design_pile_key", ""))
        return dict(
            pile_uuid=imported.record_id if imported else design.record_id,
            design_uuid=design.record_id,
            design_key=design.key,
            design_revision=design.revision,
            planned=copy.deepcopy(design.payload["pile"]),
            design_snapshot=design.payload,
        )

    def save(self, kind, payload, author, key=None, expected_revision=0):
        if kind not in {"installation", "ticket", "evidence", "issue", "metadata"}:
            raise ProjectError("Unsupported construction record type")
        data = copy.deepcopy(payload)
        findings, dependencies = [], {}
        if kind == "installation":
            ref = self.pile_reference(data.get("design_key"), int(data.get("design_revision", 0)))
            data.update(ref)
            dependencies[ref["design_key"]] = self.repository.read_record(
                ref["design_key"]
            ).revision
            if data.get("role") not in PILE_ROLES:
                raise ProjectError("Choose production/trial/test/replacement explicitly")
            if data["role"] == "replacement" and (
                not data.get("replaces_pile_uuid") or not data.get("replacement_reason")
            ):
                raise ProjectError("Replacement requires original pile UUID and reason")
            findings = installation_findings(data)
            if ref["design_revision"] != dependencies[ref["design_key"]]:
                findings.append("Selected historical design revision differs from current design")
            if data.get("role") == "replacement":
                known = {
                    r.record_id for r in self.repository.list_records() if r.kind == "design:input"
                } | {r.payload["pile_uuid"] for r in self.records("installation")}
                if (
                    data["replaces_pile_uuid"] == data["pile_uuid"]
                    or data["replaces_pile_uuid"] not in known
                ):
                    raise ProjectError("Replacement must reference a different existing pile UUID")
        elif kind == "ticket":
            try:
                data["ledger"] = ticket_ledger(data)
            except ValueError as error:
                raise ProjectError(str(error)) from None
            if not str(data.get("ticket_id", "")).strip():
                raise ProjectError("Ticket ID required")
            known = {r.payload["pile_uuid"]: r for r in self.records("installation")}
            for row in data.get("allocations", []):
                if row["pile_uuid"] not in known:
                    raise ProjectError("Ticket allocation refers to unknown installed pile UUID")
                parent = known[row["pile_uuid"]]
                dependencies[parent.key] = parent.revision
                try:
                    if not (
                        timestamp(parent.payload["placement_start"])
                        <= timestamp(row["placement_start"])
                        <= timestamp(row["placement_end"])
                        <= timestamp(parent.payload["placement_end"])
                    ):
                        findings.append(
                            "Contradictory allocation/installation placement chronology"
                        )
                except (KeyError, ValueError) as error:
                    findings.append(
                        "Missing/contradictory allocation placement timestamps: " + str(error)
                    )
            for field in (
                "supplier",
                "mix_reference",
                "batch_reference",
                "delivery_time",
                "discharge_time",
                "placement_time",
                "attachment_ids",
            ):
                if not data.get(field):
                    findings.append("Missing ticket " + field)
            try:
                ts = [
                    timestamp(data[f])
                    for f in ("delivery_time", "discharge_time", "placement_time")
                ]
                if ts != sorted(ts):
                    findings.append("Contradictory delivery/discharge/placement chronology")
            except (ValueError, KeyError) as error:
                findings.append("Missing/inconsistent ticket timestamps: " + str(error))
        elif kind in {"evidence", "issue"}:
            parent = self.repository.read_record(data.get("installation_key", ""))
            if not parent or parent.kind != "construction:installation":
                raise ProjectError("Select an existing installation record")
            data["pile_uuid"] = parent.payload["pile_uuid"]
            dependencies[parent.key] = parent.revision
            if kind == "evidence":
                if data.get("evidence_kind") not in EVIDENCE_KINDS:
                    raise ProjectError("Choose a supported inspection/material evidence kind")
                for field in (
                    "observed_date",
                    "description",
                    "attachment_ids",
                    "requirements_reference",
                ):
                    if not data.get(field):
                        findings.append("Missing evidence " + field)
                if data.get("evidence_kind") in {"concrete_sample", "strength_certificate"}:
                    for field in ("specimen_id", "test_date", "reported_result", "result_unit"):
                        if data.get(field) in (None, ""):
                            findings.append("Missing material test " + field)
                data["evidence_status"] = "pending" if data.get("attachment_ids") else "missing"
                configured = {
                    r.payload.get("requirements_reference") for r in self.records("metadata")
                }
                if data.get("requirements_reference") not in configured:
                    findings.append("Missing configured project requirements reference")
                for requirement in self.records("metadata"):
                    if requirement.payload.get("requirements_reference") == data.get(
                        "requirements_reference"
                    ):
                        dependencies[requirement.key] = requirement.revision
                for field in ("observed_date", "test_date"):
                    if data.get(field):
                        try:
                            date.fromisoformat(data[field])
                        except ValueError:
                            findings.append("Contradictory evidence date " + field)
            else:
                for field in ("description", "responsible_person"):
                    if not data.get(field):
                        findings.append("Missing issue " + field)
                data["issue_status"] = "open"
        attachments = {a["attachment_id"] for a in self.repository.attachments()}
        if any(a not in attachments for a in data.get("attachment_ids", [])):
            raise ProjectError("Unknown evidence attachment ID")
        data.update(findings=findings, dependencies=dependencies)
        return self.repository.construction_save(
            key or "construction:" + kind + ":" + str(uuid4()),
            kind,
            data,
            expected_revision,
            author,
        )

    def review(self, key, revision, target, author, reason):
        return self.repository.construction_review(key, revision, target, author, reason)

    def run(self, installation_key, configuration, author, cancelled=lambda: False):
        installation = self.repository.read_record(installation_key)
        if not installation or installation.kind != "construction:installation":
            raise ProjectError("Select a saved installation")
        dependencies = {installation.key: installation.revision}
        ledger = self.repository.read_record("construction:ledger:current")
        if ledger:
            dependencies[ledger.key] = ledger.revision
        tickets = []
        missing = installation.payload.get("findings", [])[:]
        for evidence in self.records("evidence"):
            if evidence.payload.get("pile_uuid") == installation.payload["pile_uuid"]:
                dependencies[evidence.key] = evidence.revision
                missing.extend(evidence.payload.get("findings", []))
                if evidence.payload.get("evidence_status") != "accepted":
                    missing.append("Evidence not accepted: " + evidence.record_id)
        for record in self.records("ticket"):
            if any(
                a["pile_uuid"] == installation.payload["pile_uuid"]
                for a in record.payload.get("allocations", [])
            ):
                dependencies[record.key] = record.revision
                tickets.append(record.payload)
                missing.extend(record.payload.get("findings", []))
        config = copy.deepcopy(configuration)
        selection = config.get("selection")
        if selection == "actual":
            actual = installation.payload.get("actual", {})
            geometry = dict(
                diameter=actual.get("diameter"),
                toe_level=actual.get("founding_level"),
                cutoff_level=actual.get("cutoff_level"),
                placement_top_level=actual.get("placement_top_level"),
                datum=actual.get("datum"),
                unit=actual.get("unit"),
            )
        elif selection == "planned":
            p = installation.payload["planned"]
            geometry = dict(
                diameter=p.get("diameter"),
                toe_level=p.get("toe_level"),
                cutoff_level=config.get("cutoff_level"),
                placement_top_level=config.get("placement_top_level"),
                datum=p.get("datum"),
                unit=p.get("unit"),
            )
        else:
            geometry = {}
        geometry.update(
            {
                k: v
                for k, v in config.items()
                if k in {"selection", "extent", "allowance_m3", "allowance_source", "assumptions"}
            }
        )
        gate = execution_gate(self.repository, ["concrete-cylinder-ledger-v1"])
        request = dict(
            synthetic=self.repository.read_record("project").payload.get("synthetic") is True,
            experimental_preliminary=gate["mode"] == "EXPERIMENTAL PRELIMINARY",
            pile_uuid=installation.payload["pile_uuid"],
            geometry=geometry,
            tickets=tickets,
            tickets_complete=config.get("tickets_complete"),
            missing_records=list(dict.fromkeys(missing)),
            synchronized=config.get("synchronized"),
            measurements=config.get("measurements", []),
        )
        result = reconcile(request)
        return self.repository.construction_commit(
            dict(
                operation="concrete_reconciliation",
                record=request,
                result=result,
                pile_uuid=request["pile_uuid"],
                design_reference=installation.payload["design_snapshot"],
                dependencies=dependencies,
                installation_key=installation_key,
            ),
            author,
            cancelled,
        )
