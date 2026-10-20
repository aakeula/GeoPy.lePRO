"""Collect installed license material for the bootstrap bundle; stdlib only.

This inventories installed distributions, not all native code inside their wheels.
It never deletes files. A release still needs a complete binary/dependency audit.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import re
import shutil
import sys
from datetime import UTC, datetime
from importlib import metadata
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DISTRIBUTIONS = (
    "PySide6",
    "PySide6_Essentials",
    "PySide6_Addons",
    "shiboken6",
    "numpy",
    "scipy",
    "reportlab",
    "Pillow",
    "charset-normalizer",
    "openpyxl",
    "et-xmlfile",
    "defusedxml",
    "tzdata",
    "matplotlib",
    "contourpy",
    "cycler",
    "fonttools",
    "kiwisolver",
    "pyparsing",
    "python-dateutil",
    "six",
    "PyInstaller",  # The frozen artifact contains its bootloader.
)


def is_notice_file(path: metadata.PackagePath) -> bool:
    """Include wheel license directories, notices, font licenses and metadata."""
    parts = tuple(part.casefold() for part in path.parts)
    name = parts[-1]
    return (
        name == "metadata"
        or any(part in {"license", "licenses", "licence", "licences"} for part in parts)
        or any(word in name for word in ("license", "licence", "copying", "copyright", "notice"))
        or name.startswith("qt_attribution")
    )


def safe_name(value: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]", "_", value)


def copy_notice(source: Path, destination: Path, output: Path) -> dict[str, str]:
    """Only write under the resolved generated output root, even with symlinks."""
    target = destination.resolve()
    if not target.is_relative_to(output):
        raise ValueError(f"Notice destination escapes output root: {destination}")
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)
    return {
        "path": target.relative_to(output).as_posix(),
        "sha256": hashlib.sha256(target.read_bytes()).hexdigest(),
    }


def collect_notices(output: Path, names: tuple[str, ...]) -> tuple[Path, list[str]]:
    output = output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    issues: list[str] = []
    distributions: list[dict] = []
    for name in names:
        try:
            distribution = metadata.distribution(name)
        except metadata.PackageNotFoundError:
            issues.append(f"Required distribution not installed: {name}")
            continue

        installed_name = distribution.metadata.get("Name", name)
        entry = {
            "name": installed_name,
            "version": distribution.version,
            "license_expression": distribution.metadata.get("License-Expression"),
            "license_metadata": distribution.metadata.get("License"),
            "files": [],
        }
        folder = output / f"{safe_name(installed_name)}-{safe_name(distribution.version)}"
        notice_count = 0
        for path in sorted(distribution.files or (), key=str):
            if not is_notice_file(path):
                continue
            if path.is_absolute() or ".." in path.parts:
                issues.append(f"Unsafe distribution notice path skipped: {name}: {path}")
                continue
            source = Path(distribution.locate_file(path))
            if not source.is_file():
                issues.append(f"Missing installed notice: {name}: {path}")
                continue
            try:
                copied = copy_notice(source, folder.joinpath(*path.parts), output)
            except (OSError, ValueError) as exc:
                issues.append(f"Could not collect {name}: {path}: {exc}")
                continue
            entry["files"].append(copied)
            if path.name.casefold() != "metadata":
                notice_count += 1
        if notice_count == 0:
            issues.append(f"No standalone license/notice files found for {name}")
        distributions.append(entry)

    python_files = []
    runtime_root = Path(sys.base_prefix)
    for filename in ("LICENSE.txt", "LICENSE"):
        source = runtime_root / filename
        if source.is_file():
            try:
                python_files.append(copy_notice(source, output / "Python" / filename, output))
            except (OSError, ValueError) as exc:
                issues.append(f"Could not collect Python license: {exc}")
            break
    if not python_files:
        issues.append("Python runtime LICENSE.txt/LICENSE was not collected")

    manifest = {
        "schema_version": 1,
        "generated_at_utc": datetime.now(UTC).isoformat(),
        "purpose": "Installed license inventory for bootstrap packaging; release audit pending",
        "python": {"version": platform.python_version(), "files": python_files},
        "distributions": distributions,
        "issues": issues,
        "limitations": [
            "Does not resolve licensing obligations or select an application license.",
            "Does not guarantee all third-party native libraries or Qt module notices are present.",
            "Does not supply corresponding source code, an offer, or relinking instructions.",
            "No files are deleted; the manifest lists files collected by this run.",
        ],
    }
    manifest_path = output / "manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=True) + "\n", encoding="utf-8"
    )
    return manifest_path, issues


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=REPOSITORY_ROOT / "output" / "licenses",
        help="Generated destination; relative paths are resolved against the repository root",
    )
    parser.add_argument(
        "--distribution",
        action="append",
        default=[],
        help="Additional installed distribution to inventory (repeatable)",
    )
    args = parser.parse_args()
    output = args.output if args.output.is_absolute() else REPOSITORY_ROOT / args.output
    if output.resolve() == REPOSITORY_ROOT:
        parser.error("The repository root cannot be the generated notice destination")
    names = tuple(dict.fromkeys((*DEFAULT_DISTRIBUTIONS, *args.distribution)))
    manifest, issues = collect_notices(output, names)
    print(f"License manifest: {manifest}")
    for issue in issues:
        print(f"INCOMPLETE: {issue}", file=sys.stderr)
    return 1 if issues else 0


if __name__ == "__main__":
    raise SystemExit(main())
