# Windows qualification and reproduction — 0.11.6.dev1

Classification: unsigned demonstration/development. **Clean-machine test NOT PERFORMED**.
Windows 11 x64 is the intended platform. Normal installed use bundles Python, Qt,
NumPy/SciPy, ReportLab, fonts, SQLite, templates and migrations; no separate developer
runtime or network should be required. Development-host execution is separate evidence.

## Reproducible build recipe

Use Windows 11 x64, Python 3.12.14 and the repository `.venv` from `requirements.lock`.
From PowerShell at the source root:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.lock
.\.venv\Scripts\python.exe -m pip install --no-deps --no-build-isolation -e .
.\.venv\Scripts\python.exe -m pytest -o faulthandler_timeout=120
.\.venv\Scripts\python.exe -m ruff check .
.\packaging\windows\build.ps1
```

The compiler is pinned Inno Setup 7.1.0; provenance/hash and override instructions are
in `packaging/windows/README.md`. It is a build dependency only. The script derives
application/installer names from package version, uses versioned dist and fresh timestamped work directories,
stages only repository documentation/public examples/templates and generates full bundle
and distribution checksums. Keep older artifacts. `-InstallerOnly` recompiles from an
already verified bundle after updating public documents; it repeats the source-match gate.
`tools/verify_frozen_source.py` must match that bundle to final source before qualification.

This is a repeatable pinned recipe, not a bit-for-bit determinism claim: compiler/ZIP
timestamps, host SDK/native libraries and signatures can change artifact bytes. Record
the actual source commit, environment, compiler and produced hashes for each run.

## Install, upgrade, launch, uninstall

1. Verify `output/release/checksums-0.11.6.dev1.json` through a trusted channel. The
   installer and executable are unsigned; compiler publisher signatures do not sign them.
2. Run `GeoPy.lePRO-0.11.6.dev1-demo-Setup.exe` as a standard user. Default destination:
   `%LOCALAPPDATA%\Programs\GeoPy.lePRO Demo`. Use the Start menu shortcut. Keep the
   entire one-folder portable bundle together if using the ZIP instead.
3. Store projects in a short, writable, local directory outside the installation and
   active sync/network folders. Back up before upgrade. Preserve the original package;
   restore to a new directory to test it. Newer incompatible formats refuse opening;
   supported schema migrations create a backup before changing the database.
4. Installer uses the stable demonstration AppId for upgrades, not a different project
   identity. Uninstall removes registered application files/shortcuts, with no wildcard
   project deletion. Projects/settings outside the install directory survive. Do not
   keep confidential files inside the application directory.

## Clean-machine procedure (outstanding)

Record operator/date, Windows build/x64, CPU/RAM/disk, standard-user account, display/DPI,
artifact checksums and signature status. Use a new Windows 11 VM with **no Python,
developer tools or internet**, record network disconnection, and take a VM snapshot.

1. Copy verified installer and public sample materials through offline media. Install
   without admin elevation, inspect shortcut/HKCU metadata and launch it from Start.
2. Run the installed `GeoPy.lePRO.exe --self-test C:\GeoPyQA\self` using `Start-Process
   -WindowStyle Hidden -Wait -PassThru`. Require exit 0 and `self-test.json` status passed,
   frozen true, correct version, successful spawned diagnostic and Qt/PDF rendering.
3. Run each `--release-test`, `--import-test`, `--validation-test`, `--settlement-test`,
   `--pit-test`, `--group-test`, `--structural-test`, `--monitoring-test` into fresh short
   directories. Capture exit/JSON/screenshots. These remain synthetic numerical workflows.
   `tools/qualify_release.py` automates these only on a developer host; do not install
   Python in the clean VM merely to run that orchestrator.
4. Manually follow User_Guide and module guides. Inspect Generate/Preview/Save As in every
   workspace. Test chooser cancellation, overwrite refusal/approval, denied destination,
   missing removable drive and an isolated disk quota/full test volume. Kill an in-progress
   import/worker/export in the VM, reopen and inspect preserved old results and recovery.
5. Back up, close the app, restore to a new location; verify IDs, raw evidence hashes,
   results, report artifacts and history. Try a second writable session and a newer-format
   project. Exercise Unicode paths, 1280x720 and 1440x900, physical Windows 100/150/200%
   scaling, keyboard-only navigation, focus/labels, scrolling and accessibility tools.
6. Reinstall/upgrade then uninstall; confirm external project/evidence/backup hashes
   survive. Inspect orphaned processes. Measure startup/navigation/large-table/cancellation
   targets on the documented PRD workload/hardware; distinguish service and UI timing.

Any failed/missing step remains an outstanding gate. Do not change `NOT PERFORMED` to
passed because the development-host tests succeeded. Actual disk exhaustion, power loss,
physical disconnect, assistive tools and Excel desktop require separate observations.

## Security and distribution limitations

No credentials, keys, local databases or private evidence belong in VCS/distribution.
Public fixtures are synthetic or permitted primary-reference numerical examples. Source
audits scan tracked and proposed files, not just `.gitignore`. Imports never execute
macros/formulas/external links; projects are data, not executable plugins/pickle.
Backup restoration validates paths, checksums and expanded-size bounds; spreadsheets
escape formula prefixes. Logs are local and may include diagnostic paths: inspect/redact
before sharing; no automatic upload. Local names are attribution, not authenticated
signatures; hashes establish integrity, not reviewer authenticity. No standards texts
or genuine signed reviews are distributed. Notices are bundled, while application
distribution terms and Qt source/offer/replacement obligations still require review.
