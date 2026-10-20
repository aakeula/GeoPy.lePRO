# Prompt 1 verification record

Date: 17 October 2026 (Africa/Lagos). Scope: repository bootstrap and deployment
proof only, with the standing instruction and mandatory activity-report amendment.

## Environment inspected

- Windows 11 x64, platform string `Windows-11-10.0.22621-SP0`, AMD64.
- Bundled CPython 3.12.14, MSC v.1944 64 bit; initially no `python`, `py`, `pip`
  or `uv` executable on PATH. Git and Node were available.
- Created an isolated `.venv` from the bundled Python runtime; did not modify
  that runtime. Build, runtime and test dependencies are pinned in
  `requirements.lock`. Direct dependencies are in `pyproject.toml`.
- PySide6/Qt/Shiboken 6.10.2, NumPy 2.3.5, SciPy 1.16.3, ReportLab 4.4.9,
  PyInstaller 6.19.0. Full versions and compatibility references are in
  `docs/architecture/dependencies.md`. Actual installed Requires-Python and
  dependency metadata were captured in `output/dependency-metadata.json`.
- Initial sandbox network access was denied. Approved network access reached
  PyPI. Installation encountered a transient full drive, then a large-wheel
  timeout and an intermittent index response. Space subsequently became
  available; downloads succeeded with an extended timeout and no pip cache.
  Qt was installed from the downloaded wheels in `tmp/wheels`. No unrelated
  user files were deleted to recover space.

## Created scope

The `src/geopy_lepro` modular monolith separates domain/engineering, application
contracts, infrastructure adapters and desktop presentation. `bootstrap.py` is
the composition root. Guarded source/GUI/frozen entry points call
`freeze_support()` before parsing arguments or importing Qt.

The minimal Qt Widgets window identifies GeoPy.lePRO and every unavailable
engineering/project capability. A synthetic dimensionless NumPy/SciPy probe is
the only numerical operation; the production method registry is empty. This is
deployment evidence, not independent engineering validation.

The bootstrap diagnostic captures an immutable activity snapshot and provenance,
generates a draft PDF in a background worker with cancellation, and stores the
PDF/manifest under a unique report ID in a file-backed diagnostic register. The
window lists reports, previews PDF using QtPdf/QtPdfWidgets and exports copies
through native Save As. The diagnostic register is separate from future SQLite
engineering projects. No project create/open/save workflow is implemented.

Shared contracts preserve activity/project/entity IDs, revisions, method and
configuration versions, units, author attribution, independent execution/review/
freshness states, assumptions, warnings, evidence, source-snapshot SHA-256,
generation time, report ID, renderer version and artifact SHA-256. Export verifies
the captured artifact and uses a staged, checksum-verified atomic replacement;
it never invokes the renderer or numerical probe. Prior registered artifacts are
retained. The renderer currently supports the bootstrap provider only.

Original specifications remain under `document`; all three requested `docs`
copies were compared by SHA-256 and are byte-identical. Added repository rules,
architecture/dependency decisions, limitations and third-party notices. No
application distribution license was invented.

## Completed development-host checks

| Check | Actual result |
| --- | --- |
| Fresh isolated environment and editable install | Completed with the pinned dependencies |
| Reapply `requirements.lock` with `--no-index --no-deps` | All 24 exact pins matched the installed environment; this was not a second fresh-machine install |
| `python -m pip check` | No broken requirements |
| `python -m pytest -q` | **31 passed**, final run 11.03 seconds |
| `python -m ruff check .` | Passed |
| `python -m ruff format --check .` | Passed, 28 Python files |
| `python -m compileall -q src tests tools packaging/windows/launcher.py` | Passed |
| `git diff --check` | Passed; repository has no initial commit, so new files remain untracked |
| `python tools/collect_third_party_notices.py` | Completed, zero inventory issues; 10 distributions plus Python runtime license |
| `python -m geopy_lepro --self-test output/source-proof` | Exit 0; JSON status `passed` |
| Source Qt/PDF visual inspection | Window screenshot plus all 3 PDF pages inspected; no clipped text or orphan diagnostic headings after fixes |

The tests cover deterministic numerical values, serializable immutable snapshots,
Windows spawn, a fresh interpreter with no loaded Qt modules, empty production
capabilities, dependency boundaries, import side effects and freeze-support
ordering. Reporting tests exercise a real activity-to-PDF/register/export path,
required provenance/status text, stale source labels, hash verification,
cancellation, partial renderer/disk-full failures, denied paths, interrupted
overwrite and preservation of old artifacts. UI tests use actual widgets,
background worker signals and an actual loaded Qt PDF document. Native dialog
return values/modal waits are substituted to test chosen paths/cancellation;
these are not a human interaction test of the Windows destination chooser.

Source proof evidence is in `output/source-proof/self-test.json`, with a desktop
screenshot, a PDF preview image, `bootstrap-diagnostic.pdf` and immutable registered
PDFs/manifests. Latest source proof: Qt 6.10.2; numerical sum 10; linear solution
approximately [2, 3]; residual 1.7763568394002505e-15; PDF 3 pages; Qt event-loop
exit 0. Repeating the proof retains earlier reports rather than overwriting them.

## Windows packaging proof

