"""Atomic files, crash-released local writer lease and safe project paths."""

import hashlib
import json
import os
import tempfile
from pathlib import Path
from time import sleep

from geopy_lepro.application.projects.contracts import ProjectError, ProjectLocked


def digest(path: Path) -> str:
    result = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            result.update(chunk)
    return result.hexdigest()


def atomic_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    name = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=path.parent, prefix=".pending-", delete=False
        ) as stream:
            name = Path(stream.name)
            json.dump(data, stream, ensure_ascii=False, allow_nan=False, indent=2)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(name, path)
    finally:
        if name:
            name.unlink(missing_ok=True)


def local_project_path(path: Path) -> Path:
    path = Path(path).resolve()
    if str(path).startswith("\\\\"):
        raise ProjectError("Live projects on network/UNC shares are not supported")
    if any(
        part.casefold() in {"onedrive", "dropbox", "google drive"}
        or part.casefold().startswith("onedrive -")
        for part in path.parts
    ):
        raise ProjectError("Choose a local folder outside known active cloud-sync directories")
    if path.suffix.casefold() != ".ngfproj":
        raise ProjectError("A project must be a directory ending in .ngfproj")
    return path


def publish_new_directory(stage: Path, destination: Path):
    """Bound Windows sharing/access interference; never replace an existing project.

    A permanent denial still raises. Unrelated filesystem errors are not retried.
    """
    for attempt in range(6):
        if destination.exists():
            raise FileExistsError("Project destination appeared; existing contents preserved")
        try:
            stage.rename(destination)
            return
        except OSError as exc:
            if getattr(exc, "winerror", None) not in {5, 32, 33} or attempt == 5:
                raise
            sleep(0.05 * 2**attempt)


class WriterLease:
    def __init__(self, root: Path):
        self.stream = (root / ".writer.lock").open("a+b")
        try:
            self.stream.seek(0)
            if not self.stream.read(1):
                self.stream.write(b"0")
                self.stream.flush()
            self.stream.seek(0)
            if os.name == "nt":
                import msvcrt

                msvcrt.locking(self.stream.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(self.stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            self.stream.close()
            raise ProjectLocked(
                "This project already has a writable session. Close it first."
            ) from exc

    def close(self):
        if not self.stream.closed:
            self.stream.close()  # OS releases this lease after normal exit or process death.
