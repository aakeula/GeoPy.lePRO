"""Durable design inputs and job lifecycle; all operations use the serialized DB worker."""

import json
from uuid import uuid4

from geopy_lepro.application.designs.service import DesignService
from geopy_lepro.application.projects.contracts import ProjectError, StaleRevision
from geopy_lepro.domain.activities import ExecutionStatus
from geopy_lepro.infrastructure.workers.designs import SpawnDesignExecutor


class DesignPersistence:
    def designs(self):
        return DesignService(self, SpawnDesignExecutor())

    def _save_design(
        self, key, kind, payload, expected_revision, author, state="succeeded", freshness="current"
    ):
        self._batch = True
        self._workflow_batch = True
        try:
            record = self._save(
                key,
                "design:" + kind,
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

    def _design_activity(self, record, details, author, state="succeeded"):
        details = dict(details)
        if details.get("method"):
            result = dict(details.get("result", {}))
            result.setdefault("method", details["method"])
            result.setdefault("method_version", "1")
            details["result"] = result
        return self._workflow_activity(
            record, details, author, details["operation"], ExecutionStatus(state), module="design"
        )

    def design_save(self, key, payload, expected_revision, author):
        def save():
            if not key.startswith("design:input:"):
                raise ProjectError("Invalid pile-design key")
            required_id = str(payload.get("pile", {}).get("id", "")).strip().casefold()
            if not required_id:
                raise ProjectError("Pile ID is required")
            for row in self.db.execute(
                "SELECT key FROM records WHERE kind='design:input'"
            ).fetchall():
                other = self._read(row[0])
                if (
                    other.key != key
                    and str(other.payload.get("pile", {}).get("id", "")).strip().casefold()
                    == required_id
                ):
                    raise ProjectError(
                        "Duplicate project pile ID; revise the existing input or use a distinct ID"
                    )
            with self.db:
                record = self._save_design(key, "input", payload, expected_revision, author)
                details = {
                    "operation": "pile_input_saved",
                    "record": payload,
                    "dependencies": payload.get("dependencies", {}),
                    "dependency_snapshots": self._dependency_snapshots(
                        payload.get("dependencies", {})
                    ),
                }
                self._design_activity(record, details, author)
                self.fault("design_input_before_commit")
            return record

        return self._call(save)

    def design_begin(self, details, author):
        def begin():
            key = "design:job:" + str(uuid4())
            captured = dict(
                details,
                state="queued",
                dependency_snapshots=self._dependency_snapshots(details["dependencies"]),
            )
            with self.db:
                record = self._save_design(key, "job", captured, 0, author, "queued")
                self._design_activity(
                    record, dict(captured, operation="pile_job_queued"), author, "queued"
                )
            return record

        return self._call(begin)

    def design_running(self, key, expected_revision, author):
        def running():
            record = self._read(key)
            if not record or record.kind != "design:job" or record.revision != expected_revision:
                raise StaleRevision("Queued design job revision changed")
            with self.db:
                return self._save_design(
                    key,
                    "job",
                    dict(record.payload, state="running"),
                    record.revision,
                    author,
                    "running",
                )

        return self._call(running)

    def design_finish(self, key, result, state, author):
        def finish():
            current = self._read(key)
            if (
                not current
                or current.kind != "design:job"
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
                record = self._save_design(
                    key, "job", content, current.revision, author, state_value, freshness
                )
                activity = self._design_activity(record, content, author, state_value)
                self.fault("design_before_commit")
            return activity

        return self._call(finish)

    def _recover_design_jobs(self):
        for row in self.db.execute("SELECT key FROM records WHERE kind='design:job'").fetchall():
            current = self._read(row[0])
            if current.payload.get("state") in {"queued", "running"}:
                result = {
                    "status": "failed",
                    "cases": [],
                    "overall_assessment": "incomplete",
                    "diagnostics": [
                        (
                            "Interrupted design job recovered on open; no partial successful "
                            "results issued"
                        )
                    ],
                }
                content = dict(current.payload, state="failed", result=result)
                with self.db:
                    record = self._save_design(
                        current.key,
                        "job",
                        content,
                        current.revision,
                        self.author,
                        "failed",
                        current.freshness,
                    )
                    self._design_activity(
                        record,
                        dict(content, operation="pile_job_interrupted"),
                        self.author,
                        "failed",
                    )