The PyInstaller one-folder build includes Python, Qt Widgets/PDF, NumPy/SciPy
native libraries, ReportLab/Pillow, Vera TrueType fonts, distribution version
metadata, THIRD_PARTY_NOTICES and the generated `licenses` inventory. The expected
launch path is `dist/GeoPy.lePRO/GeoPy.lePRO.exe`. Keep the full folder together.

The first Windows build completed, but its frozen runtime check **failed** with
`ImportError: DLL load failed while importing QtCore: The specified procedure
could not be found.` The frozen NumPy/SciPy spawned worker had already succeeded.
The failed evidence is retained in `output/frozen-proof/self-test.json`.

PE inspection traced the failure to the build host's PATH: PyInstaller collected
`icuuc.dll`/`icudt78.dll` from the bundled tool runtime's Poppler directory, plus
foreign UCRT/API-set shims from its libheif directory. QtCore requires 20
unversioned ICU symbols; Poppler ICU exported none, whereas Windows System32's
ICU exported all 20. The Microsoft runtime DLLs were also checked; this was an
ICU ABI mismatch rather than a reason to change the Python/Qt baseline.

The spec now isolates build PATH and excludes the foreign ICU/UCRT/API-set
copies, preserving required MSVC redistributables and using Windows 11's OS APIs.
No Windows system files were modified.

### Corrected bundle: passed on the development host

The corrected build completed and the windowed executable returned **exit 0**
from `--self-test output/frozen-proof-final`. Its child environment contained
only Windows System32 on PATH, with PYTHONHOME, PYTHONPATH, QT_PLUGIN_PATH and
QT_QPA_PLATFORM_PLUGIN_PATH cleared. The JSON reports `frozen: true`,
`status: passed` and `clean_machine_test: NOT PERFORMED`.

- Frozen spawned NumPy/SciPy probe succeeded with sum 10 and solution
  approximately [2, 3]; residual 1.7763568394002505e-15.
- Qt 6.10.2 initialized a real Widgets window and event loop, exit 0.
- The frozen ReportLab renderer created a 3-page PDF with bundled Vera fonts,
  version metadata, provenance, warnings and draft status. Registration and
  export succeeded; Qt PDF loaded and rendered it.
- Inspected the frozen window screenshot and all three PDF pages, rendered
  independently by the bundled Poppler tool. Text, headings, hashes and status
  labels were readable, with no clipping or orphan headings.
- Final bundle inventory: **403 files, 247,276,332 bytes** (about 236 MiB).
  No foreign ICU/UCRT/API-set DLLs remain in its runtime root.
- `output/windows-bundle-manifest.json` inventories every file's size/SHA-256.
  Canonical inventory SHA-256:
  `53400d40c90a41211ba85ddc82ff56f259d5728a02750ee2500330d7220d87fe`.
- Executable SHA-256:
  `a4ed526d367aa0b080ea02842a300df596caa6ccc157eeb3f281a7e5c8a204fe`.
  The executable alone does not identify a directory bundle; the inventory
  captures the DLL correction as well.
- Frozen PDF SHA-256:
  `bfb17550856c94619bc0259b7b588501564f92bd94055416def872a20fd8c8bd`.
  A verified byte-identical export is provided at
  `output/pdf/GeoPy.lePRO_Bootstrap_Proof.pdf`; this copy did not rerun a renderer
  or numerical calculation.

The evidence directory contains `self-test.json`, `desktop.png`, `pdf-preview.png`,
the exported PDF and its immutable registered PDF/manifest. The initial failed
proof remains separate for traceability.

PyInstaller emits an optional hidden-import warning for
`scipy.special._cdflib`, plus conditional/platform/optional dependencies in
`build/geopy_lepro/warn-geopy_lepro.txt`. Build success alone does not establish
that every NumPy/SciPy API is packaged. The frozen proof only qualifies the
specific imported numerical and reporting paths exercised here.

## Unperformed release qualification

No clean Windows VM or separate clean physical machine was available. AC-01 and
AC-19 clean-machine/offline qualification are **not passed**. Network access was
not disabled on the development host. A stripped PATH is still a development-host
check, and cannot establish absence of installed redistributables/libraries.

The clean Windows checklist in `packaging/windows/README.md` remains to be
performed: no installed Python/developer runtimes, internet disconnected,
standard-user launch, read-only installation, native destination chooser and
overwrite prompts, physical disk-full/interruption behavior, DPI/keyboard/display
checks, startup performance and absence of orphan workers. Automated injected
failure tests do not replace those machine checks.

No Windows installer, code/installer signing, project associations or uninstall
qualification is included in this stage. Distribution licensing/Qt source-offer
and replacement obligations require a complete binary audit before public release;
the notice inventory does not complete that audit. There is no independently
validated geotechnical method and no claim of production readiness.

## Prompt 2 readiness

**Ready for Prompt 2.** The runnable source app, tested dependency baseline,
headless numerical boundary, reporting foundation and corrected local Windows
packaging proof are established. No active blocker remains for building the
interface shell. Prompt 2 must preserve these boundaries and honest unsupported
states; reporting providers/formats must accompany subsequent project activities.
Clean-machine and release qualification remain explicit later gates, not passed
checks or reasons to enable unvalidated engineering methods.
