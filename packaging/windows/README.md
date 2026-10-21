# Windows development distribution

The launch-screen update is **0.11.6.dev2**. The version-derived build script now
creates `dist/0.11.6.dev2` and versioned installer/portable outputs, preserving dev1.
The spec includes `geopy_lepro/resources/images/*.png`; resources are accessed via
`importlib.resources` in the installed app. Run the executable with `--startup-test`
and a new output directory for an explicit splash/resource/handover check. Existing
diagnostic flags remain splash-free. See `docs/implementation/Launch_Screen.md` for
actual dev2 checks and limitations. The detailed dev1 qualification below is historical.

## Prompt 11F Windows development distribution — 0.11.6.dev1

Read docs/release/Windows_Qualification.md for build, installation, upgrade/uninstall
and clean-machine reproduction. Read docs/implementation/Prompt_11F_Verification.md
for actual results. The historical commands below qualify their own stage only.
Current classification: unsigned DEMONSTRATION/DEVELOPMENT; no engineering approval.

Use Windows11 x64, Python3.12.14 and requirements.lock in the repository venv.
Run `packaging/windows/build.ps1` from PowerShell. It refreshes editable metadata,
collects notices, freezes from a fresh timestamped work directory into `dist/0.11.6.dev1/GeoPy.lePRO`, stages only public
repository deliverables and compiles the versioned Inno installer. `-InstallerOnly`
recompiles from an existing versioned bundle after documentation changes and repeats
the mandatory source-match gate before compiling.
Run the full checks and tools/verify_frozen_source.py before accepting any artifact.
This pinned recipe is repeatable; byte-identical compiler/ZIP outputs are not claimed.

Compiler: Inno Setup7.1.0 x64 from the official release:
https://github.com/jrsoftware/issrc/releases/download/is-7_1_0/innosetup-7.1.0-x64.exe
Recorded installer SHA256:
0362a383ed217d4c4239b5933866dd96d3eb2102737da92f80f6057a4b40df2f.
Default local compiler: output/build-tools/InnoSetup7/ISCC.exe; override -Compiler.
Verify its provenance before installing a new compiler. Its publisher signature does
not sign GeoPy.lePRO. No signing certificate/private key is present or generated.

Outputs (ignored by Git):
- dist/0.11.6.dev1/GeoPy.lePRO/GeoPy.lePRO.exe (keep complete folder)
- output/release/GeoPy.lePRO-0.11.6.dev1-demo-Setup.exe
- output/release/GeoPy.lePRO-0.11.6.dev1-demo-portable.zip
- output/release/checksums-0.11.6.dev1.json and bundle-0.11.6.dev1.json
- output/release/deliverables-0.11.6.dev1/public-manifest.json

Stable AppId, per-user installation, no wildcard project deletion, external projects
preserved. Test install/reinstall/uninstall on the actual artifact and clean supported
Windows without Python/internet. Development-host evidence cannot satisfy that gate.
Application distribution license/Qt source-offer/replacement obligations remain open.

## Historical spike and module proof commands

# Windows bootstrap packaging proof

Scope: Prompts 1â€“3 development-host proof. Build on Windows x64 with the repository's Python 3.12
virtual environment and tested dependency lock. This proof bundles the Python
runtime, Qt/PySide6, NumPy, SciPy, ReportLab, and its font/data dependencies in a
PyInstaller directory distribution. It is not a production installer.

From PowerShell at the repository root, after installing the locked environment:

```powershell
.\.venv\Scripts\python.exe tools\collect_third_party_notices.py
.\.venv\Scripts\python.exe -m PyInstaller packaging/windows/geopy_lepro.spec --noconfirm
```

The collector writes `output/licenses` with installed package versions, license
texts, Python's runtime license, SHA256 hashes, and a manifest. It never deletes
files. Review any `INCOMPLETE` messages. Build configuration must include this
directory as bundled `licenses` data, alongside THIRD_PARTY_NOTICES.md. The
generated material is a notice inventory; it does not provide corresponding Qt
source, a source offer, or reviewed replacement/relink instructions.

The spec isolates the build PATH and excludes foreign ICU and UCRT/API-set DLLs
that can be collected from unrelated developer tools. Qt uses the native Windows
11 ICU API. Do not copy Poppler/Conda ICU DLLs or replace Windows system files.
See the architecture decisions and verification record for the observed failure
and the import/export evidence behind this rule. MSVC redistributable DLLs needed
by Python, Qt and the numerical libraries remain bundled.

