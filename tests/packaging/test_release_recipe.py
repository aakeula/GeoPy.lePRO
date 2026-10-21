"""Qualification acceptance and distribution metadata fail closed."""

import runpy
import tomllib
from pathlib import Path

from geopy_lepro import __version__

ROOT = Path(__file__).resolve().parents[2]


def test_qualification_requires_current_version_execution_and_runtime():
    accepted = runpy.run_path(str(ROOT / "tools/qualify_release.py"))["accepted"]
    valid = dict(status="passed", version=__version__, frozen=True)
    assert accepted(valid, __version__, True)
    for field, value in (("status", "failed"), ("version", "0.10.0.dev1"), ("frozen", False)):
        assert not accepted(dict(valid, **{field: value}), __version__, True)
    assert not accepted({}, __version__, True)


def test_import_proof_startup_failure_has_failed_evidence(tmp_path, monkeypatch):
    from geopy_lepro import bootstrap

    def denied(output):
        raise PermissionError("TEST ONLY denied project publication")

    monkeypatch.setattr(bootstrap, "_run_import_test", denied)
    assert bootstrap.run_import_test(tmp_path) == 1
    import json

    record = json.loads((tmp_path / "import-test.json").read_text("utf-8"))
    assert record["status"] == "failed" and record["version"] == __version__


def test_release_metadata_and_versioned_bundle_inputs():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text("utf-8"))
    assert project["project"]["version"] == __version__
    version = (ROOT / "packaging/windows/version_info.txt").read_text("utf-8")
    assert f"'ProductVersion', '{__version__}'" in version
    installer = (ROOT / "packaging/windows/installer.iss").read_text("utf-8")
    assert "#error BuildVersion must be supplied" in installer
    assert 'Source: "{#BundleDir}\\*"' in installer
    assert "UninstallDelete" not in installer.replace(
        "wildcard UninstallDelete", "wildcard deletion"
    )
    assert "PrivilegesRequired=lowest" in installer
    assert "ArchitecturesInstallIn64BitMode=x64compatible" in installer
    build = (ROOT / "packaging/windows/build.ps1").read_text("utf-8")
    assert "dist\\$version" in build and "/DBuildVersion=$version" in build
    assert 'build\\$version\\$buildStamp' in build
    assert 'Frozen source mismatch; no installer may be issued' in build


def test_launch_artwork_is_declared_for_wheel_and_windows_bundle():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text("utf-8"))
    assert "resources/images/*.png" in project["tool"]["setuptools"]["package-data"]["geopy_lepro"]
    spec = (ROOT / "packaging/windows/geopy_lepro.spec").read_text("utf-8")
    assert '"geopy_lepro/resources/images"' in spec
    artwork = ROOT / "src/geopy_lepro/resources/images/Launch_Screen_v3.png"
    assert artwork.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")


def test_public_deliverables_are_explicit_and_exclude_managed_projects():
    files = list(runpy.run_path(str(ROOT / "tools/prepare_release.py"))["public_files"]())
    assert files and any(p.suffix == ".xlsx" for p in files)
    assert all(
        ".ngfproj" not in p.parts and "output" not in p.relative_to(ROOT).parts for p in files
    )
    assert not any(p.suffix in {".pdf", ".key", ".db", ".sqlite", ".exe"} for p in files)
