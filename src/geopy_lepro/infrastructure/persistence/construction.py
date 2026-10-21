"""Atomic construction ledger, local review and immutable activity snapshots."""

import json
from dataclasses import replace
from uuid import NAMESPACE_URL, uuid4, uuid5

from geopy_lepro.application.construction.service import ConstructionService
from geopy_lepro.application.projects.contracts import (
    DraftRecord,
    ProjectError,
    StaleRevision,
    encode_activity,
)
from geopy_lepro.domain.activities import (
    ActivitySnapshot,
    EvidenceReference,
    ExecutionStatus,
    FreshnessStatus,
    ReviewStatus,
)
from geopy_lepro.domain.ground_models import require_transition

from .packages import check_cancel


class ConstructionPersistence:
    def construction(self):
        return ConstructionService(self)

    def record_revision(self, key, revision):
        def read():
            row = self.db.execute(
                "SELECT snapshot FROM revisions WHERE record_id=(SELECT "
                "record_id FROM records WHERE key=?) AND revision=?",
                (key, revision),
            ).fetchone()
            return DraftRecord(**json.loads(row[0])) if row else None

        return self._call(read)

    def _save_construction(
        self, key, kind, payload, revision, author, review="draft", execution="succeeded"
    ):
        self._batch = self._workflow_batch = True
        try:
            record = self._save(
                key,
                "construction:" + kind,
                payload,
                revision,
                author,
                "m/m3; original units and references retained",
            )
            self.db.execute(
                "UPDATE records SET execution=?,review=? WHERE key=?", (execution, review, key)
            )
            record = self._read(key)
            self.db.execute(
                "UPDATE revisions SET snapshot=? WHERE record_id=? AND revision=?",
                (json.dumps(record.__dict__), record.record_id, record.revision),
            )
            return record
        finally:
            self._batch = self._workflow_batch = False

    def _construction_activity(self, record, details, author, execution="succeeded"):
        from geopy_lepro import __version__

        snapshots = self._dependency_snapshots(details.get("dependencies", {}))
        captured = dict(details, dependency_snapshots=snapshots)
        base = self._activity(
            details["operation"],
            captured,
            record.record_id,
            record.revision,
            author,
            ExecutionStatus(execution),
            module="construction",
        )
        attachments = {
            a["attachment_id"]: a
            for a in (dict(row) for row in self.db.execute("SELECT * FROM attachments"))
        }
        ids = set(record.payload.get("attachment_ids", []))
        for source in snapshots.values():
            ids.update(source["payload"].get("attachment_ids", []))
        evidence = tuple(
            EvidenceReference(a, attachments[a]["name"], attachments[a]["sha256"])
            for a in sorted(ids)
            if a in attachments
        )
        warnings = [
            "No automatic founding, concrete-strength, structural or construction acceptance.",
            "Local reviewer names are unverified attribution, not authenticated signatures.",
        ]
        if self._read("project").payload.get("synthetic"):
            warnings.append("SYNTHETIC PROJECT / VERIFICATION ONLY")
        result = details.get("result", {})
        warnings.extend(result.get("warnings", []))
        activity = replace(
            base,
            entity_ids=tuple(
                dict.fromkeys(
                    [
                        record.record_id,
                        details.get("pile_uuid", record.payload.get("pile_uuid", record.record_id)),
                    ]
                    + [a["pile_uuid"] for a in record.payload.get("allocations", [])]
                )
            ),
            review_status=ReviewStatus(record.review),
            freshness_status=FreshnessStatus(record.freshness),
            input_revision=ActivitySnapshot.capture(details.get("dependencies", {})).sha256,
            method_versions=(
                (
                    result.get("method", "construction-record-review"),
                    result.get("method_version", "1"),
                ),
            ),
            configuration_versions=(("construction-workflow", "1"),),
            software_versions=(("GeoPy.lePRO", __version__),),
            units=(
                ("Geometry/levels", "m; input units retained"),
                ("Volume", "m3"),
                ("Time", "ISO 8601 with UTC offset"),
            ),
            assumptions=tuple(result.get("equations", []))
            + ("Reports render immutable snapshots without recalculation.",),
            warnings=tuple(dict.fromkeys(warnings)),
            evidence=evidence,
            unsupported_capabilities=(
                "Static-test interpretation and PIT are outside this construction activity.",
                "Automatic construction acceptance unavailable.",
                "Live reconciliation pending independent acceptance.",
            ),
        )
        self.db.execute(
            "UPDATE activities SET payload=? WHERE activity_id=?",
            (encode_activity(activity), str(activity.activity_id)),
        )
        return activity

    def _construction_issue(self, installation, finding, author):
        key = "construction:issue:" + str(uuid5(NAMESPACE_URL, installation.record_id + finding))
        if self._read(key):
            return
        payload = dict(
            installation_key=installation.key,
            pile_uuid=installation.payload["pile_uuid"],
            description=finding,
            responsible_person="Unassigned",
            issue_status="open",
            findings=[],
            dependencies={installation.key: installation.revision},
            generated=True,
            attachment_ids=[],
            reviewer_comments="",
            disposition="",
        )
        issue = self._save_construction(key, "issue", payload, 0, author)
        self._construction_activity(
            issue,
            dict(
                operation="construction_issue_created",
                record=payload,
                dependencies=payload["dependencies"],
            ),
            author,
        )

    def construction_save(self, key, kind, payload, expected_revision, author):
        def save():
            nonlocal payload
            if not key.startswith("construction:" + kind + ":"):
                raise ProjectError("Invalid construction key")
            current = self._read(key)
            if (
                kind == "installation"
                and current
                and current.payload["pile_uuid"] != payload["pile_uuid"]
            ):
                raise ProjectError(
                    "Installation pile UUID is immutable; create the other pile record"
                )
            if kind == "ticket":
                aliases = set(current.payload.get("ticket_id_history", [])) if current else set()
                if current:
                    aliases.add(current.payload["ticket_id"].strip().casefold())
                aliases.add(payload["ticket_id"].strip().casefold())
                payload = dict(payload, ticket_id_history=sorted(aliases))
            if current and not str(payload.get("correction_reason", "")).strip():
                raise ProjectError("Corrections require an explicit revision reason")
            if current and set(current.payload.get("attachment_ids", [])) - set(
                payload.get("attachment_ids", [])
            ):
                raise ProjectError(
                    "Preserve original evidence links; add a supersession note instead"
                )
            for row in self.db.execute(
                "SELECT key FROM records WHERE kind=?", ("construction:" + kind,)
            ).fetchall():
                other = self._read(row[0])
                if other.key == key:
                    continue
                if kind == "installation" and other.payload["pile_uuid"] == payload["pile_uuid"]:
                    raise ProjectError(
                        "Pile already has an installation: revise its existing record"
                    )
                if kind == "ticket":
                    if set(
                        other.payload.get(
                            "ticket_id_history", [other.payload["ticket_id"].strip().casefold()]
                        )
                    ) & set(payload["ticket_id_history"]):
                        raise ProjectError(
                            "Duplicate concrete ticket ID; revise the existing ticket"
                        )
                    ids = {
                        a["allocation_id"].strip().casefold()
                        for a in other.payload.get("allocations", [])
                    }
                    if ids & {
                        a["allocation_id"].strip().casefold()
                        for a in payload.get("allocations", [])
                    }:
                        raise ProjectError("Allocation ID already used by another ticket")
            self._assert_dependencies(payload.get("dependencies", {}))
            with self.db:
                if kind == "installation" and not self._read("construction:ledger:current"):
                    self._save_construction(
                        "construction:ledger:current", "ledger", {"initialized": True}, 0, author
                    )
                record = self._save_construction(key, kind, payload, expected_revision, author)
                if kind == "ticket":
                    ledger = self._read("construction:ledger:current")
                    self._save_construction(
                        "construction:ledger:current",
                        "ledger",
                        {"changed_ticket": key},
                        ledger.revision if ledger else 0,
                        author,
                    )
                details = dict(
                    operation=kind + "_saved",
                    record=payload,
                    dependencies=payload.get("dependencies", {}),
                )
                self._construction_activity(record, details, author)
                if kind in {"ticket", "evidence"}:
                    for parent_key in payload.get("dependencies", {}):
                        parent = self._read(parent_key)
                        if parent and parent.kind == "construction:installation":
                            for finding in payload.get("findings", []):
                                self._construction_issue(
                                    parent, f"{kind} {record.record_id}: {finding}", author
                                )
                if kind == "installation":
                    for finding in payload.get("findings", []):
                        self._construction_issue(record, finding, author)
                    # Preserve the design inputs and snapshots; flag comparisons only.
                    if current:
                        for row in self.db.execute(
                            "SELECT key FROM records WHERE kind='design:job'"
                        ).fetchall():
                            job = self._read(row[0])
                            if job.payload.get("source_input_id") == payload["design_uuid"]:
                                self.db.execute(
                                    "UPDATE records SET freshness='stale' WHERE key=?", (job.key,)
                                )
                                self.db.execute(
                                    "UPDATE activities SET freshness='stale' WHERE record_id=?",
                                    (job.record_id,),
                                )
                        self._construction_issue(
                            record,
                            "Installed geometry/construction assumptions revised; design "
                            "comparisons require review",
                            author,
                        )
                self.fault("construction_before_commit")
            return record

        return self._call(save)

    def construction_review(self, key, expected_revision, target, author, reason):
        def review():
            current = self._read(key)
            if not current or current.kind not in {
                "construction:installation",
                "construction:evidence",
                "construction:issue",
                "construction:ticket",
            }:
                raise ProjectError("Select a reviewable construction record")
            if current.revision != expected_revision:
                raise StaleRevision("Reload the newer construction revision")
            try:
                require_transition(current.review, target, author, reason)
            except ValueError as error:
                raise ProjectError(str(error)) from None
            data = current.payload
            if target != "superseded":
                self._assert_dependencies(data.get("dependencies", {}))
                if any(
                    v.startswith(("Missing", "Contradictory")) for v in data.get("findings", [])
                ):
                    raise ProjectError("Resolve missing/contradictory findings before review")
                if target == "checked" and author == data.get("submitted_by"):
                    raise ProjectError("A different named local checker is required")
                if current.kind == "construction:issue" and (
                    not data.get("responsible_person")
                    or data["responsible_person"] == "Unassigned"
                    or not data.get("disposition")
                    or not data.get("reviewer_comments")
                    or not data.get("attachment_ids")
                ):
                    raise ProjectError(
                        "Issue closure workflow requires assignee, disposition, "
                        "evidence and reviewer comments"
                    )
                if current.kind == "construction:evidence" and not data.get(
                    "requirements_reference"
                ):
                    raise ProjectError(
                        "Explicit project requirements required; no universal acceptance limits"
                    )
            data.update(review_reason=reason, reviewed_by=author, review_state=target)
            if target == "submitted":
                data["submitted_by"] = author
            if current.kind == "construction:issue":
                data["issue_status"] = "closed" if target == "approved" else target
            if current.kind == "construction:evidence":
                data["evidence_status"] = (
                    "accepted"
                    if target == "approved"
                    else ("reviewed" if target == "checked" else "pending")
                )
            with self.db:
                record = self._save_construction(
                    key, current.kind.split(":")[1], data, expected_revision, author, target
                )
                self._construction_activity(
                    record,
                    dict(
                        operation="construction_review_" + target,
                        record=data,
                        dependencies=data.get("dependencies", {}),
                    ),
                    author,
                )
                self.fault("construction_before_commit")
            return record

        return self._call(review)

    def construction_commit(self, details, author, cancelled):
        def commit():
            check_cancel(cancelled)
            self._assert_dependencies(details["dependencies"])
            state = "succeeded" if details["result"].get("comparison") else "failed"
            key = "construction:reconciliation:" + str(uuid4())
            with self.db:
                record = self._save_construction(
                    key, "reconciliation", details, 0, author, execution=state
                )
                activity = self._construction_activity(record, details, author, state)
                check_cancel(cancelled)
                self.fault("construction_before_commit")
            return activity

        return self._call(commit)
