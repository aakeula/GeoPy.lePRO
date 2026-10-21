"""Static test records, atomic raw batches, local review and durable jobs."""

import json
from dataclasses import replace
from uuid import uuid4

from geopy_lepro.application.projects.contracts import ProjectError, StaleRevision, encode_activity
from geopy_lepro.application.static_tests.service import StaticTestService
from geopy_lepro.domain.activities import (
    ActivitySnapshot,
    EvidenceReference,
    ExecutionStatus,
    FreshnessStatus,
    ReviewStatus,
)
from geopy_lepro.domain.ground_models import require_transition
from geopy_lepro.infrastructure.importers.static_files import StaticImportFiles
from geopy_lepro.infrastructure.workers.static_tests import SpawnStaticExecutor

from .packages import check_cancel


class StaticPersistence:
    def static_tests(self):
        return StaticTestService(self, StaticImportFiles(), SpawnStaticExecutor())

    def _save_static(
        self,
        key,
        kind,
        payload,
        revision,
        author,
        review="draft",
        execution="succeeded",
        freshness="current",
    ):
        self._batch = self._workflow_batch = True
        try:
            record = self._save(
                key, "static:" + kind, payload, revision, author, "kN/mm/s; original units retained"
            )
            self.db.execute(
                "UPDATE records SET execution=?,review=?,freshness=? WHERE key=?",
                (execution, review, freshness, key),
            )
            record = self._read(key)
            self.db.execute(
                "UPDATE revisions SET snapshot=? WHERE record_id=? AND revision=?",
                (json.dumps(record.__dict__), record.record_id, record.revision),
            )
            return record
        finally:
            self._batch = self._workflow_batch = False

    def _static_activity(self, record, details, author, state="succeeded"):
        from geopy_lepro import __version__

        snapshots = self._dependency_snapshots(details.get("dependencies", {}))
        details = dict(details, dependency_snapshots=snapshots)
        base = self._activity(
            details["operation"],
            details,
            record.record_id,
            record.revision,
            author,
            ExecutionStatus(state),
            module="static_test",
        )
        ids = set(details.get("attachment_ids", record.payload.get("attachment_ids", [])))
        for source in snapshots.values():
            ids.update(source["payload"].get("attachment_ids", []))
        attachments = {r["attachment_id"]: r for r in self.db.execute("SELECT * FROM attachments")}
        result = details.get("result", {})
        warnings = [
            "No automatic working load or foundation acceptance.",
            "Local review names are unverified attribution.",
            "Independent engineering method acceptance pending; live processing unavailable.",
        ]
        if self._read("project").payload.get("synthetic"):
            warnings.append("SYNTHETIC PROJECT / VERIFICATION ONLY")
        warnings.extend(result.get("warnings", []))
        activity = replace(
            base,
            entity_ids=tuple(
                dict.fromkeys(
                    [
                        record.record_id,
                        details.get("pile_uuid", record.payload.get("pile_uuid", record.record_id)),
                    ]
                )
            ),
            review_status=ReviewStatus(record.review),
            freshness_status=FreshnessStatus(record.freshness),
            input_revision=ActivitySnapshot.capture(details.get("dependencies", {})).sha256,
            method_versions=((result.get("method", "static-test-record-validator"), "1"),)
            + tuple(
                (m["method"], m.get("method_version", "1"))
                for m in result.get("interpretations", [])
                if m.get("method")
            ),
            configuration_versions=(("static-test-workflow", "1"),),
            software_versions=(("GeoPy.lePRO", __version__),),
            units=(
                ("Load", "kN; original source units retained"),
                ("Movement", "mm, positive down"),
                ("Time", "s; ISO timestamps with offset"),
            ),
            assumptions=tuple(result.get("equations", []))
            + ("Immutable snapshots; export never reruns processing.",),
            warnings=tuple(dict.fromkeys(warnings)),
            evidence=tuple(
                EvidenceReference(key, attachments[key]["name"], attachments[key]["sha256"])
                for key in sorted(ids)
                if key in attachments
            ),
            unsupported_capabilities=(
                "Uplift/lateral/dynamic/PIT are outside this static-test activity.",
                "Automatic working-load or foundation certification unavailable.",
                "Experimental prediction comparisons do not approve serviceability.",
            ),
        )
        self.db.execute(
            "UPDATE activities SET payload=? WHERE activity_id=?",
            (encode_activity(activity), str(activity.activity_id)),
        )
        return activity

    def static_save(self, key, kind, payload, revision, author):
        def save():
            if not key.startswith("static:" + kind + ":") or kind not in {
                "setup",
                "settings",
                "requirements",
                "import",
            }:
                raise ProjectError("Invalid editable static-test record")
            current = self._read(key)
            if current and kind != "import" and not str(payload.get("revision_reason", "")).strip():
                raise ProjectError("Explicit revision reason required")
            if current and kind == "setup" and current.payload["pile_uuid"] != payload["pile_uuid"]:
                raise ProjectError("Test pile UUID is immutable")
            if kind == "setup":
                for row in self.db.execute("SELECT key FROM records WHERE kind='static:setup'"):
                    other = self._read(row[0])
                    if (
                        other.key != key
                        and str(other.payload.get("test_id", "")).casefold()
                        == str(payload.get("test_id", "")).casefold()
                    ):
                        raise ProjectError("Duplicate project test ID")
            with self.db:
                record = self._save_static(key, kind, payload, revision, author)
                self._static_activity(
                    record,
                    dict(
                        operation="static_" + kind + "_saved",
                        record=payload,
                        pile_uuid=payload.get("pile_uuid", record.record_id),
                        dependencies=payload.get("dependencies", {}),
                    ),
                    author,
                )
                self.fault("static_before_commit")
            return record

        return self._call(save)

    def static_commit_import(self, key, author, cancelled):
        def commit():
            attempt = self._read(key)
            if (
                not attempt
                or attempt.kind != "static:import"
                or not attempt.payload.get("ready")
                or attempt.payload.get("state") != "validated"
            ):
                raise ProjectError("Validate and resolve every included source row first")
            data = attempt.payload
            check_cancel(cancelled)
            self._assert_dependencies(data["dependencies"])
            current = self._read(data["readings_key"])
            if (current.revision if current else 0) != data["readings_revision"]:
                raise StaleRevision("Raw readings changed after preview; revalidate")
            rows = (current.payload["rows"] if current else []) + data["rows"]
            attachment_ids = list(
                dict.fromkeys(
                    (current.payload.get("attachment_ids", []) if current else [])
                    + data.get("attachment_ids", [])
                )
            )
            content = dict(
                setup_key=data["setup_key"],
                pile_uuid=data["pile_uuid"],
                rows=rows,
                attachment_ids=attachment_ids,
                import_ids=(current.payload.get("import_ids", []) if current else [])
                + [attempt.record_id],
                dependencies=data["dependencies"],
            )
            with self.db:
                record = self._save_static(
                    data["readings_key"], "readings", content, data["readings_revision"], author
                )
                self._static_activity(
                    record,
                    dict(
                        operation="static_readings_committed",
                        record=content,
                        pile_uuid=data["pile_uuid"],
                        dependencies=data["dependencies"],
                    ),
                    author,
                )
                data.update(
                    state="committed", ready=False, committed_readings_uuid=record.record_id
                )
                updated = self._save_static(key, "import", data, attempt.revision, author)
                self._static_activity(
                    updated,
                    dict(
                        operation="static_import_completed",
                        record=data,
                        pile_uuid=data["pile_uuid"],
                        dependencies=data["dependencies"],
                    ),
                    author,
                )
                check_cancel(cancelled)
                self.fault("static_before_commit")
            return record

        return self._call(commit)

    def static_begin(self, details, author):
        def begin():
            with self.db:
                record = self._save_static(
                    "static:run:" + str(uuid4()),
                    "run",
                    dict(details, state="queued"),
                    0,
                    author,
                    execution="queued",
                )
                self._static_activity(
                    record, dict(details, operation="static_job_queued"), author, "queued"
                )
            return record

        return self._call(begin)

    def static_revalidate(self, key, revision, setup_key, setup_revision, author, reason):
        def relink():
            current = self._read(key)
            if not current or current.kind != "static:readings" or current.revision != revision:
                raise StaleRevision("Reload original readings")
            self._assert_dependencies({setup_key: setup_revision})
            payload = dict(
                current.payload,
                dependencies={setup_key: setup_revision},
                revalidation_reason=reason,
            )
            with self.db:
                updated = self._save_static(key, "readings", payload, revision, author)
                self._static_activity(
                    updated,
                    dict(
                        operation="static_originals_revalidated",
                        record=payload,
                        dependencies=payload["dependencies"],
                        pile_uuid=payload["pile_uuid"],
                    ),
                    author,
                )
            return updated

        return self._call(relink)

    def static_running(self, key, revision, author):
        def running():
            record = self._read(key)
            with self.db:
                return self._save_static(
                    key,
                    "run",
                    dict(record.payload, state="running"),
                    revision,
                    author,
                    execution="running",
                )

        return self._call(running)

    def static_finish(self, key, result, state, author):
        def finish():
            current = self._read(key)
            if (
                not current
                or current.kind != "static:run"
                or current.payload.get("state") not in {"queued", "running"}
            ):
                raise ProjectError("Static job already finalized")
            freshness = "current"
            try:
                self._assert_dependencies(current.payload["dependencies"])
            except StaleRevision as error:
                state_value = "failed"
                freshness = "stale"
                value = dict(
                    status="failed",
                    processed=[],
                    interpretations=[],
                    plots=[],
                    findings=[dict(severity="error", message=str(error))],
                    engineering_acceptance="pending_engineering_review",
                )
            else:
                state_value = state
                value = result
            payload = dict(current.payload, result=value, state=state_value)
            with self.db:
                record = self._save_static(
                    key,
                    "run",
                    payload,
                    current.revision,
                    author,
                    execution=state_value,
                    freshness=freshness,
                )
                activity = self._static_activity(record, payload, author, state_value)
                self.fault("static_before_commit")
            return activity

        return self._call(finish)

    def static_review(self, key, revision, target, author, reason):
        def review():
            current = self._read(key)
            if (
                not current
                or current.kind not in {"static:setup", "static:run", "static:requirements"}
                or current.revision != revision
            ):
                raise StaleRevision("Reload a reviewable static-test revision")
            try:
                require_transition(current.review, target, author, reason)
            except ValueError as error:
                raise ProjectError(str(error)) from None
            payload = current.payload
            if target != "superseded":
                self._assert_dependencies(payload.get("dependencies", {}))
                if (
                    current.freshness != "current"
                    or payload.get("findings")
                    or (
                        current.kind == "static:run"
                        and payload.get("result", {}).get("execution_completeness")
                        != "complete_observations"
                    )
                ):
                    raise ProjectError("Resolve incomplete evidence/processing before local review")
                if target == "checked" and author == payload.get("submitted_by"):
                    raise ProjectError("Different named local checker required")
            payload.update(review_reason=reason, reviewed_by=author)
            if target == "submitted":
                payload["submitted_by"] = author
            with self.db:
                record = self._save_static(
                    key,
                    current.kind.split(":")[1],
                    payload,
                    revision,
                    author,
                    target,
                    current.execution,
                )
                self._static_activity(
                    record,
                    dict(payload, operation="static_review_" + target, record=payload),
                    author,
                    current.execution,
                )
            return record

        return self._call(review)

    def _recover_static_jobs(self):
        for row in self.db.execute("SELECT key FROM records WHERE kind='static:run'").fetchall():
            record = self._read(row[0])
            if record.payload.get("state") in {"queued", "running"}:
                result = dict(
                    status="failed",
                    processed=[],
                    interpretations=[],
                    plots=[],
                    findings=[
                        dict(
                            severity="error",
                            message="Interrupted static job recovered; no partial "
                            "successful result",
                        )
                    ],
                    engineering_acceptance="pending_engineering_review",
                )
                payload = dict(
                    record.payload,
                    result=result,
                    state="failed",
                    operation="static_job_interrupted",
                )
                with self.db:
                    updated = self._save_static(
                        record.key,
                        "run",
                        payload,
                        record.revision,
                        self.author,
                        execution="failed",
                        freshness=record.freshness,
                    )
                    self._static_activity(updated, payload, self.author, "failed")