The expected bundle entry point is `dist/GeoPy.lePRO/GeoPy.lePRO.exe`. Keep the
entire directory together; moving only the executable omits its runtime files.
The normal launcher opens the GeoPy.lePRO durable-project desktop:

```powershell
& '.\dist\GeoPy.lePRO\GeoPy.lePRO.exe'
```

Run the local frozen proof and wait for the GUI executable to exit:

```powershell
$proofProcess = Start-Process -FilePath '.\dist\GeoPy.lePRO\GeoPy.lePRO.exe' -ArgumentList '--self-test', 'output/frozen-proof' -WindowStyle Hidden -Wait -PassThru
$proofProcess.ExitCode
Get-Content -LiteralPath 'output/frozen-proof/self-test.json'
```

The self-test runs a synthetic NumPy/SciPy calculation in a spawned process,
creates a Qt window and event loop, generates/registers/exports a diagnostic PDF
through the shared ReportLab pipeline, and previews/renders the PDF using Qt PDF.
It writes JSON evidence, the diagnostic PDF, a PDF-page image, and a desktop
screenshot. The renderer/font path must work from the frozen artifact. This is
deployment evidence only; it is not a geotechnical calculation or engineering
report. Inspect the JSON status and images before recording a successful check.

Run the equivalent source proof when comparing source and frozen behavior:

```powershell
.\.venv\Scripts\python.exe -m geopy_lepro --self-test output/source-proof
```

## Checks still requiring a clean Windows machine

The following are an **unperformed qualification checklist**, not passed tests.
Record Windows version, architecture, user context, artifacts, commands, and
actual results when each is performed:

- Copy the full bundle to a clean supported Windows 11 x64 machine without
  Python, development libraries, or internet; launch as a standard user.
- Confirm Qt starts and the frozen spawned numerical probe completes without
  relying on development-host PATH entries or redistributables that are absent
  from the target machine.
- Generate and preview a PDF with the packaged fonts, save through the native
  destination chooser, reopen it, and inspect provenance, warnings, and legibility.
- Exercise destination-dialog cancellation, existing-file handling, denied
  destinations, interrupted export, and insufficient disk space while preserving
  previous valid artifacts.
- Test a path containing spaces and Unicode, a read-only installation directory,
  1280x720 layout, keyboard navigation, and Windows scaling at 100-200%.
- Check startup time and ordinary app closure; verify no orphaned worker remains.
- Review the actual binary inventory, all required license/attribution material,
  source/offer obligations, and library replacement/relink requirements before
  sharing a release artifact publicly.

Installer creation, code signing, installer signing, project-file associations,
update/uninstall behavior, and production deployment qualification are not
implemented by Prompt 1. Uninstall preserving projects must be qualified when an
installer and project persistence exist. Do not claim a clean-machine pass or
production readiness from a development-host frozen run. See the implementation
verification record for actual checks and blockers.

## Project storage proof

```powershell
$storageProof = Start-Process -FilePath '.\dist\GeoPy.lePRO\GeoPy.lePRO.exe' -ArgumentList '--storage-test', 'output/prompt3-frozen-storage' -WindowStyle Hidden -Wait -PassThru
$storageProof.ExitCode
Get-Content output/prompt3-frozen-storage/storage-test.json
```

Use a fresh evidence directory. This exercises SQLite, writer locking, draft
reopening, immutable attachments, project activity PDF generation/preview and
consistent backup/restore. Run `--self-test` as well to exercise frozen Windows
spawn and numerical dependencies. All checks remain development-host evidence.

## Prompt 4 imports proof

```powershell
$importProof = Start-Process -FilePath '.\dist\GeoPy.lePRO\GeoPy.lePRO.exe' -ArgumentList '--import-test', 'output/prompt4-frozen-import' -WindowStyle Hidden -Wait -PassThru
$importProof.ExitCode
Get-Content output/prompt4-frozen-import/import-test.json
```

This drives the actual XLSX import wizard, uses the bundled synthetic example
sheet with explicit consent, commits the batch, previews PDF and table outputs,
registers/exports PDF/CSV/XLSX and verifies reopen plus backup/restore. Source proof:
`.\.venv\Scripts\python.exe -m geopy_lepro --import-test output/prompt4-source`.
The bundle includes openpyxl, defusedxml, timezone data and eight static templates.
Also run --self-test for Qt/NumPy/spawn/PDF proof. Development-host success is not
clean-machine deployment qualification. See Prompt_4_Verification.md.

