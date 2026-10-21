"Durable SQLite projects. Every database operation runs on one persistence worker."

import json
import os
import re
import shutil
import sqlite3
import tempfile
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing, nullcontext
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID, uuid4

from geopy_lepro import __version__
from geopy_lepro.application.projects.contracts import (
    DraftRecord,
    ProjectError,
    StaleRevision,
    decode_activity,
    encode_activity,
)
from geopy_lepro.application.reports.contracts import ActivityReportRequest, EvidenceMember
from geopy_lepro.domain.activities import (
    ActivityRecord,
    ActivitySnapshot,
    EvidenceReference,
    ExecutionStatus,
    FreshnessStatus,
    ReviewStatus,
)

from .construction import ConstructionPersistence
from .designs import DesignPersistence
from .files import WriterLease, atomic_json, digest, local_project_path, publish_new_directory
from .groups import GroupPersistence
from .imports import ImportPersistence
from .investigation import InvestigationPersistence
from .monitoring import MonitoringPersistence
from .packages import check_cancel, restore_package, snapshot
from .pit import PitPersistence
from .quality import QualityPersistence
from .settlement import SettlementPersistence
from .static_tests import StaticPersistence
from .structural import StructuralPersistence
from .validation import ValidationPersistence

SCHEMA = 2

SCHEMA_1 = """
CREATE TABLE records(
 record_id TEXT PRIMARY KEY, key TEXT UNIQUE NOT NULL, kind TEXT NOT NULL,
 revision INTEGER NOT NULL CHECK(revision>0), payload TEXT NOT NULL,
 execution TEXT NOT NULL, review TEXT NOT NULL, freshness TEXT NOT NULL,
 created_at TEXT NOT NULL, updated_at TEXT NOT NULL, units TEXT NOT NULL,
 provenance TEXT NOT NULL);
CREATE TABLE revisions(
 record_id TEXT NOT NULL REFERENCES records(record_id), revision INTEGER NOT NULL,
 snapshot TEXT NOT NULL, PRIMARY KEY(record_id,revision));
CREATE TABLE attachments(
 attachment_id TEXT PRIMARY KEY, project_id TEXT NOT NULL, sha256 TEXT NOT NULL,
 name TEXT NOT NULL, size INTEGER NOT NULL, created_at TEXT NOT NULL, author TEXT NOT NULL);
CREATE TABLE activities(
 activity_id TEXT PRIMARY KEY, record_id TEXT, record_revision INTEGER,
 payload TEXT NOT NULL, freshness TEXT NOT NULL DEFAULT 'current');
"""
SCHEMA_2 = """
CREATE TABLE backup_runs(
 backup_id TEXT PRIMARY KEY, path TEXT NOT NULL, kind TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE settings(key TEXT PRIMARY KEY,value TEXT NOT NULL);
"""


def now():
    return datetime.now(UTC).isoformat()


