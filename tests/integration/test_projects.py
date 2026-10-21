"""Durability boundaries, including real process death and malicious archives."""

import json
import sqlite3
import subprocess
import sys
import zipfile
from contextlib import closing
from pathlib import Path

import pytest
from pypdf import PdfReader

from geopy_lepro.application.projects.contracts import (
    OperationCancelled,
    ProjectError,
    ProjectLocked,
    StaleRevision,
)
from geopy_lepro.infrastructure.persistence.files import atomic_json, digest
from geopy_lepro.infrastructure.persistence.packages import validate_package
from geopy_lepro.infrastructure.persistence.projects import LocalProjectGateway
from geopy_lepro.infrastructure.reporting import create_report_service


@pytest.fixture
def gateway(tmp_path):
    return LocalProjectGateway(tmp_path / "settings", create_report_service())


def test_project_creation_survives_transient_windows_publish_lock(gateway, tmp_path, monkeypatch):
    rename = Path.rename
    failures = []

    def interrupted(path, target):
        if path.name.startswith(".creating-") and len(failures) < 2:
            failures.append(True)
            error = PermissionError("TEST ONLY sharing interference")
            error.winerror = 32
            raise error
        return rename(path, target)

    monkeypatch.setattr(Path, "rename", interrupted)
    monkeypatch.setattr("geopy_lepro.infrastructure.persistence.files.sleep", lambda _: None)
    s = gateway.create(tmp_path / "SYN-publish.ngfproj", dict(name="SYN", code="SYN"), "TEST")
    try:
        assert s.read_record("project").payload["name"] == "SYN"
        s.generate_activity_report(s.activities()[0].activity_id)
        assert len(failures) == 2
    finally:
        s.close()


def test_permanent_publish_denial_never_creates_success(gateway, tmp_path, monkeypatch):
    target = tmp_path / "SYN-denied.ngfproj"
    original = Path.rename

    def denied(path, destination):
        if path.name.startswith(".creating-"):
            error = PermissionError("TEST ONLY permanent denial")
            error.winerror = 5
            raise error
        return original(path, destination)

    monkeypatch.setattr(Path, "rename", denied)
    monkeypatch.setattr("geopy_lepro.infrastructure.persistence.files.sleep", lambda _: None)
    with pytest.raises(PermissionError):
        gateway.create(target, dict(name="SYN", code="SYN"), "TEST")
    assert not target.exists()
    assert not list(tmp_path.glob(".creating-*"))


@pytest.fixture
def project(gateway, tmp_path):
    session = gateway.create(
        tmp_path / "Synthetic Δ site.ngfproj",
        {
            "name": "Synthetic storage site",
            "code": "SYN-003",
            "synthetic": True,
            "coordinate_reference": "Unresolved",
            "vertical_datum": "Unresolved",
        },
        "Test author",
    )
    yield session
    session.close()


def test_create_save_reopen_uuid_revisions_and_basis(gateway, project):
    original = project.read_record("project")
    basis = project.read_record("design_basis")
    saved = project.save_record(
        "design_basis",
        "design_basis",
        dict(basis.payload, coordinate_reference="Synthetic grid", vertical_datum="Local datum"),
        basis.revision,
        "Tester",
    )
    draft = project.save_record(
        "draft:design", "draft", {"quantity": "650", "units": "mm"}, 0, "Tester", "mm"
    )
    root = project.root
    project.close()
    reopened = gateway.open(root, "Tester")
    try:
        assert reopened.read_record("project").record_id == original.record_id
        assert reopened.read_record("design_basis").revision == saved.revision == 2
        assert reopened.read_record("draft:design").record_id == draft.record_id
        assert reopened.read_record("draft:design").payload["quantity"] == "650"
        assert reopened.read_record("draft:design").review == "draft"
        assert reopened.read_record("draft:design").execution == "queued"
        assert reopened.read_record("design_basis").payload["vertical_datum"] == "Local datum"
        assert "Test" in reopened.read_record("project").provenance
    finally:
        reopened.close()


def test_duplicate_writable_session_refused(gateway, project):
    with pytest.raises(ProjectLocked):
        gateway.open(project.root, "Other user")
    script = """from pathlib import Path
import sys
from geopy_lepro.infrastructure.persistence.projects import LocalProjectGateway
from geopy_lepro.infrastructure.reporting import create_report_service
from geopy_lepro.application.projects.contracts import ProjectLocked
try:
    LocalProjectGateway(Path(sys.argv[2]),create_report_service()).open(Path(sys.argv[1]),'Child')
except ProjectLocked:
    sys.exit(23)
sys.exit(1)
"""
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            script,
            str(project.root),
            str(project.root.parent / "child-settings"),
        ],
        timeout=30,
    )
    assert result.returncode == 23


