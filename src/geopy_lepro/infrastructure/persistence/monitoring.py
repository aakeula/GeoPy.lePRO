"""Transactional monitoring revisions, events, immutable activities and evidence."""

import json
from dataclasses import replace

from geopy_lepro.application.monitoring.service import MonitoringService
from geopy_lepro.application.projects.contracts import ProjectError, StaleRevision, encode_activity
from geopy_lepro.domain.activities import (
    ActivitySnapshot,
    EvidenceReference,
    ExecutionStatus,
    ReviewStatus,
)
from geopy_lepro.domain.monitoring import METHOD, VERSION, timestamp
from geopy_lepro.infrastructure.importers.monitoring_files import MonitoringImportFiles

from .packages import check_cancel


class MonitoringPersistence:
    def monitoring(self):
        return MonitoringService(self, MonitoringImportFiles())

    def _monitor_invalidate(self, kind, key):
        if key == "project" or kind in {
            "monitor:point",
            "monitor:observation",
            "monitor:baseline",
            "monitor:threshold",
            "monitor:series_event",
            "monitor:event",
        }:
            for row in self.db.execute(
                "SELECT key,record_id FROM records WHERE kind='monitor:run'"
            ).fetchall():
                self.db.execute("UPDATE records SET freshness='stale' WHERE key=?", (row[0],))
                self.db.execute(
                    "UPDATE activities SET freshness='stale' WHERE record_id=?", (row[1],)
                )

    def _monitor_activity(self, record, author):
        from geopy_lepro import __version__

        data = record.payload
        details = dict(
            record=data,
            operation=data.get("operation", record.kind + "_saved"),
            dependency_snapshots=self._dependency_snapshots(data.get("dependencies", {})),
        )
        base = self._activity(
            details["operation"],
            details,
            record.record_id,
            record.revision,
            author,
            ExecutionStatus(record.execution),
            module="monitoring",
        )
        ids = set(data.get("attachment_ids", [])) | set(data.get("benchmark_attachment_ids", []))
        for d in details["dependency_snapshots"].values():
            ids.update(d["payload"].get("attachment_ids", []))
            ids.update(d["payload"].get("benchmark_attachment_ids", []))
        attachments = {a["attachment_id"]: a for a in self.db.execute("SELECT * FROM attachments")}
        warnings = [
            "EXPERIMENTAL monitoring arithmetic; independent engineering acceptance pending",
            "Monitoring does not establish bearing capacity, "
            "structural adequacy or serviceability acceptance",
            "Offline evaluation only while observations are processed/application is running; "
            "no closed-app monitoring",
            "Local names are attribution, not authenticated signatures",
            "No universal thresholds; unreviewed thresholds are provisional",
            *data.get("result", {}).get("diagnostics", []),
            *data.get("findings", []),
        ]
        if self._read("project").payload.get("synthetic"):
            warnings.append("SYNTHETIC VERIFICATION ONLY; not field validation")
        thresholds = data.get("input", {}).get("thresholds", [])
        activity = replace(
            base,
            review_status=ReviewStatus(record.review),
            input_revision=ActivitySnapshot.capture(data.get("dependencies", {})).sha256,
            method_versions=((METHOD, VERSION),),
            configuration_versions=(("monitoring-schema", "1"),)
            + tuple(
                (t["key"], str(t["revision"]) + " / " + t["version"] + " / " + t["review"])
                for t in thresholds
            ),
            software_versions=(("GeoPy.lePRO", __version__),),
            units=(
                ("Lengths", "m; raw units preserved"),
                ("Rate", "canonical unit/day; elapsed UTC intervals"),
                ("Scalars", "explicit exact configured unit"),
            ),
            assumptions=tuple(data.get("result", {}).get("assumptions", []))
            + ("Reports render stored snapshots; no recalculation",),
            warnings=tuple(dict.fromkeys(warnings)),
            evidence=tuple(
                EvidenceReference(i, attachments[i]["name"], attachments[i]["sha256"])
                for i in sorted(ids)
                if i in attachments
            ),
            unsupported_capabilities=(
                "Continuous sensors, remote messaging and cloud unavailable",
                "Interpolation, structural inference and automatic event closure unavailable",
                "11D code-specific structural basis remains pending; independent of monitoring",
            ),
        )
        self.db.execute(
            "UPDATE activities SET payload=? WHERE activity_id=?",
            (encode_activity(activity), str(activity.activity_id)),
        )
        return activity

    def _monitor_save(self, entry, author, review="draft"):
        key, kind, data, revision = entry
        if not key.startswith("monitor:" + kind + ":"):
            raise ProjectError("Immutable monitoring record kind/identity required")
        old = self._read(key)
        if old and (old.kind != "monitor:" + kind or kind in {"run", "series_event"}):
            raise ProjectError("Run snapshots and instrument event identities are immutable")
        if old and not data.get("revision_reason"):
            raise ProjectError("Explicit monitoring revision reason required")
        for dep, rev in data.get("dependencies", {}).items():
            source = self._read(dep)
            if not source or source.revision != rev:
                raise StaleRevision("Monitoring source changed before commit: " + dep)
        if kind == "observation":
            for row in self.db.execute(
                "SELECT key FROM records WHERE kind='monitor:observation'"
            ).fetchall():
                other = self._read(row[0])
                d = other.payload
                if other.key != key and (
                    d["point_key"],
                    d["series_id"],
                    timestamp(d["timestamp"]),
                ) == (data["point_key"], data["series_id"], timestamp(data["timestamp"])):
                    raise ProjectError("Duplicate monitoring epoch; transaction rolled back")
        self._batch = self._workflow_batch = self._monitor_batch = True
        try:
            record = self._save(
                key,
                "monitor:" + kind,
                data,
                revision,
                author,
                "explicit raw units; normalized m/scalar and unit/day",
            )
            execution = data.get(
                "execution",
                data.get("state") if data.get("state") in {"failed", "cancelled"} else "succeeded",
            )
            self.db.execute(
                "UPDATE records SET execution=?,review=? WHERE key=?", (execution, review, key)
            )
            record = self._read(key)
            self.db.execute(
                "UPDATE revisions SET snapshot=? WHERE record_id=? AND revision=?",
                (json.dumps(record.__dict__), record.record_id, record.revision),
            )
            self._monitor_activity(record, author)
            return record
        finally:
            self._batch = self._workflow_batch = self._monitor_batch = False

    def monitor_write(self, entries, author, cancelled=lambda: False, review="draft"):
        def write():
            if not author.strip():
                raise ProjectError("Attributed author required")
            saved = []
            with self.db:
                for entry in entries:
                    check_cancel(cancelled)
                    saved.append(self._monitor_save(entry, author, review))
                check_cancel(cancelled)
                self.fault("monitor_before_commit")
            return tuple(saved)

        return self._call(write)

    def monitor_commit(self, run, events, author, cancelled):
        def write():
            with self.db:
                for event in events:
                    check_cancel(cancelled)
                    if not self._read(event[0]):
                        self._monitor_save(event, author)
                key, kind, data, revision = run
                data = dict(
                    data,
                    event_register=[
                        dict(
                            key=r[0], revision=self._read(r[0]).revision, **self._read(r[0]).payload
                        )
                        for r in self.db.execute(
                            "SELECT key FROM records WHERE kind='monitor:event'"
                        ).fetchall()
                    ],
                )
                check_cancel(cancelled)
                result = self._monitor_save((key, kind, data, revision), author)
                self.fault("monitor_before_commit")
                check_cancel(cancelled)
            return result

        return self._call(write)
