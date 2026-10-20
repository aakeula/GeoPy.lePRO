"""Consistent .ngfpack snapshots and bounded, checksum-verified restoration."""

import json
import os
import shutil
import sqlite3
import stat
import tempfile
import zipfile
from contextlib import closing
from pathlib import Path, PurePosixPath

from geopy_lepro.application.projects.contracts import OperationCancelled, ProjectError

from .files import atomic_json, digest, local_project_path

MAX_FILES = 10000
MAX_BYTES = 2 * 1024**3
MAX_FILE_BYTES = 512 * 1024**2


def check_cancel(cancelled):
    if cancelled and cancelled():
        raise OperationCancelled("Operation cancelled; previous valid files were preserved")


def safe_member(name):
    path = PurePosixPath(name)
    if (
        not name
        or "\\" in name
        or ":" in name
        or any(char in name for char in '<>"|?*')
        or any(ord(char) < 32 for char in name)
        or path.is_absolute()
        or any(
            part in {"", ".", ".."}
            or part.endswith((".", " "))
            or part.split(".")[0].upper()
            in {
                "CON",
                "PRN",
                "AUX",
                "NUL",
                *[f"COM{x}" for x in range(1, 10)],
                *[f"LPT{x}" for x in range(1, 10)],
            }
            for part in name.split("/")
        )
    ):
        raise ProjectError(f"Unsafe archive path: {name}")
    if name not in {"manifest.json", "project.sqlite", "package.json"} and path.parts[0] not in {
        "objects",
        "reports",
        "derived",
    }:
        raise ProjectError(f"Unsupported archive member: {name}")
    return path


def snapshot(connection, root: Path, destination: Path | None, cancelled=None):
    if destination is None:
        return None
    destination = Path(destination).resolve()
    if destination.is_relative_to(root.resolve()):
        raise ProjectError("Store backups/exchange packages outside the working project")
    destination.parent.mkdir(parents=True, exist_ok=True)
    check_cancel(cancelled)
    with tempfile.TemporaryDirectory(prefix=".ngfpack-", dir=destination.parent) as name:
        stage = Path(name)
        database = stage / "project.sqlite"
        with closing(sqlite3.connect(database)) as target:
            connection.backup(target)
            target.execute("PRAGMA journal_mode=DELETE")
        paths = {"project.sqlite": database, "manifest.json": root / "manifest.json"}
        for row in connection.execute("SELECT sha256 FROM attachments"):
            sha = row[0]
            source = root / "objects" / "sha256" / sha[:2] / sha
            if not source.is_file() or digest(source) != sha:
                raise ProjectError(f"Attachment missing or damaged: {sha}")
            paths[source.relative_to(root).as_posix()] = source
        # Only published report directories are included, never .pending operations.
        for folder in (root / "reports").iterdir():
            if folder.is_dir() and not folder.name.startswith("."):
                for source in folder.rglob("*"):
                    if source.is_symlink():
                        raise ProjectError("Symlinked project content is not supported")
                    if source.is_file():
                        paths[source.relative_to(root).as_posix()] = source
        entries = []
        total = 0
        for member, source in paths.items():
            safe_member(member)
            if source.is_symlink() or not source.resolve().is_relative_to(
                root if member != "project.sqlite" else stage
            ):
                raise ProjectError("Project content escapes its storage directory")
            size = source.stat().st_size
            total += size
            if size > MAX_FILE_BYTES or total > MAX_BYTES or len(paths) > MAX_FILES:
                raise ProjectError("Snapshot exceeds the documented bootstrap package limits")
            entries.append({"path": member, "size": size, "sha256": digest(source)})
        inventory = {"format": "geopy-lepro-ngfpack", "version": 1, "files": entries}
        archive = stage / "snapshot.ngfpack"
        with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as package:
            package.writestr("package.json", json.dumps(inventory))
            for member, source in paths.items():
                check_cancel(cancelled)
                package.write(source, member)
        with archive.open("r+b") as stream:
            os.fsync(stream.fileno())
        validate_package(archive)
        check_cancel(cancelled)
        os.replace(archive, destination)
    return destination