def test_stale_form_is_rejected_without_lost_update(project):
    record = project.read_record("project")
    project.save_record(
        "project",
        "project_metadata",
        dict(record.payload, name="New name"),
        record.revision,
        "Tester",
    )
    with pytest.raises(StaleRevision):
        project.save_record(
            "project",
            "project_metadata",
            dict(record.payload, name="Stale name"),
            record.revision,
            "Tester",
        )
    assert project.read_record("project").payload["name"] == "New name"


def test_transaction_interruption_rolls_back_whole_batch(project):
    record = project.read_record("project")

    def fault(phase):
        if phase == "save_before_commit":
            raise OSError("Simulated disk-full")

    project.fault = fault
    with pytest.raises(OSError):
        project.save_many(
            [
                {
                    "key": "project",
                    "kind": "project_metadata",
                    "payload": dict(record.payload, name="Uncommitted"),
                    "expected_revision": record.revision,
                },
                {
                    "key": "draft:new",
                    "kind": "draft",
                    "payload": {"note": "Not committed"},
                    "expected_revision": 0,
                },
            ],
            "Tester",
        )
    assert project.read_record("project").revision == record.revision
    assert project.read_record("draft:new") is None


def test_attachment_original_immutable_and_backup_restores_wal(gateway, project, tmp_path):
    source = tmp_path / "source.txt"
    source.write_bytes(b"Synthetic original evidence")
    info = project.add_attachment(source, "Tester")
    source.write_bytes(b"Changed external file")
    assert (
        project.attachment_path(info["attachment_id"]).read_bytes()
        == b"Synthetic original evidence"
    )
    project.save_record("draft:last", "draft", {"note": "Most recent WAL transaction"}, 0, "Tester")
    archive = project.backup(tmp_path / "manual.ngfpack")
    validate_package(archive)
    target = gateway.restore(archive, tmp_path / "Restored.ngfproj", "Tester")
    restored = gateway.open(target, "Tester")
    try:
        assert restored.read_record("draft:last").payload["note"] == "Most recent WAL transaction"
        assert restored.attachments()[0]["sha256"] == info["sha256"]
        assert digest(restored.attachment_path(info["attachment_id"])) == info["sha256"]
    finally:
        restored.close()


@pytest.mark.parametrize(
    "phase", ["attachment_staged", "attachment_published", "attachment_committed"]
)
def test_real_process_death_recovers_attachment_and_releases_lock(
    gateway, project, tmp_path, phase
):
    root = project.root
    project.close()
    source = tmp_path / "crash-evidence.txt"
    source.write_text("Synthetic interrupted evidence", encoding="utf-8")
    script = """import os,sys
from pathlib import Path
from geopy_lepro.infrastructure.persistence.projects import LocalProjectGateway
from geopy_lepro.infrastructure.reporting import create_report_service
def crash(phase):
    if phase==sys.argv[3]: os._exit(73)
g=LocalProjectGateway(Path(sys.argv[4]),create_report_service(),crash)
s=g.open(Path(sys.argv[1]),'Crash fixture')
s.add_attachment(Path(sys.argv[2]),'Crash fixture')
"""
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            script,
            str(root),
            str(source),
            phase,
            str(tmp_path / "child-settings"),
        ],
        timeout=30,
    )
    assert result.returncode == 73
    recovered = gateway.open(root, "Tester")
    try:
        assert len(recovered.attachments()) == 1
        assert (
            recovered.attachment_path(recovered.attachments()[0]["attachment_id"]).read_text()
            == source.read_text()
        )
        assert not list((root / "recovery").glob("attachment-*.json"))
        assert any(a.activity_type == "recovered_attachment" for a in recovered.activities())
    finally:
        recovered.close()


def test_failed_or_cancelled_export_preserves_existing_package(project, tmp_path, monkeypatch):
    target = project.backup(tmp_path / "backup.ngfpack")
    before = target.read_bytes()
    assert project.backup(None) is None
    with pytest.raises(OperationCancelled):
        project.backup(target, cancelled=lambda: True)
    assert target.read_bytes() == before
    import geopy_lepro.infrastructure.persistence.packages as packages

    monkeypatch.setattr(
        packages.os, "replace", lambda *args: (_ for _ in ()).throw(PermissionError("Denied"))
    )
    with pytest.raises(PermissionError):
        project.backup(target)
    assert target.read_bytes() == before