## Prompt 5 synthetic investigation proof

The spec now includes Matplotlib's Agg and SVG renderers and Qt SVG preview. Run the same
native investigation workflow in the built bundle:

```powershell
$proofProcess = Start-Process -FilePath '.\dist\GeoPy.lePRO\GeoPy.lePRO.exe' -ArgumentList '--investigation-test', 'output/prompt5-frozen-new' -WindowStyle Hidden -Wait -PassThru
$proofProcess.ExitCode
Get-Content 'output/prompt5-frozen-new/investigation-test.json'
```

This checks the labelled synthetic workflow, five artifact formats and Qt PDF/SVG
previews, project reopening and backup restore. It does not enable live engineering
methods or qualify a clean machine. Keep the complete bundle and its notices.

## Prompt 6 synthetic pile-design proof

```powershell
$pileProof = Start-Process -FilePath '.\dist\GeoPy.lePRO\GeoPy.lePRO.exe' -ArgumentList '--pile-test', 'output/p6-frozen-new' -WindowStyle Hidden -Wait -PassThru
$pileProof.ExitCode
Get-Content output/p6-frozen-new/pile-test.json
```

Use a fresh directory. This exercises the real spawned pure engineering worker,
native Qt workspace and previews, all five report formats, stale revisions,
explicit recalculation, reopening and backup restoration. Also run `--self-test`
for Qt/NumPy/SciPy/PDF and `--investigation-test` for the preceding-stage regression.
These are development-host checks; no engineering or clean-machine acceptance is
implied. Keep Agg and SVG renderers in the bundle.

## Prompt 7 construction proof

```powershell
$constructionProof = Start-Process -FilePath '.\dist\GeoPy.lePRO\GeoPy.lePRO.exe' -ArgumentList '--construction-test', 'output/p7-frozen-new' -WindowStyle Hidden -Wait -PassThru
$constructionProof.ExitCode
Get-Content output/p7-frozen-new/construction-test.json
```

Use a fresh directory. The proof drives installation/ticket/inspection widgets,
five report formats and previews, source-linked paired points, revisions, reopening
and backup restoration. Native file choosers are substituted; manual interaction
remains a separate qualification. Also run the prior pile proof and `--self-test`
to exercise spawned pure workers, Qt, NumPy/SciPy and PDF in the current bundle.
All are development-host software evidence, not engineering or clean-machine acceptance.


## Prompt 8 static compression proof

After refreshing editable package metadata, collecting notices and rebuilding the full
bundle, run its new QtCharts/static workflow in a fresh directory:

```powershell
$staticProof = Start-Process -FilePath '.\dist\GeoPy.lePRO\GeoPy.lePRO.exe' -ArgumentList '--static-test', 'output/p8-frozen-new' -WindowStyle Hidden -Wait -PassThru
$staticProof.ExitCode
Get-Content output/p8-frozen-new/static-test.json
```

Also run `--self-test` for Qt/NumPy/SciPy/PDF and the construction/pile proofs for
preceding-stage regressions. Preserve upstream multiprocessing runtime-hook ordering,
early worker bootstrap and Agg/SVG renderers. This is development-host evidence only.
The static proof uses synthetic records and substituted filename dialogs; independent
engineering acceptance and clean Windows qualification remain pending.


## Prompt 9 as-built QA/QC proof

Refresh metadata/notices and build the complete bundle using the commands above. Run:

```powershell
$qaProof = Start-Process -FilePath '.\dist\GeoPy.lePRO\GeoPy.lePRO.exe' -ArgumentList '--quality-test', 'output/p9-frozen-new' -WindowStyle Hidden -Wait -PassThru
$qaProof.ExitCode
Get-Content output/p9-frozen-new/quality-test.json
```

Use a fresh output directory. This drives explicit survey matching/import, manual data,
profile/evidence review, native plan points, issue lifecycle, five dossier formats,
preview, immutable stale history, reopen/restore. Run --static-test and --self-test for
preceding test/numerical/PDF regressions. Preserve early multiprocessing runtime-hook
ordering. Development-host checks and substituted chooser adapters do not qualify a
clean Windows deployment, manual dialogs or live engineering acceptance.


