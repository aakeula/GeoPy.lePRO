"Transactional import repository built on the project's serialized persistence queue."

from geopy_lepro.application.imports.service import ImportService
from geopy_lepro.application.projects.contracts import ProjectError, StaleRevision, decode_activity
from geopy_lepro.domain.activities import ExecutionStatus
from geopy_lepro.infrastructure.importers.files import LocalImportFiles
from geopy_lepro.infrastructure.persistence.packages import check_cancel


class ImportPersistence:
    def _recover_imports(self):
        latest = {}
        for row in self.db.execute("SELECT payload FROM activities ORDER BY rowid"):
            activity = decode_activity(row[0])
            if activity.module == "imports":
                details = activity.snapshot.payload["details"]
                latest[details["batch_id"]] = details
        for details in latest.values():
            if details.get("completion_status") in {"started", "loaded", "validated"}:
                with self.db:
                    self._activity(
                        "import_interrupted",
                        dict(
                            details,
                            completion_status="interrupted",
                            ready=False,
                            errors=[
                                "Application ended before confirmation. No batch was committed. "
                                "Start a new import."
                            ],
                        ),
                        details["batch_id"],
                        1,
                        self.author,
                        ExecutionStatus.FAILED,
                        module="imports",
                    )

    def _mark_imports_stale(self, key):
        for row in self.db.execute(
            "SELECT activity_id,payload FROM activities WHERE freshness='current'"
        ):
            activity = decode_activity(row["payload"])
            if activity.module != "imports":
                continue
            details = activity.snapshot.payload["details"]
            keys = set(details.get("context", {}))
            keys.update(item["key"] for item in details.get("committed_records", []))
            if key in keys:
                self.db.execute(
                    "UPDATE activities SET freshness='stale' WHERE activity_id=?",
                    (row["activity_id"],),
                )

    def import_record_history(self, record_id):
        import json

        return self._call(
            lambda: [
                json.loads(row[0])
                for row in self.db.execute(
                    "SELECT snapshot FROM revisions WHERE record_id=? ORDER BY revision",
                    (record_id,),
                )
            ]
        )

    def imports(self):
        return ImportService(self, LocalImportFiles())

    def import_context(self):
        def read():
            return {
                record.key: {
                    "record_id": record.record_id,
                    "revision": record.revision,
                    "payload": record.payload,
                }
                for record in (
                    self._read(row[0])
                    for row in self.db.execute(
                        "SELECT key FROM records WHERE key LIKE 'entity:%' OR key='design_basis'"
                    )
                )
            }

        return self._call(read)

    def record_import_attempt(self, details, author):
        def save():
            status = details.get("completion_status")
            execution = {
                "cancelled": ExecutionStatus.CANCELLED,
                "failed": ExecutionStatus.FAILED,
                "rejected": ExecutionStatus.FAILED,
                "started": ExecutionStatus.RUNNING,
            }.get(status, ExecutionStatus.SUCCEEDED)
            with self.db:
                return self._activity(
                    "import_" + status,
                    details,
                    details["batch_id"],
                    1,
                    author,
                    execution,
                    module="imports",
                )

        return self._call(save)

    def commit_import(self, activity_id, author, cancelled, progress):
        def commit():
            row = self.db.execute(
                "SELECT payload FROM activities WHERE activity_id=?", (activity_id,)
            ).fetchone()
            if not row:
                raise ProjectError("Recorded import validation does not exist")
            activity = decode_activity(row[0])
            details = activity.snapshot.payload["details"]
            if (
                activity.module != "imports"
                or not details.get("ready")
                or details.get("completion_status") != "validated"
            ):
                raise ProjectError("Only a successful recorded validation can be confirmed")
            # Idempotency guard applies across all validations of this batch.
            for old in self.db.execute(
                "SELECT payload FROM activities WHERE record_id=?", (details["batch_id"],)
            ):
                if decode_activity(old[0]).activity_type == "import_committed":
                    raise ProjectError("This import batch was already committed")
            context = {
                r["key"]: r["revision"]
                for r in self.db.execute(
                    "SELECT key,revision FROM records "
                    "WHERE key LIKE 'entity:%' OR key='design_basis'"
                )
            }
            if context != details["context"]:
                raise StaleRevision(
                    "Project records/basis changed after preview; validate again before confirming"
                )
            included = [r for r in details["rows"] if not r["excluded"]]
            self._batch = True
            self._import_batch = True
            records = []
            try:
                with self.db:
                    # The whole confirmed batch is one transaction. Invalidate
                    # existing QA outputs once, rather than scan the growing
                    # record register again for every newly inserted row.
                    self._qa_invalidate("imported:" + details["dataset"], "")
                    for index, row in enumerate(included):
                        check_cancel(cancelled)
                        payload = {
                            "dataset": details["dataset"],
                            "values": row["normalized"],
                            "linked_records": row["linked_records"],
                            "lineage": {
                                "batch_id": details["batch_id"],
                                "source_sha256": details["source_sha256"],
                                "attachment_id": details["attachment_id"],
                                "filename": details["filename"],
                                "sheet": details["sheet"],
                                "source_row": row["row"],
                                "mapping": details["config"],
                                "raw": row["raw"],
                                "corrections": row["edits"],
                                "reason": row["reason"],
                            },
                        }
                        records.append(
                            self._save(
                                row["key"],
                                "imported:" + details["dataset"],
                                payload,
                                row["expected_revision"],
                                author,
                                "m / explicit result_unit",
                            )
                        )
                        self.fault("import_row_saved")
                        progress(index + 1, len(included))
                    check_cancel(cancelled)
                    completed = dict(
                        details,
                        completion_status="committed",
                        ready=False,
                        committed_records=[
                            {"uuid": r.record_id, "revision": r.revision, "key": r.key}
                            for r in records
                        ],
                    )
                    result = self._activity(
                        "import_committed",
                        completed,
                        details["batch_id"],
                        1,
                        author,
                        module="imports",
                    )
                    self.fault("import_before_commit")
                return result
            except Exception as exc:
                failure = dict(
                    details,
                    completion_status="cancelled" if cancelled() else "failed",
                    ready=False,
                    commit_error=str(exc),
                )
                with self.db:
                    self._activity(
                        "import_" + failure["completion_status"],
                        failure,
                        details["batch_id"],
                        1,
                        author,
                        ExecutionStatus.CANCELLED if cancelled() else ExecutionStatus.FAILED,
                        module="imports",
                    )
                raise
            finally:
                self._batch = False
                self._import_batch = False

        return self._call(commit)

    def list_imported(self, dataset=None):
        records = self.list_records()
        return tuple(
            record
            for record in records
            if record.kind.startswith("imported:")
            and (dataset is None or record.kind == "imported:" + dataset)
        )