def test_automatic_retention_never_deletes_manual_backups(project, tmp_path):
    folder = tmp_path / "backups"
    project.configure_backups(
        {"enabled": True, "interval_minutes": 1, "retain": 1, "folder": str(folder)}, 0, "Tester"
    )
    manual = project.backup(folder / "manual.ngfpack")
    first = project.automatic_backup(force=True)
    second = project.automatic_backup(force=True)
    assert not first.exists()
    assert second.exists() and manual.exists()
    assert project.automatic_backup() is None


@pytest.mark.parametrize(
    "member",
    [
        "../escape.txt",
        "C:/escape",
        "objects/../escape",
        "objects/CON.txt",
        "objects\\evil",
        "objects/./evil",
    ],
)
def test_archive_traversal_and_windows_aliases_rejected(gateway, tmp_path, member):
    archive = tmp_path / "malicious.ngfpack"
    with zipfile.ZipFile(archive, "w") as package:
        package.writestr(member, "Do not extract")
    destination = tmp_path / "Destination.ngfproj"
    with pytest.raises((ProjectError, KeyError)):
        gateway.restore(archive, destination, "Tester")
    assert not destination.exists()


def test_checksum_tampering_restore_overwrite_and_future_schema_rejected(
    gateway, project, tmp_path
):
    archive = project.backup(tmp_path / "good.ngfpack")
    with pytest.raises(ProjectError, match="new directory"):
        gateway.restore(archive, project.root, "Tester")
    damaged = tmp_path / "bad.ngfpack"
    with zipfile.ZipFile(archive) as old, zipfile.ZipFile(damaged, "w") as new:
        for item in old.infolist():
            new.writestr(
                item.filename, b"Tampered" if item.filename == "manifest.json" else old.read(item)
            )
    with pytest.raises(ProjectError):
        gateway.restore(damaged, tmp_path / "Bad.ngfproj", "Tester")
    root = project.root
    project.close()
    with closing(sqlite3.connect(root / "project.sqlite")) as database:
        database.execute("PRAGMA user_version=999")
    with pytest.raises(ProjectError, match="schema"):
        gateway.open(root, "Tester")


def test_pre_migration_backup_and_transaction_rollback(gateway, project, tmp_path):
    root = project.root
    project.close()
    with closing(sqlite3.connect(root / "project.sqlite")) as database:
        database.executescript(
            "DROP TABLE backup_runs; DROP TABLE settings; PRAGMA user_version=1;"
        )
    manifest = json.loads((root / "manifest.json").read_text())
    atomic_json(root / "manifest.json", dict(manifest, schema_version=1))

    def fault(phase):
        if phase == "migration_before_commit":
            raise OSError("Migration interrupted")

    failing = LocalProjectGateway(tmp_path / "settings", create_report_service(), fault)
    with pytest.raises(OSError):
        failing.open(root, "Tester")
    with closing(sqlite3.connect(root / "project.sqlite")) as database:
        assert database.execute("PRAGMA user_version").fetchone()[0] == 1
        assert not database.execute(
            "SELECT 1 FROM sqlite_master WHERE name='backup_runs'"
        ).fetchone()
    assert list((root.parent / f"{root.stem} Backups").glob("pre-migration-*.ngfpack"))
    migrated = gateway.open(root, "Tester")
    migrated.close()


def test_activity_pdf_stale_status_export_and_csv(project, tmp_path):
    record = project.read_record("project")
    activity = next(
        a
        for a in project.activities()
        if a.activity_type == "draft_saved" and record.record_id in a.entity_ids
    )
    first = project.generate_activity_report(activity.activity_id)
    first_bytes = first.artifact_path.read_bytes()
    project.save_record(
        "project",
        "project_metadata",
        dict(record.payload, name="Synthetic revision 2"),
        record.revision,
        "Tester",
    )
    stale = project.generate_activity_report(activity.activity_id)
    text = " ".join(page.extract_text() for page in PdfReader(stale.artifact_path).pages)
    for expected in (
        str(activity.activity_id),
        "STALE",
        "Test author",
        "SYN-003",
        "No engineering calculation",
    ):
        assert expected in text
    assert first.artifact_path.read_bytes() == first_bytes
    assert project.export_report(stale, None) is None
    target = project.export_report(stale, tmp_path / "activity.pdf")
    assert target.read_bytes() == stale.artifact_path.read_bytes()
    import csv

    register = project.export_activity_csv(tmp_path / "register.csv")
    with register.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    exported = next(row for row in rows if row["activity_id"] == str(activity.activity_id))
    assert exported["project_id"] == str(activity.project_id)
    assert exported["snapshot_sha256"] == activity.snapshot.sha256
    assert exported["basis_revision"] == activity.basis_revision
    assert exported["freshness"] == "stale"
    assert json.loads(exported["units"]) == [list(pair) for pair in activity.units]