def validate_package(archive: Path):
    with zipfile.ZipFile(archive) as package:
        infos = package.infolist()
        if len(infos) > MAX_FILES + 1 or sum(i.file_size for i in infos) > MAX_BYTES + 1024**2:
            raise ProjectError("Archive exceeds file-count/expanded-size limits")
        names = set()
        for info in infos:
            safe_member(info.filename)
            key = info.filename.casefold()
            if (
                key in names
                or info.is_dir()
                or info.flag_bits & 1
                or stat.S_ISLNK(info.external_attr >> 16)
            ):
                raise ProjectError("Duplicate, directory or symlink archive entries are rejected")
            names.add(key)
            if info.file_size > MAX_FILE_BYTES:
                raise ProjectError("Archive member exceeds expanded-size limit")
        info = package.getinfo("package.json")
        if info.file_size > 1024**2:
            raise ProjectError("Package inventory is too large")
        inventory = json.loads(package.read(info))
        if inventory.get("format") != "geopy-lepro-ngfpack" or inventory.get("version") != 1:
            raise ProjectError("Unsupported exchange-package format")
        files = inventory["files"]
        declared = [item["path"] for item in files]
        if len(set(x.casefold() for x in declared)) != len(declared):
            raise ProjectError("Duplicate inventory paths")
        if set(declared) | {"package.json"} != {i.filename for i in infos}:
            raise ProjectError("Archive members differ from checksum inventory")
        if not {"manifest.json", "project.sqlite"}.issubset(declared):
            raise ProjectError("Required project files are missing")
        for item in files:
            safe_member(item["path"])
            info = package.getinfo(item["path"])
            if info.file_size != item["size"]:
                raise ProjectError("Archive size differs from inventory")
            import hashlib

            sha = hashlib.sha256()
            with package.open(info) as stream:
                for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                    sha.update(chunk)
            if sha.hexdigest() != item["sha256"]:
                raise ProjectError(f"Archive checksum mismatch: {item['path']}")
        return inventory


def restore_package(archive: Path, destination: Path, cancelled=None):
    destination = local_project_path(destination)
    if destination.exists():
        raise ProjectError("Restore to a new directory; existing projects are never overwritten")
    inventory = validate_package(archive)
    check_cancel(cancelled)
    stage = Path(tempfile.mkdtemp(prefix=".restore-", dir=destination.parent))
    try:
        with zipfile.ZipFile(archive) as package:
            for item in inventory["files"]:
                check_cancel(cancelled)
                target = stage.joinpath(*safe_member(item["path"]).parts)
                if not target.resolve().is_relative_to(stage.resolve()):
                    raise ProjectError("Archive path escaped staging")
                target.parent.mkdir(parents=True, exist_ok=True)
                with package.open(item["path"]) as source, target.open("xb") as output:
                    shutil.copyfileobj(source, output, 1024 * 1024)
                    output.flush()
                    os.fsync(output.fileno())
                if target.stat().st_size != item["size"] or digest(target) != item["sha256"]:
                    raise ProjectError("Restored checksum mismatch")
        with closing(sqlite3.connect(stage / "project.sqlite")) as database:
            database.execute("PRAGMA trusted_schema=OFF")
            if database.execute("PRAGMA user_version").fetchone()[0] not in {1, 2}:
                raise ProjectError("Unsupported restored schema; original package preserved")
            if database.execute("PRAGMA quick_check").fetchone()[0] != "ok":
                raise ProjectError("Restored database integrity check failed")
            if database.execute("PRAGMA foreign_key_check").fetchone():
                raise ProjectError("Restored database references are inconsistent")
            for sha, size in database.execute("SELECT sha256,size FROM attachments"):
                if (
                    not isinstance(sha, str)
                    or len(sha) != 64
                    or any(c not in "0123456789abcdef" for c in sha)
                ):
                    raise ProjectError("Invalid attachment object reference")
                original = stage / "objects" / "sha256" / sha[:2] / sha
                if (
                    not original.is_file()
                    or original.stat().st_size != size
                    or digest(original) != sha
                ):
                    raise ProjectError("Restored attachment references are incomplete")
        for folder in ("objects/sha256", "reports", "derived", "cache", "recovery"):
            (stage / folder).mkdir(parents=True, exist_ok=True)
        manifest = json.loads((stage / "manifest.json").read_text(encoding="utf-8"))
        if manifest.get("format") != "geopy-lepro-project" or manifest.get("format_version") != 1:
            raise ProjectError("Unsupported project manifest")
        from uuid import UUID

        UUID(manifest["project_id"])
        manifest["restored_from_sha256"] = digest(Path(archive))
        atomic_json(stage / "manifest.json", manifest)
        check_cancel(cancelled)
        stage.rename(destination)
        return destination
    finally:
        if stage.exists():
            shutil.rmtree(stage)
