"""Stage only public repository deliverables and hash the exact local distribution.

No projects, signed reviews, output trees or standards originals are inferred/copied.
Reproducible recipe, not a claim of byte-identical compiler outputs or signing.
"""

import argparse
import hashlib
import json
import shutil
import subprocess
import zipfile
from pathlib import Path

from geopy_lepro import __version__

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ("docs", "examples", "src/geopy_lepro/resources/import_templates")
EXTENSIONS = {".md", ".json", ".csv", ".xlsx"}


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def public_files(root=ROOT):
    listed = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
        cwd=root,
        capture_output=True,
        check=True,
    ).stdout
    candidates = {item.decode("utf-8") for item in listed.split(b"\0") if item}
    for folder in PUBLIC:
        for name in sorted(candidates):
            if not name.startswith(folder + "/"):
                continue
            path = root / name
            if path.is_symlink():
                raise ValueError(f"Symlink in release inputs: {path}")
            if path.is_file() and path.suffix.lower() in EXTENSIONS:
                # Confidential files must never be placed in these public roots.
                if any("private" in part.lower() for part in path.relative_to(root).parts):
                    raise ValueError(f"Private evidence is not a deliverable: {path}")
                yield path
    for name in ("README.md", "THIRD_PARTY_NOTICES.md", "requirements.lock"):
        yield root / name


def inventory(folder):
    result = []
    for path in sorted(folder.rglob("*")):
        if path.is_symlink():
            raise ValueError("Symlinks are not supported in distribution artifacts")
        if path.is_file():
            result.append(
                dict(
                    path=path.relative_to(folder).as_posix(),
                    size=path.stat().st_size,
                    sha256=sha256(path),
                )
            )
    return result


def stage(bundle, destination, archive=False):
    bundle, destination = bundle.resolve(), destination.resolve()
    if not (bundle / "GeoPy.lePRO.exe").is_file():
        raise ValueError("Complete frozen bundle required")
    # Keep generated/private evidence out of the source staging roots.
    expected = ROOT / "output" / "release" / ("deliverables-" + __version__)
    if destination != expected.resolve():
        raise ValueError(f"Destination must be {expected}")
    destination.mkdir(parents=True, exist_ok=True)
    sources = list(public_files())
    allowed = {p.relative_to(ROOT).as_posix() for p in sources} | {"public-manifest.json"}
    existing = {
        p.relative_to(destination).as_posix() for p in destination.rglob("*") if p.is_file()
    }
    if existing - allowed:
        raise ValueError("Unexpected old deliverables present; use a fresh version directory")
    for source in sources:
        target = destination / source.relative_to(ROOT)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
    entries = [dict(path=p.relative_to(ROOT).as_posix(), sha256=sha256(p)) for p in sources]
    (destination / "public-manifest.json").write_text(
        json.dumps(
            dict(
                version=__version__,
                classification="DEMONSTRATION/DEVELOPMENT",
                engineering_review="PENDING",
                signing="UNSIGNED",
                clean_windows="NOT PERFORMED",
                files=entries,
            ),
            indent=2,
        ),
        "utf-8",
    )
    release = destination.parent
    manifest = dict(
        version=__version__,
        files=inventory(bundle),
        signing="UNSIGNED",
        clean_windows="NOT PERFORMED",
    )
    (release / f"bundle-{__version__}.json").write_text(json.dumps(manifest, indent=2), "utf-8")
    if archive:
        target = release / f"GeoPy.lePRO-{__version__}-demo-portable.zip"
        pending = target.with_suffix(".pending")
        with zipfile.ZipFile(pending, "w", zipfile.ZIP_DEFLATED) as package:
            for folder, prefix in ((bundle, "GeoPy.lePRO"), (destination, "Deliverables")):
                for entry in inventory(folder):
                    package.write(folder / entry["path"], prefix + "/" + entry["path"])
        pending.replace(target)
        artifacts = [
            target,
            release / f"GeoPy.lePRO-{__version__}-demo-Setup.exe",
            bundle / "GeoPy.lePRO.exe",
        ]
        if not all(p.is_file() for p in artifacts):
            raise ValueError("Installer, portable archive and application must all exist")
        checksums = [dict(path=str(p), size=p.stat().st_size, sha256=sha256(p)) for p in artifacts]
        (release / f"checksums-{__version__}.json").write_text(
            json.dumps(checksums, indent=2), "utf-8"
        )
        print(json.dumps(checksums, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", required=True, type=Path)
    parser.add_argument("--destination", required=True, type=Path)
    parser.add_argument("--archive", action="store_true")
    args = parser.parse_args()
    stage(args.bundle, args.destination, args.archive)