class SQLiteProjectSession(
    MonitoringPersistence,
    QualityPersistence,
    StaticPersistence,
    ConstructionPersistence,
    ImportPersistence,
    InvestigationPersistence,
    DesignPersistence,
    SettlementPersistence,
    GroupPersistence,
    StructuralPersistence,
    PitPersistence,
    ValidationPersistence,
):
    def __init__(self, root, author, report_service, fault=None):
        self.root = local_project_path(root)
        self.author = author.strip() or "Local operator (unverified)"
        self.report_service = report_service
        self.fault = fault or (lambda phase: None)
        self.closed = False
        self.worker = ThreadPoolExecutor(max_workers=1, thread_name_prefix="project-persistence")
        self.lease = None
        try:
            manifest = json.loads((self.root / "manifest.json").read_text(encoding="utf-8"))
            if (
                manifest.get("format") != "geopy-lepro-project"
                or manifest.get("format_version") != 1
            ):
                raise ProjectError("Unsupported project format; no downgrade was attempted")
            UUID(manifest["project_id"])
            self.manifest = manifest
            self.lease = WriterLease(self.root)
            self._call(self._open)
        except BaseException:
            if hasattr(self, "db"):
                self.worker.submit(self.db.close).result()
            self.worker.shutdown(wait=True)
            if self.lease:
                self.lease.close()
            raise

    def _call(self, function, *args, **kwargs):
        if self.closed:
            raise ProjectError("Project is closed")
        return self.worker.submit(function, *args, **kwargs).result()

    def _open(self):
        self._batch = False
        for child in ("project.sqlite", "manifest.json", "objects", "reports", "recovery"):
            if (self.root / child).is_symlink():
                raise ProjectError("Symlinked project storage is not supported")
        self.db = sqlite3.connect(self.root / "project.sqlite", timeout=5)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.execute("PRAGMA trusted_schema=OFF")
        version = self.db.execute("PRAGMA user_version").fetchone()[0]
        if version > SCHEMA or version < 1:
            self.db.close()
            raise ProjectError("Unsupported database schema; project was not changed")
        if self.db.execute("PRAGMA quick_check").fetchone()[0] != "ok":
            self.db.close()
            raise ProjectError("Database integrity check failed; restore a verified backup")
        if version < SCHEMA:
            try:
                folder = self.root.parent / f"{self.root.stem} Backups"
                snapshot(self.db, self.root, folder / f"pre-migration-{uuid4()}.ngfpack")
                self.db.execute("BEGIN IMMEDIATE")
                for statement in SCHEMA_2.split(";"):
                    if statement.strip():
                        self.db.execute(statement)
                self.fault("migration_before_commit")
                self.db.execute(f"PRAGMA user_version={SCHEMA}")
                self.db.commit()
            except BaseException:
                self.db.rollback()
                self.db.close()
                raise
        self.manifest["schema_version"] = SCHEMA
        atomic_json(self.root / "manifest.json", self.manifest)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA synchronous=FULL")
        if self._read("project") is None and "initial_metadata" in self.manifest:
            self._save(
                "project",
                "project_metadata",
                self.manifest["initial_metadata"],
                0,
                self.author,
                "SI",
            )
        if self._read("design_basis") is None and "initial_basis" in self.manifest:
            self._save(
                "design_basis", "design_basis", self.manifest["initial_basis"], 0, self.author, "SI"
            )
        self._recover()
        self._recover_imports()
        self._recover_design_jobs()
        self._recover_settlement_jobs()
        self._recover_group_jobs()
        self._recover_structural_jobs()
        self._recover_pit_jobs()
        self._recover_static_jobs()
        with self.db:
            self._activity("project_opened", {"path": str(self.root), "schema": SCHEMA})

    def _read(self, key):
        row = self.db.execute("SELECT * FROM records WHERE key=?", (key,)).fetchone()
        if row is None:
            return None
        return DraftRecord(
            row["record_id"],
            row["key"],
            row["kind"],
            row["revision"],
            row["payload"],
            row["execution"],
            row["review"],
            row["freshness"],
            row["created_at"],
            row["updated_at"],
            row["units"],
            row["provenance"],
        )

    def read_record(self, key):
        return self._call(self._read, key)

    @property
    def project_id(self):
        return self.manifest["project_id"]

    def list_records(self):
        return self._call(
            lambda: tuple(
                self._read(row[0])
                for row in self.db.execute("SELECT key FROM records ORDER BY key")
            )
        )

    def _save(self, key, kind, payload, expected_revision, author, units):
        if (kind.startswith("monitor:") or key.startswith("monitor:")) and not getattr(
            self, "_monitor_batch", False
        ):
            raise ProjectError("Monitoring records require the monitoring application workflow")
        if key == "project" and any(
            not str(payload.get(field, "")).strip() for field in ("name", "code")
        ):
            raise ProjectError(
                "Project name and code are required; the saved revision was preserved"
            )
        if (kind.startswith("validation:") or key.startswith("validation:")) and not getattr(
            self, "_validation_batch", False
        ):
            raise ProjectError("Validation history must be appended through Validation & Reviews")
        canonical = ActivitySnapshot.capture(payload).canonical_json
        current = self._read(key)
        revision = current.revision if current else 0
        if revision != expected_revision:
            raise StaleRevision(
                f"'{key}' changed from revision {expected_revision} to {revision}. "
                "Reload before saving; your form was not overwritten."
            )
        record_id = current.record_id if current else str(uuid4())
        timestamp = now()
        provenance = json.dumps(
            {
                "author": author,
                "source": "user draft entry",
                "software_version": __version__,
                "project_id": self.manifest["project_id"],
            }
        )
        with nullcontext() if self._batch else self.db:
            if current:
                changed = self.db.execute(
                    "UPDATE records SET revision=?,payload=?,updated_at=?,provenance=?,units=?,"
                    "review='draft',freshness='current' WHERE record_id=? AND revision=?",
                    (revision + 1, canonical, timestamp, provenance, units, record_id, revision),
                ).rowcount
                if changed != 1:
                    raise StaleRevision("Concurrent record update rejected")
                self.db.execute(
                    "UPDATE activities SET freshness='stale' WHERE record_id=?", (record_id,)
                )
                self._mark_imports_stale(key)
                self._propagate_investigation_stale(key)
            else:
                self.db.execute(
                    "INSERT INTO records VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                    (
                        record_id,
                        key,
                        kind,
                        1,
                        canonical,
                        "queued",
                        "draft",
                        "current",
                        timestamp,
                        timestamp,
                        units,
                        provenance,
                    ),
                )
            if not getattr(self, "_import_batch", False):
                self._qa_invalidate(kind, key)
            self._monitor_invalidate(kind, key)
            saved = self._read(key)
            self.db.execute(
                "INSERT INTO revisions VALUES(?,?,?)",
                (record_id, saved.revision, json.dumps(saved.__dict__)),
            )
            if not getattr(self, "_import_batch", False) and not getattr(
                self, "_workflow_batch", False
            ):
                self._activity(
                    "draft_saved",
                    {"record_key": key, "kind": kind, "payload": payload, "units": units},
                    record_id,
                    saved.revision,
                    author,
                )
            self.fault("save_before_commit")
        return saved

    def save_record(self, key, kind, payload, expected_revision, author, units="SI"):
        return self._call(self._save, key, kind, payload, expected_revision, author, units)

    def save_many(self, entries, author):
        def save():
            if len({entry["key"] for entry in entries}) != len(entries):
                raise ProjectError("Duplicate keys in a draft-save batch")
            for entry in entries:
                current = self._read(entry["key"])
                if (current.revision if current else 0) != entry["expected_revision"]:
                    raise StaleRevision(f"'{entry['key']}' has a newer revision; reload first")
            self._batch = True
            try:
                with self.db:
                    return tuple(
                        self._save(
                            entry["key"],
                            entry["kind"],
                            entry["payload"],
                            entry["expected_revision"],
                            author,
                            entry.get("units", "SI"),
                        )
                        for entry in entries
                    )
            finally:
                self._batch = False

        return self._call(save)

    def _activity(
        self,
        activity_type,
        details,
        record_id=None,
        revision=None,
        author=None,
        execution=ExecutionStatus.SUCCEEDED,
        module="project_storage",
    ):
        project = self._read("project")
        metadata = project.payload if project else self.manifest
        activity = ActivityRecord(
            activity_id=uuid4(),
            project_id=UUID(self.manifest["project_id"]),
            project_code=metadata.get("code", "DRAFT"),
            project_name=metadata.get("name", "Draft project"),
            module=module,
            activity_type=activity_type,
            entity_ids=tuple(item["uuid"] for item in details.get("committed_records", []))
            or (record_id or self.manifest["project_id"],),
            input_revision=str(max(0, (revision or 1) - 1)),
            result_revision=str(revision or 1),
            basis_revision=str(
                self._read("design_basis").revision if self._read("design_basis") else 0
            ),
            method_versions=(("record-storage", "1"),)
            + (
                (("import-validator", details.get("validator_version", "record-validation-1")),)
                if module == "imports"
                else ()
            ),
            configuration_versions=(("schema", str(SCHEMA)),)
            + (
                (
                    ("template", details.get("template_version", "external/unidentified")),
                    ("mapping_sha256", ActivitySnapshot.capture(details.get("config", {})).sha256),
                )
                if module == "imports"
                else ()
            ),
            software_versions=(("GeoPy.lePRO", __version__), ("SQLite", sqlite3.sqlite_version)),
            units=(("Recorded units", details.get("units", "SI / as recorded")),)
            + (
                (
                    (
                        "Source length unit",
                        details.get("config", {}).get("length_unit", "Not confirmed"),
                    ),
                    ("Normalized lengths", "m"),
                    ("Laboratory values", "Explicit per-row result_unit"),
                )
                if module == "imports"
                else ()
            ),
            author=author or self.author,
            completed_at=datetime.now(UTC),
            execution_status=execution,
            review_status=ReviewStatus.DRAFT,
            freshness_status=FreshnessStatus.CURRENT,
            evidence=(
                EvidenceReference(
                    details["attachment_id"],
                    details.get("filename", "Import source"),
                    details["source_sha256"],
                ),
            )
            if details.get("attachment_id") and details.get("source_sha256")
            else (),
            assumptions=("Local attribution is unverified; drafts are not approved records.",),
            warnings=(
                "No engineering calculation, validation or acceptance was performed.",
                "SYNTHETIC project data."
                if metadata.get("synthetic", True)
                else "User-entered draft; completeness and engineering validity "
                "are not established.",
            ),
            unsupported_capabilities=("Production geotechnical calculations are not implemented.",),
            snapshot=ActivitySnapshot.capture(
                {"synthetic": metadata.get("synthetic", True), "details": details}
            ),
            standard_editions=tuple(self._read("design_basis").payload.get("standards", []))
            if self._read("design_basis")
            else ("Not adopted",),
        )
        self.db.execute(
            "INSERT INTO activities VALUES(?,?,?,?,?)",
            (str(activity.activity_id), record_id, revision, encode_activity(activity), "current"),
        )
        return activity

    def activities(self):
        def read():
            return tuple(
                replace(
                    decode_activity(row["payload"]),
                    freshness_status=FreshnessStatus(row["freshness"]),
                )
                for row in self.db.execute("SELECT * FROM activities ORDER BY rowid DESC")
            )

        return self._call(read)

    def add_attachment(self, source, author, cancelled=None):
        return self._call(self._attach, Path(source), author, cancelled)

    def _attach(self, source, author, cancelled):
        check_cancel(cancelled)
        if not source.is_file() or source.is_symlink():
            raise ProjectError("Choose an ordinary source file, not a directory or symlink")
        operation = str(uuid4())
        stage = self.root / "recovery" / f"{operation}.stage"
        journal = self.root / "recovery" / f"attachment-{operation}.json"
        with source.open("rb") as input_file, stage.open("xb") as output:
            for chunk in iter(lambda: input_file.read(1024 * 1024), b""):
                check_cancel(cancelled)
                output.write(chunk)
            output.flush()
            os.fsync(output.fileno())
        info = {
            "operation_id": operation,
            "attachment_id": str(uuid4()),
            "name": source.name,
            "sha256": digest(stage),
            "size": stage.stat().st_size,
            "author": author,
            "created_at": now(),
        }
        atomic_json(journal, info)
        self.fault("attachment_staged")
        self._publish_attachment(info, stage)
        self.fault("attachment_committed")
        journal.unlink()
        return info

    def _publish_attachment(self, info, stage):
        sha = info["sha256"]
        if not re.fullmatch(r"[a-f0-9]{64}", sha):
            raise ProjectError("Invalid recovery attachment hash")
        UUID(info["attachment_id"])
        target = self.root / "objects" / "sha256" / sha[:2] / sha
        target.parent.mkdir(parents=True, exist_ok=True)
        if (
            stage.is_symlink()
            or target.is_symlink()
            or not target.resolve().is_relative_to(self.root)
        ):
            raise ProjectError("Attachment paths must remain in the project without symlinks")
        if target.exists():
            if digest(target) != sha or target.stat().st_size != info["size"]:
                raise ProjectError("Immutable attachment object is damaged")
            stage.unlink(missing_ok=True)
        else:
            if not stage.is_file() or digest(stage) != sha or stage.stat().st_size != info["size"]:
                raise ProjectError("Staged attachment is missing or damaged")
            os.replace(stage, target)
        self.fault("attachment_published")
        with self.db:
            existing = self.db.execute(
                "SELECT 1 FROM attachments WHERE attachment_id=?", (info["attachment_id"],)
            ).fetchone()
            if not existing:
                self.db.execute(
                    "INSERT INTO attachments VALUES(?,?,?,?,?,?,?)",
                    (
                        info["attachment_id"],
                        self.manifest["project_id"],
                        sha,
                        info["name"],
                        info["size"],
                        info["created_at"],
                        info["author"],
                    ),
                )
                self._activity(
                    "attachment_added", dict(info), info["attachment_id"], 1, info["author"]
                )

    def _recover(self):
        for journal in (self.root / "recovery").glob("attachment-*.json"):
            try:
                if journal.is_symlink():
                    raise ProjectError("Symlinked journal rejected")
                info = json.loads(journal.read_text(encoding="utf-8"))
                operation = str(UUID(info["operation_id"]))
                if journal.name != f"attachment-{operation}.json":
                    raise ProjectError("Invalid recovery journal identity")
                stage = self.root / "recovery" / f"{operation}.stage"
                self._publish_attachment(info, stage)
                with self.db:
                    self._activity(
                        "recovered_attachment",
                        {"operation_id": operation, "sha256": info["sha256"], "name": info["name"]},
                    )
                journal.unlink()
            except (OSError, ValueError, KeyError, ProjectError) as exc:
                with self.db:
                    self._activity(
                        "recovery_failed",
                        {
                            "journal": journal.name,
                            "error": str(exc),
                            "warning": "Previous committed data preserved; "
                            "staged evidence retained for review",
                        },
                        execution=ExecutionStatus.FAILED,
                    )
                journal.rename(journal.with_suffix(".failed"))

    def attachments(self):
        return self._call(
            lambda: tuple(dict(row) for row in self.db.execute("SELECT * FROM attachments"))
        )

    def attachment_path(self, attachment_id):
        def read():
            row = self.db.execute(
                "SELECT sha256 FROM attachments WHERE attachment_id=?", (attachment_id,)
            ).fetchone()
            if not row:
                raise ProjectError("Attachment does not exist")
            path = self.root / "objects" / "sha256" / row[0][:2] / row[0]
            if digest(path) != row[0]:
                raise ProjectError("Attachment checksum mismatch")
            return path

        return self._call(read)

    def export_attachment(self, attachment_id, destination):
        if destination is None:
            return None
        source = self.attachment_path(attachment_id)
        target = Path(destination).resolve()
        if target.is_relative_to(self.root):
            raise ProjectError("Export attachment copies outside the immutable project directory")

        def export():
            temporary = None
            try:
                with tempfile.NamedTemporaryFile(
                    dir=target.parent, delete=False, prefix=".attachment-copy-"
                ) as stream:
                    temporary = Path(stream.name)
                    with source.open("rb") as input_file:
                        shutil.copyfileobj(input_file, stream, 1024 * 1024)
                    stream.flush()
                    os.fsync(stream.fileno())
                if digest(temporary) != digest(source):
                    raise ProjectError("Attachment copy verification failed")
                os.replace(temporary, target)
                with self.db:
                    self._activity(
                        "attachment_exported",
                        {
                            "attachment_id": attachment_id,
                            "destination": str(target),
                            "sha256": digest(source),
                        },
                    )
                return target
            finally:
                if temporary:
                    temporary.unlink(missing_ok=True)

        return self._call(export)

    def export_activity_csv(self, destination):
        if destination is None:
            return None
        target = Path(destination).resolve()
        if target.is_relative_to(self.root):
            raise ProjectError("Export register copies outside the project storage directory")
        activities = self.activities()

        def export():
            import csv

            temporary = None
            try:
                with tempfile.NamedTemporaryFile(
                    mode="w",
                    encoding="utf-8-sig",
                    newline="",
                    dir=target.parent,
                    delete=False,
                    prefix=".register-",
                ) as stream:
                    temporary = Path(stream.name)
                    writer = csv.writer(stream)
                    writer.writerow(
                        [
                            "activity_id",
                            "project",
                            "activity",
                            "revision",
                            "time_utc",
                            "author",
                            "execution",
                            "review",
                            "freshness",
                            "warnings",
                            "project_id",
                            "project_code",
                            "module",
                            "entity_ids",
                            "input_revision",
                            "basis_revision",
                            "method_versions",
                            "configuration_versions",
                            "units",
                            "evidence",
                            "snapshot_sha256",
                            "software_versions",
                            "standard_editions",
                        ]
                    )
                    for item in activities:
                        values = (
                            str(item.activity_id),
                            item.project_name,
                            item.activity_type,
                            item.result_revision,
                            item.completed_at.isoformat(),
                            item.author,
                            item.execution_status,
                            item.review_status,
                            item.freshness_status,
                            "; ".join(item.warnings),
                            str(item.project_id),
                            item.project_code,
                            item.module,
                            json.dumps(item.entity_ids),
                            item.input_revision,
                            item.basis_revision,
                            json.dumps(item.method_versions),
                            json.dumps(item.configuration_versions),
                            json.dumps(item.units),
                            json.dumps(
                                [
                                    {
                                        "reference_id": ref.reference_id,
                                        "description": ref.description,
                                        "sha256": ref.content_sha256,
                                    }
                                    for ref in item.evidence
                                ]
                            ),
                            item.snapshot.sha256,
                            json.dumps(item.software_versions),
                            json.dumps(item.standard_editions),
                        )
                        writer.writerow(
                            [
                                "'" + str(value)
                                if str(value).lstrip().startswith(("=", "+", "-", "@"))
                                else str(value)
                                for value in values
                            ]
                        )
                    stream.flush()
                    os.fsync(stream.fileno())
                os.replace(temporary, target)
                return target
            finally:
                if temporary:
                    temporary.unlink(missing_ok=True)

        return self._call(export)

    def backup(self, destination, kind="manual", cancelled=None):
        return self._call(self._backup, destination, kind, cancelled)

    def _backup(self, destination, kind, cancelled):
        if destination is not None:
            self.report_service.list_reports(self.root / "reports")
        result = snapshot(self.db, self.root, destination, cancelled)
        if result is not None:
            with self.db:
                self.db.execute(
                    "INSERT INTO backup_runs VALUES(?,?,?,?)",
                    (str(uuid4()), str(result), kind, now()),
                )
                self._activity(
                    "pack_exported" if kind == "exchange" else "backup_created",
                    {"kind": kind, "destination": str(result), "sha256": digest(result)},
                )
        return result

    def backup_settings(self):
        record = self.read_record("backup_settings")
        return (
            record.payload
            if record
            else {
                "enabled": True,
                "interval_minutes": 15,
                "retain": 10,
                "folder": str(self.root.parent / f"{self.root.stem} Backups"),
            }
        )

    def configure_backups(self, config, expected_revision, author):
        if (
            not 1 <= int(config["interval_minutes"]) <= 1440
            or not 1 <= int(config["retain"]) <= 100
        ):
            raise ProjectError("Backup interval must be 1–1440 minutes; retention 1–100")
        folder = Path(config["folder"]).resolve()
        if folder.is_relative_to(self.root):
            raise ProjectError("Automatic backups must be outside the working project")
        return self.save_record(
            "backup_settings",
            "backup_settings",
            dict(config, folder=str(folder)),
            expected_revision,
            author,
            "not applicable",
        )

    def automatic_backup(self, force=False):
        config = self.backup_settings()

        def run():
            if not config["enabled"]:
                return None
            last = self.db.execute(
                "SELECT created_at FROM backup_runs WHERE kind='automatic' "
                "ORDER BY created_at DESC LIMIT 1"
            ).fetchone()
            if (
                not force
                and last
                and (datetime.now(UTC) - datetime.fromisoformat(last[0])).total_seconds()
                < int(config["interval_minutes"]) * 60
            ):
                return None
            folder = Path(config["folder"]).resolve()
            prefix = f"auto-{self.manifest['project_id']}-"
            result = self._backup(folder / f"{prefix}{uuid4()}.ngfpack", "automatic", None)
            old = self.db.execute(
                "SELECT backup_id,path FROM backup_runs WHERE kind='automatic' "
                "ORDER BY created_at DESC"
            ).fetchall()[int(config["retain"]) :]
            for row in old:
                path = Path(row["path"]).resolve()
                if (
                    path.parent == folder
                    and path.name.startswith(prefix)
                    and path.suffix == ".ngfpack"
                ):
                    path.unlink(missing_ok=True)
                    with self.db:
                        self.db.execute(
                            "DELETE FROM backup_runs WHERE backup_id=?", (row["backup_id"],)
                        )
            return result

        return self._call(run)

    def generate_activity_report(self, activity_id, cancelled=None, format="pdf"):
        def generate():
            row = self.db.execute(
                "SELECT payload,freshness FROM activities WHERE activity_id=?", (str(activity_id),)
            ).fetchone()
            if not row:
                raise ProjectError("Activity does not exist")
            activity = replace(decode_activity(row[0]), freshness_status=FreshnessStatus(row[1]))
            originals = {
                a["attachment_id"]: a for a in self.db.execute("SELECT * FROM attachments")
            }
            bundle_members = []
            for evidence in activity.evidence:
                original = originals.get(evidence.reference_id)
                if original:
                    if original["sha256"] != evidence.content_sha256:
                        raise ProjectError("Evidence identity/hash mismatch")
                    bundle_members.append(
                        EvidenceMember(
                            evidence.reference_id,
                            original["name"],
                            original["sha256"],
                            self.root
                            / "objects"
                            / "sha256"
                            / original["sha256"][:2]
                            / original["sha256"],
                        )
                    )
            issued = self.report_service.list_reports(self.root / "reports")
            revision = 1 + sum(
                item.manifest.activity.activity_id == activity.activity_id for item in issued
            )
            return self.report_service.generate_activity_report(
                self.root / "reports",
                ActivityReportRequest(
                    activity,
                    "As-built QA/QC / draft completion dossier"
                    if activity.module == "quality"
                    else "Offline monitoring / movement and response activity"
                    if activity.module == "monitoring"
                    else "Import activity summary"
                    if activity.module == "imports"
                    else "Static compression test / interpretation activity summary"
                    if activity.module == "static_test"
                    else "Construction installation / concrete activity summary"
                    if activity.module == "construction"
                    else "Experimental low-strain PIT activity"
                    if activity.module == "pit"
                    else "Experimental immediate pile-group analysis"
                    if activity.module == "group"
                    else "Experimental circular structural section analysis"
                    if activity.module == "structural"
                    else "Experimental axial load-settlement analysis"
                    if activity.module == "settlement"
                    else "Pile-design activity summary"
                    if activity.module == "design"
                    else "Investigation / ground-model activity summary"
                    if activity.module in {"investigation", "ground_model"}
                    else "Validation dossier / independent review activity"
                    if activity.module == "validation_reviews"
                    else "Project activity summary",
                    str(revision),
                    format,
                    tuple(bundle_members),
                ),
                cancelled,
            )

        return self._call(generate)

    def list_reports(self):
        return self._call(self.report_service.list_reports, self.root / "reports")

    def export_report(self, report, destination):
        if destination is not None and Path(destination).resolve().is_relative_to(self.root):
            raise ProjectError("Save report copies outside the working project")
        if str(report.manifest.activity.project_id) != self.project_id:
            raise ProjectError("Report belongs to a different project")
        return self._call(self.report_service.export_report, report, destination)

    def close(self):
        if self.closed:
            return

        def finish():
            try:
                with self.db:
                    self._activity("project_closed", {"path": str(self.root)})
                self.db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
            finally:
                self.db.close()

        try:
            self._call(finish)
        finally:
            self.closed = True
            self.worker.shutdown(wait=True)
            self.lease.close()