## Prompt 11A experimental directory build
Preserve the Prompt 10 installer. Build the new unsigned experimental directory separately:

```powershell
.\.venv\Scripts\python.exe -m pip install --no-deps --no-build-isolation -e .
.\.venv\Scripts\python.exe -m PyInstaller packaging/windows/geopy_lepro.spec --noconfirm --distpath dist/p11a --workpath build/p11a
& '.\dist\p11a\GeoPy.lePRO\GeoPy.lePRO.exe' --settlement-test output/p11a-frozen
& '.\dist\p11a\GeoPy.lePRO\GeoPy.lePRO.exe' --self-test output/p11a-frozen-self
```

For GUI executables use Start-Process -WindowStyle Hidden -Wait -PassThru when
recording exit codes. Keep the whole directory together. This stage has no newly
qualified installer; the prior Prompt 10 installer does not include Prompt 11A.
Development-host frozen checks do not qualify clean Windows deployment or engineering use.


## Prompt 11B experimental PIT directory build
Use the repository venv and preserve prior installers/directory builds:

```powershell
.\.venv\Scripts\python.exe -m pip install --no-deps --no-build-isolation -e .
.\.venv\Scripts\python.exe -m PyInstaller packaging/windows/geopy_lepro.spec --noconfirm --distpath dist/p11b --workpath build/p11b
$pit = Start-Process '.\dist\p11b\GeoPy.lePRO\GeoPy.lePRO.exe' -ArgumentList @('--pit-test','output/p11b-frozen') -WindowStyle Hidden -Wait -PassThru
$pit.ExitCode
```

Run --self-test separately for Qt/NumPy/PDF smoke verification. Keep the complete
unsigned directory together. This stage does not issue a new installer or qualify
clean Windows deployment. The prior Prompt 10 installer contains neither 11A nor 11B.
# Prompt11C experimental group directory build

Preserve older installers/directory builds; use the repository venv and a separate output:

```powershell
.\.venv\Scripts\python.exe -m pip install --no-deps --no-build-isolation -e .
.\.venv\Scripts\python.exe -m PyInstaller packaging/windows/geopy_lepro.spec --noconfirm --distpath dist/p11c --workpath build/p11c
$groupProof = Start-Process '.\dist\p11c\GeoPy.lePRO\GeoPy.lePRO.exe' -ArgumentList @('--group-test','output/p11c-frozen-new') -WindowStyle Hidden -Wait -PassThru
$groupProof.ExitCode
```

Run `--self-test` separately for Qt/NumPy/SciPy/PDF/spawn smoke checks and
`--settlement-test` for the11A regression. `--group-test` records genuine application
workflow evidence using SYNTHETIC numerical fixtures, a pending unnamed review,
reports, close/reopen and backup/restore. It does not qualify physical group behaviour,
independent review or a clean Windows deployment. Keep the whole unsigned directory.
The original Prompt10 installer does not contain this stage. No new installer is issued.

## Prompt11D generic circular-section experimental directory

Preserve previous bundles/installers. From the repository venv:

```powershell
.\.venv\Scripts\python.exe -m pip install --no-deps --no-build-isolation -e .
.\.venv\Scripts\python.exe tools/collect_third_party_notices.py
.\.venv\Scripts\python.exe -m PyInstaller packaging/windows/geopy_lepro.spec --noconfirm --distpath dist/p11d --workpath build/p11d
$sectionProof = Start-Process '.\dist\p11d\GeoPy.lePRO\GeoPy.lePRO.exe' -ArgumentList @('--structural-test','output/p11d-frozen-new') -WindowStyle Hidden -Wait -PassThru
$sectionProof.ExitCode
```

Also run `--self-test` and `--group-test` in fresh output directories. The structural
proof exercises the actual Qt editor/drawing/charts, spawned pure worker, numerical
benchmark package with pending unnamed review,6 exports/PDF preview, submission/dossier,
reopen and backup/restore. It verifies software behavior, not code-specific EC2
resistance, independent review or clean Windows deployment. The full unsigned directory
is required; no new installer/signature is issued. The numeric/string Windows version
metadata is0.11.4.dev1 (tuple0,11,4,0). The genuine basis checklist and synthetic fixtures
are included in `Deliverables/Prompt11D` when release evidence is assembled.

