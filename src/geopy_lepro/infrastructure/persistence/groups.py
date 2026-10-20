"""Durable group inputs and job lifecycle; all operations use the serialized DB worker."""

import json
from dataclasses import replace
from uuid import uuid4

from geopy_lepro.application.groups.service import GroupService
from geopy_lepro.application.projects.contracts import ProjectError, StaleRevision, encode_activity
from geopy_lepro.domain.activities import EvidenceReference, ExecutionStatus
from geopy_lepro.engineering.foundationdesign_py.groups import METHOD, MISSING
from geopy_lepro.infrastructure.workers.groups import SpawnGroupExecutor

from .validation import validation_build_id


class GroupPersistence:
    def groups(self):
        return GroupService(self, SpawnGroupExecutor())

    def group_benchmark_fixture(self):
        from importlib.resources import files

        return json.loads(
            files("geopy_lepro")
            .joinpath("resources/validation/group_benchmarks_v1.json")
            .read_text(encoding="utf-8")
        )

    def _save_group(
        self, key, kind, payload, expected_revision, author, state="succeeded", freshness="current"
    ):
        self._batch = True
        self._workflow_batch = True
        try:
            record = self._save(
                key,
                "group:" + kind,
                payload,
                expected_revision,
                author,
                "m/kPa/kN; original input units preserved",
            )
            self.db.execute(
                "UPDATE records SET execution=?,freshness=? WHERE key=?", (state, freshness, key)
            )
            record = self._read(key)
            self.db.execute(
                "UPDATE revisions SET snapshot=? WHERE record_id=? AND revision=?",
                (json.dumps(record.__dict__), record.record_id, record.revision),
            )
            return record
        finally:
            self._batch = False
            self._workflow_batch = False

    def _group_activity(self, record, details, author, state="succeeded"):
        details = dict(details)
        details.setdefault("method", METHOD)
        if details.get("method"):
            result = dict(details.get("result", {}))
            result.setdefault("method", details["method"])
            result.setdefault("method_version", "1")
            details["result"] = result
        activity = self._workflow_activity(
            record,
            details,
            author,
            details["operation"],
            ExecutionStatus(state),
            module="group",
        )
        model = details.get("input", details.get("record", {}))
        if "input" in model:
            model = model["input"]
        evidence_ids = set(model.get("interaction", {}).get("evidence_ids", []))
        evidence_ids.update(model.get("isolated", {}).get("evidence_ids", []))
        evidence = tuple(
            EvidenceReference(e["attachment_id"], e["name"], e["sha256"])
            for e in self.db.execute("SELECT attachment_id,name,sha256 FROM attachments").fetchall()
            if e["attachment_id"] in evidence_ids
        )
        activity = replace(
            activity,
            evidence=activity.evidence + evidence,
            configuration_versions=(
                ("group-workflow", "1"),
                (
                    "software_build",
                    model.get("validation", {}).get("software_build", "not recorded"),
                ),
            )
            + activity.configuration_versions[1:],
            units=(
                ("Length/movement/depth", "m; depth and movement positive down"),
                ("Force", "kN"),
                ("Stress and elastic modulus", "kPa"),
                ("Moment", "kN m"),
                ("Rotation", "rad"),
            ),
            unsupported_capabilities=MISSING,
            assumptions=activity.assumptions
            + (
                "Explicit pair interaction factors; linear immediate response; rigid cap; "
                "experimental only",
            ),
        )
        self.db.execute(
            "UPDATE activities SET payload=? WHERE activity_id=?",
            (encode_activity(activity), str(activity.activity_id)),
        )
        return activity

    def group_save(self, key, payload, expected_revision, author):
        def save():
            if not key.startswith("group:input:"):
                raise ProjectError("Invalid pile-group key")
            with self.db:
                record = self._save_group(
                    key,
                    "comparison"
                    if payload.get("operation") == "group_review_submission"
                    else "input",
                    payload,
                    expected_revision,
                    author,
                )
                try:
                    self._assert_dependencies(payload.get("dependencies", {}))
                except StaleRevision:
                    self.db.execute("UPDATE records SET freshness='stale' WHERE key=?", (key,))
                    record = self._read(key)
                    self.db.execute(
                        "UPDATE revisions SET snapshot=? WHERE record_id=? AND revision=?",
                        (json.dumps(record.__dict__), record.record_id, record.revision),
                    )
                details = {
                    "operation": payload.get("operation", "group_setup_saved"),
                    "record": payload,
                    "dependencies": payload.get("dependencies", {}),
                    "dependency_snapshots": self._dependency_snapshots(
                        payload.get("dependencies", {})
                    ),
                }
                if payload.get("operation") == "group_review_submission":
                    details.update(payload)
                self._group_activity(record, details, author)
                self.fault("group_input_before_commit")
            return record

        return self._call(save)

    def group_begin(self, details, author):
        def begin():
            key = "group:job:" + str(uuid4())
            captured = dict(
                details,
                state="queued",
                dependency_snapshots=self._dependency_snapshots(details["dependencies"]),
            )
            with self.db:
                record = self._save_group(key, "job", captured, 0, author, "queued")
                self._group_activity(
                    record, dict(captured, operation="pile_job_queued"), author, "queued"
                )
            return record

        return self._call(begin)

    def group_running(self, key, expected_revision, author):
        def running():
            record = self._read(key)
            if not record or record.kind != "group:job" or record.revision != expected_revision:
                raise StaleRevision("Queued group job revision changed")
            with self.db:
                return self._save_group(
                    key,
                    "job",
                    dict(record.payload, state="running"),
                    record.revision,
                    author,
                    "running",
                )

        return self._call(running)

    def group_finish(self, key, result, state, author):
        def finish():
            current = self._read(key)
            if (
                not current
                or current.kind != "group:job"
                or current.payload.get("state") not in {"queued", "running"}
            ):
                raise ProjectError("Job already finalized or unavailable")
            if state not in {"succeeded", "failed", "cancelled"}:
                raise ProjectError("Invalid final job state")
            freshness = current.freshness
            try:
                self._assert_dependencies(current.payload["dependencies"])
            except StaleRevision as error:
                state_value = "failed"
                result_value = {
                    "status": "failed",
                    "cases": [],
                    "overall_assessment": "incomplete",
                    "diagnostics": [
                        str(error),
                        "Inputs changed: uncommitted numerical values were not issued",
                    ],
                }
                freshness = "stale"
            else:
                state_value, result_value = state, result
            content = dict(current.payload, result=result_value, state=state_value)
            with self.db:
                record = self._save_group(
                    key, "job", content, current.revision, author, state_value, freshness
                )
                activity = self._group_activity(record, content, author, state_value)
                self.fault("group_before_commit")
            return activity

        return self._call(finish)

    def _recover_group_jobs(self):
        for row in self.db.execute("SELECT key FROM records WHERE kind='group:job'").fetchall():
            current = self._read(row[0])
            if current.payload.get("state") in {"queued", "running"}:
                result = {
                    "status": "failed",
                    "cases": [],
                    "overall_assessment": "incomplete",
                    "diagnostics": [
                        (
                            "Interrupted group job recovered on open; no partial successful "
                            "results issued"
                        )
                    ],
                }
                content = dict(current.payload, state="failed", result=result)
                with self.db:
                    record = self._save_group(
                        current.key,
                        "job",
                        content,
                        current.revision,
                        self.author,
                        "failed",
                        current.freshness,
                    )
                    self._group_activity(
                        record,
                        dict(content, operation="pile_job_interrupted"),
                        self.author,
                        "failed",
                    )
        build = validation_build_id()
        for row in self.db.execute("SELECT key FROM records WHERE kind LIKE 'group:%'").fetchall():
            current = self._read(row[0])
            stored = current.payload.get("validation", {}).get("software_build")
            if stored and stored != build:
                with self.db:
                    self.db.execute(
                        "UPDATE records SET freshness='stale' WHERE key=?", (current.key,)
                    )
                    self.db.execute(
                        "UPDATE activities SET freshness='stale' WHERE record_id=?",
                        (current.record_id,),
                    )
                    self._propagate_investigation_stale(current.key)
