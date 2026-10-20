"""Durable pit inputs and job lifecycle; all operations use the serialized DB worker."""

import json
from dataclasses import replace
from uuid import uuid4

from geopy_lepro.application.pit.service import PitService
from geopy_lepro.application.projects.contracts import ProjectError, StaleRevision, encode_activity
from geopy_lepro.domain.activities import ActivitySnapshot, EvidenceReference, ExecutionStatus
from geopy_lepro.domain.ground_models import require_transition
from geopy_lepro.infrastructure.importers.pit_files import PitImportFiles
from geopy_lepro.infrastructure.workers.pit import SpawnPitExecutor


class PitPersistence:
    def seed_pit_demo(self, author):
        from geopy_lepro.infrastructure.importers.pit_demo import seed

        return seed(self, author)

    def pit(self):
        return PitService(self, PitImportFiles(), SpawnPitExecutor())

    def _save_pit(
        self, key, kind, payload, expected_revision, author, state="succeeded", freshness="current"
    ):
        self._batch = True
        self._workflow_batch = True
        try:
            record = self._save(
                key,
                "pit:" + kind,
                payload,
                expected_revision,
                author,
                "s / m/s2 / m/s / estimated m; raw units preserved",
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

    def _pit_activity(self, record, details, author, state="succeeded"):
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
            module="pit",
        )
        sources = list(details.get("evidence", []))
        pile_uuid = details.get("pile_uuid") or details.get("record", {}).get("pile_uuid")
        for dependency in details.get("dependency_snapshots", {}).values():
            payload = dependency.get("payload", {})
            pile_uuid = (
                pile_uuid or payload.get("pile_uuid") or payload.get("setup", {}).get("pile_uuid")
            )
            sources.extend(payload.get("evidence", []))
        sources.extend(details.get("record", {}).get("processing_snapshot", {}).get("evidence", []))
        sources = {e["attachment_id"]: e for e in sources}
        quality_warnings = []
        for impact in details.get("result", {}).get("impacts", []):
            quality_warnings.extend(
                "PIT " + impact["id"] + ": " + str(f["code"]) for f in impact.get("findings", [])
            )
        for finding in details.get("record", {}).get("quality_findings", []):
            quality_warnings.append("PIT quality: " + str(finding.get("code", finding)))
        activity = replace(
            activity,
            warnings=tuple(dict.fromkeys(activity.warnings + tuple(quality_warnings))),
            method_versions=(
                (
                    details.get("result", {}).get("method")
                    or details.get("record", {})
                    .get("processing_snapshot", {})
                    .get("result", {})
                    .get("method")
                    or "pit-record-validation",
                    "1",
                ),
            ),
            configuration_versions=(
                ("pit-workflow", "1"),
                ("template", details.get("record", {}).get("template_version") or "not applicable"),
                (
                    "captured_input_sha256",
                    ActivitySnapshot.capture(
                        details.get("input", details.get("record", {}))
                    ).sha256,
                ),
            ),
            entity_ids=tuple(
                dict.fromkeys([record.record_id] + ([pile_uuid] if pile_uuid else []))
            ),
            units=(
                ("Time", "s"),
                ("Measured motion", "m/s2 or m/s; raw units retained"),
                ("Candidate depth", "m; wave-speed-dependent estimate"),
            ),
            evidence=activity.evidence
            + tuple(
                EvidenceReference(e["attachment_id"], e["filename"], e["sha256"])
                for e in sources.values()
            ),
            unsupported_capabilities=(
                (
                    "Toe identification, defect diagnosis, inverse section, capacity, "
                    "project acceptance, high-strain/CSL/group/structural checks "
                    "unavailable"
                ),
            ),
            assumptions=(
                (
                    "Low-strain pulse echo; explicit processing only; amplification never "
                    "changes raw evidence"
                ),
                "ASTM D5882-16 withdrawn 2025; no compliance or engineering acceptance inferred",
            ),
        )
        self.db.execute(
            "UPDATE activities SET payload=? WHERE activity_id=?",
            (encode_activity(activity), str(activity.activity_id)),
        )
        return activity

    def pit_save(self, kind, payload, author, key=None, revision=0):
        def save():
            if kind not in {"setup", "import", "raw", "profile", "interpretation"}:
                raise ProjectError("Unsupported PIT record")
            target = key or "pit:" + kind + ":" + str(uuid4())
            if not target.startswith("pit:" + kind + ":"):
                raise ProjectError("PIT key and kind mismatch")
            state = (
                "failed"
                if payload.get("state") in {"failed", "invalid"}
                else "cancelled"
                if payload.get("state") == "cancelled"
                else "succeeded"
            )
            with self.db:
                if kind in {"raw", "setup"}:
                    for row in self.db.execute(
                        "SELECT key FROM records WHERE kind=?", ("pit:" + kind,)
                    ).fetchall():
                        other = self._read(row[0])
                        if other.key == target:
                            continue
                        if kind == "raw" and other.payload.get("setup_key") == payload.get(
                            "setup_key"
                        ):
                            raise ProjectError(
                                "Raw batch already exists; explicit revision target required"
                            )
                        if (
                            kind == "setup"
                            and str(other.payload.get("test_id", "")).casefold()
                            == str(payload.get("test_id", "")).casefold()
                        ):
                            raise ProjectError(
                                "Duplicate PIT test ID; explicitly revise existing setup"
                            )
                record = self._save_pit(target, kind, payload, revision, author, state)
                try:
                    self._assert_dependencies(payload.get("dependencies", {}))
                except StaleRevision:
                    if kind != "import":
                        raise
                    self.db.execute("UPDATE records SET freshness='stale' WHERE key=?", (target,))
                    record = self._read(target)
                    self.db.execute(
                        "UPDATE revisions SET snapshot=? WHERE record_id=? AND revision=?",
                        (json.dumps(record.__dict__), record.record_id, record.revision),
                    )
                details = dict(
                    operation="pit_" + kind + "_saved",
                    record=payload,
                    dependencies=payload.get("dependencies", {}),
                    evidence=payload.get("evidence", []),
                    dependency_snapshots=self._dependency_snapshots(
                        payload.get("dependencies", {})
                    ),
                )
                self._pit_activity(record, details, author, state)
                self.fault("pit_before_save_commit")
            return record

        return self._call(save)

    def pit_review(self, key, revision, target, author, reason, specialist_role):
        def review():
            old = self._read(key)
            if not old or old.kind != "pit:interpretation" or old.revision != revision:
                raise StaleRevision("PIT interpretation revision changed")
            require_transition(old.review, target, author, reason)
            self._assert_dependencies(old.payload["dependencies"])
            if target in {"checked", "approved"} and not specialist_role.strip():
                raise ProjectError("Explicit specialist role/qualification attribution required")
            content = dict(
                old.payload,
                reviews=old.payload.get("reviews", [])
                + [
                    dict(
                        target=target,
                        reviewer=author,
                        reason=reason,
                        specialist_role=specialist_role,
                        authentication="unverified local attribution",
                    )
                ],
            )
            with self.db:
                record = self._save_pit(key, "interpretation", content, revision, author)
                self.db.execute("UPDATE records SET review=? WHERE key=?", (target, key))
                record = self._read(key)
                self.db.execute(
                    "UPDATE revisions SET snapshot=? WHERE record_id=? AND revision=?",
                    (json.dumps(record.__dict__), record.record_id, record.revision),
                )
                self._pit_activity(
                    record,
                    dict(
                        operation="pit_specialist_review",
                        record=content,
                        dependencies=content["dependencies"],
                        dependency_snapshots=self._dependency_snapshots(content["dependencies"]),
                    ),
                    author,
                )
            return record

        return self._call(review)

    def pit_begin(self, details, author):
        def begin():
            key = "pit:job:" + str(uuid4())
            captured = dict(
                details,
                state="queued",
                dependency_snapshots=self._dependency_snapshots(details["dependencies"]),
            )
            with self.db:
                record = self._save_pit(key, "job", captured, 0, author, "queued")
                self._pit_activity(
                    record, dict(captured, operation="pile_job_queued"), author, "queued"
                )
            return record

        return self._call(begin)

    def pit_running(self, key, expected_revision, author):
        def running():
            record = self._read(key)
            if not record or record.kind != "pit:job" or record.revision != expected_revision:
                raise StaleRevision("Queued pit job revision changed")
            with self.db:
                return self._save_pit(
                    key,
                    "job",
                    dict(record.payload, state="running"),
                    record.revision,
                    author,
                    "running",
                )

        return self._call(running)

    def pit_finish(self, key, result, state, author):
        def finish():
            current = self._read(key)
            if (
                not current
                or current.kind != "pit:job"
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
                    "impacts": [],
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
                record = self._save_pit(
                    key, "job", content, current.revision, author, state_value, freshness
                )
                activity = self._pit_activity(record, content, author, state_value)
                self.fault("pit_before_commit")
            return activity

        return self._call(finish)

    def _recover_pit_jobs(self):
        for row in self.db.execute("SELECT key FROM records WHERE kind='pit:job'").fetchall():
            current = self._read(row[0])
            if current.payload.get("state") in {"queued", "running"}:
                result = {
                    "status": "failed",
                    "impacts": [],
                    "overall_assessment": "incomplete",
                    "diagnostics": [
                        (
                            "Interrupted pit job recovered on open; no partial successful "
                            "results issued"
                        )
                    ],
                }
                content = dict(current.payload, state="failed", result=result)
                with self.db:
                    record = self._save_pit(
                        current.key,
                        "job",
                        content,
                        current.revision,
                        self.author,
                        "failed",
                        current.freshness,
                    )
                    self._pit_activity(
                        record,
                        dict(content, operation="pit_job_interrupted"),
                        self.author,
                        "failed",
                    )
