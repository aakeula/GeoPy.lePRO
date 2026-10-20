"""Local filesystem/recovery checks; distinguishes injected and actual failures."""

import errno
import json
import sqlite3
from pathlib import Path
from unittest.mock import patch

from geopy_lepro.application.projects.contracts import ProjectError, ProjectLocked
from geopy_lepro.infrastructure.persistence.projects import LocalProjectGateway
from geopy_lepro.infrastructure.reporting import create_report_service


def run(out):
    out.mkdir(parents=True, exist_ok=True)
    gateway = LocalProjectGateway(out / "settings", create_report_service())
    evidence = dict(
        checks={},
        actual_disk_exhaustion="NOT PERFORMED",
        physical_device_disconnect="NOT PERFORMED",
    )
    long_root = out / ("long-a" + "a" * 65) / ("long-b" + "b" * 65) / ("long-c" + "c" * 65)
    try:
        long_root.mkdir(parents=True, exist_ok=True)
        evidence["checks"]["long_directory_creation"] = "passed OS creation only"
    except OSError as exc:
        evidence["checks"]["long_directory_creation"] = dict(
            status="FAILED on development host",
            characters=len(str(long_root.resolve())),
            error=str(exc),
            consequence="Use a shorter local path; long-path qualification remains blocked",
        )
    root = out / ("SYN-" + chr(0xE9) + chr(0x3A9) + ".ngfproj")
    session = gateway.create(root, dict(name="SYN Unicode", code="SYN10", synthetic=True), "SYN")
    try:
        try:
            gateway.open(root, "Second writer")
            raise AssertionError("Duplicate writer accepted")
        except ProjectLocked:
            evidence["checks"]["duplicate_writer"] = "passed"
        report = session.generate_activity_report(session.activities()[0].activity_id)
        target = out / "prior.pdf"
        target.write_bytes(b"prior-valid-copy")
        for fault in (
            OSError(errno.ENOSPC, "SYN injected disk full"),
            PermissionError("SYN injected denied access"),
        ):
            with patch(
                "geopy_lepro.infrastructure.reporting.artifact_registry.os.replace",
                side_effect=fault,
            ):
                try:
                    session.export_report(report, target)
                    raise AssertionError("Injected failure not raised")
                except OSError:
                    pass
            assert target.read_bytes() == b"prior-valid-copy"
        evidence["checks"]["disk_full_denied_export"] = (
            "passed fault injection; prior bytes preserved"
        )
        (out / "missing-device").write_text("SYN unavailable-directory fixture")
        try:
            session.backup(out / "missing-device" / "backup.ngfpack")
            raise AssertionError("Unavailable destination accepted")
        except (FileNotFoundError, NotADirectoryError, FileExistsError):
            evidence["checks"]["unavailable_backup"] = "passed non-directory destination fixture"
    finally:
        session.close()
    session = gateway.open(root, "SYN reopen")
    assert session.read_record("project").payload["name"] == "SYN Unicode"
    session.close()
    evidence["checks"]["unicode_create_report_reopen"] = "passed"
    with sqlite3.connect(root / "project.sqlite") as db:
        db.executescript("DROP TABLE backup_runs; DROP TABLE settings; PRAGMA user_version=1;")
    manifest = json.loads((root / "manifest.json").read_text())
    manifest["schema_version"] = 1
    (root / "manifest.json").write_text(json.dumps(manifest))
    session = gateway.open(root, "SYN upgrade")
    session.close()
    assert list((root.parent / (root.stem + " Backups")).glob("pre-migration-*.ngfpack"))
    evidence["checks"]["schema_upgrade"] = (
        "passed synthetic schema1; automatic pre-migration backup"
    )
    with sqlite3.connect(root / "project.sqlite") as db:
        db.execute("PRAGMA user_version=999")
    before = (root / "project.sqlite").read_bytes()
    try:
        gateway.open(root, "SYN incompatible")
        raise AssertionError("Future schema accepted")
    except ProjectError:
        pass
    assert before == (root / "project.sqlite").read_bytes()
    evidence["checks"]["future_schema_non_destructive"] = "passed"
    (out / "reliability.json").write_text(json.dumps(evidence, indent=2), "utf-8")


if __name__ == "__main__":
    import sys

    run(Path(sys.argv[1]))