class LocalProjectGateway:
    def __init__(self, settings_root: Path, report_service, fault=None):
        self.settings_root = Path(settings_root)
        self.report_service = report_service
        self.fault = fault

    def create(self, root, metadata, author):
        root = local_project_path(root)
        if root.exists():
            raise ProjectError("Choose a new project directory; existing contents are preserved")
        if not str(metadata.get("name", "")).strip() or not str(metadata.get("code", "")).strip():
            raise ProjectError("Project name and code are required")
        root.parent.mkdir(parents=True, exist_ok=True)
        stage = root.parent / f".creating-{uuid4()}"
        stage.mkdir()
        try:
            for folder in ("objects/sha256", "reports", "derived", "cache", "recovery"):
                (stage / folder).mkdir(parents=True, exist_ok=True)
            manifest = {
                "format": "geopy-lepro-project",
                "format_version": 1,
                "schema_version": SCHEMA,
                "app_version": __version__,
                "project_id": str(uuid4()),
                "created_at": now(),
                "name": metadata["name"],
                "code": metadata["code"],
                "initial_metadata": dict(metadata),
                "initial_basis": {
                    "coordinate_reference": metadata.get("coordinate_reference", "Unresolved"),
                    "vertical_datum": metadata.get("vertical_datum", "Unresolved"),
                    "authority": metadata.get("authority", "Not established"),
                    "units": metadata.get("units", "SI"),
                    "standards": [],
                    "timezone": "Africa/Lagos",
                    "notes": "Draft; not engineering-approved",
                },
            }
            atomic_json(stage / "manifest.json", manifest)
            with closing(sqlite3.connect(stage / "project.sqlite")) as db:
                db.executescript(SCHEMA_1 + SCHEMA_2 + f"PRAGMA user_version={SCHEMA};")
            publish_new_directory(stage, root)
        finally:
            if stage.exists():
                shutil.rmtree(stage)
        session = self.open(root, author)
        try:
            session._call(lambda: self._created(session))
            return session
        except BaseException:
            session.close()
            raise

    @staticmethod
    def _created(session):
        with session.db:
            session._activity("project_created", {"path": str(session.root), "units": "SI"})

    def open(self, root, author):
        session = SQLiteProjectSession(root, author, self.report_service, self.fault)
        try:
            self._remember(session.root)
        except OSError:
            pass  # An unavailable recent-history directory must not invalidate a valid project.
        return session

    def _remember(self, root):
        old = [item for item in self.recent_projects() if item["path"] != str(root)]
        atomic_json(
            self.settings_root / "recent.json",
            {"projects": [{"path": str(root), "opened_at": now()}, *old][:10]},
        )

    def recent_projects(self):
        path = self.settings_root / "recent.json"
        try:
            entries = json.loads(path.read_text(encoding="utf-8"))["projects"]
            return tuple(
                dict(item, available=(Path(item["path"]) / "manifest.json").is_file())
                for item in entries
            )
        except (OSError, ValueError, KeyError, TypeError):
            return ()

    def restore(self, archive, destination, author, cancelled=None):
        root = restore_package(Path(archive), Path(destination), cancelled)
        session = self.open(root, author)
        try:
            session._call(lambda: self._restored(session, archive))
        finally:
            session.close()
        return root

    @staticmethod
    def _restored(session, archive):
        with session.db:
            session._activity(
                "project_restored",
                {
                    "archive": str(archive),
                    "warning": "Restored as a new directory; historical UUIDs preserved",
                },
            )
