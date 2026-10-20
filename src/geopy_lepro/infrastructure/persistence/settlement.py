"""Durable settlement inputs and job lifecycle; all operations use the serialized DB worker."""

import json
from dataclasses import replace
from uuid import uuid4

from geopy_lepro.application.projects.contracts import ProjectError, StaleRevision, encode_activity
from geopy_lepro.application.settlement.service import SettlementService
from geopy_lepro.domain.activities import ExecutionStatus
from geopy_lepro.infrastructure.workers.settlement import SpawnSettlementExecutor


class SettlementPersistence:
    def settlements(self):
        return SettlementService(self, SpawnSettlementExecutor())

    def _save_settlement(
        self, key, kind, payload, expected_revision, author, state="succeeded", freshness="current"
    ):
        self._batch = True
        self._workflow_batch = True
        try:
            record = self._save(
                key,
                "settlement:" + kind,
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

    def _settlement_activity(self, record, details, author, state="succeeded"):
        details = dict(details)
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
            module="settlement",
        )
        activity = replace(
            activity,
            units=(
                ("Length/movement/depth", "m; depth and movement positive down"),
                ("Force", "kN"),
                ("Stress and elastic modulus", "kPa"),
            ),
            unsupported_capabilities=(
                (
                    "Groups, lateral, cyclic, consolidation, downdrag, time effects, "
                    "structural checks and serviceability acceptance unavailable"
                ),
            ),
            assumptions=activity.assumptions
            + (
                "Explicit bounded user curves; stationary soil; incremental head load; "
                "experimental only",
            ),
        )
        self.db.execute(
            "UPDATE activities SET payload=? WHERE activity_id=?",
            (encode_activity(activity), str(activity.activity_id)),
        )
        return activity

    def settlement_save(self, key, payload, expected_revision, author):
        def save():
            if not key.startswith("settlement:input:"):
                raise ProjectError("Invalid pile-settlement key")
            with self.db:
                record = self._save_settlement(
                    key,
                    "comparison"
                    if payload.get("operation") == "static_prediction_comparison"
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
                    "operation": payload.get("operation", "settlement_input_saved"),
                    "record": payload,
                    "dependencies": payload.get("dependencies", {}),
                    "dependency_snapshots": self._dependency_snapshots(
                        payload.get("dependencies", {})
                    ),
                }
                if payload.get("operation") == "static_prediction_comparison":
                    details.update(payload)
                self._settlement_activity(record, details, author)
                self.fault("settlement_input_before_commit")
            return record

        return self._call(save)

    def settlement_begin(self, details, author):
        def begin():
            key = "settlement:job:" + str(uuid4())
            captured = dict(
                details,
                state="queued",
                dependency_snapshots=self._dependency_snapshots(details["dependencies"]),
            )
            with self.db:
                record = self._save_settlement(key, "job", captured, 0, author, "queued")
                self._settlement_activity(
                    record, dict(captured, operation="pile_job_queued"), author, "queued"
                )
            return record

        return self._call(begin)

    def settlement_running(self, key, expected_revision, author):
        def running():
            record = self._read(key)
            if (
                not record
                or record.kind != "settlement:job"
                or record.revision != expected_revision
            ):
                raise StaleRevision("Queued settlement job revision changed")
            with self.db:
                return self._save_settlement(
                    key,
                    "job",
                    dict(record.payload, state="running"),
                    record.revision,
                    author,
                    "running",
                )

        return self._call(running)

    def settlement_finish(self, key, result, state, author):
        def finish():
            current = self._read(key)
            if (
                not current
                or current.kind != "settlement:job"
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
                record = self._save_settlement(
                    key, "job", content, current.revision, author, state_value, freshness
                )
                activity = self._settlement_activity(record, content, author, state_value)
                self.fault("settlement_before_commit")
            return activity

        return self._call(finish)

    def _recover_settlement_jobs(self):
        for row in self.db.execute(
            "SELECT key FROM records WHERE kind='settlement:job'"
        ).fetchall():
            current = self._read(row[0])
            if current.payload.get("state") in {"queued", "running"}:
                result = {
                    "status": "failed",
                    "cases": [],
                    "overall_assessment": "incomplete",
                    "diagnostics": [
                        (
                            "Interrupted settlement job recovered on open; no partial successful "
                            "results issued"
                        )
                    ],
                }
                content = dict(current.payload, state="failed", result=result)
                with self.db:
                    record = self._save_settlement(
                        current.key,
                        "job",
                        content,
                        current.revision,
                        self.author,
                        "failed",
                        current.freshness,
                    )
                    self._settlement_activity(
                        record,
                        dict(content, operation="pile_job_interrupted"),
                        self.author,
                        "failed",
                    )
