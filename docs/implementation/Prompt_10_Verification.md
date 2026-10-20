# Prompt 10 verification — 19 October 2026

## Release classification

GeoPy.lePRO 0.10.0.dev1 is an unsigned SYNTHETIC demonstration. No engineering
method gate or formal standards-factor allowlist was enabled. Named independent
engineering reviewer and representative field acceptance remain pending, as previously
acknowledged by the user. It is not yet an engineering-review release or production.

## Implemented and resolved

- Central project/basis/register activities now have PDF/CSV/XLSX; meaningful stored
  plot activities have PNG/SVG. Capability-aware central format selection, ZIP manifest
  preview, accurate generated-format/status feedback, and Show saved folder are wired.
- Evidence ZIP uses the common atomic register. It includes a PDF summary and immutable
  activity manifest, streams explicitly referenced originals with checksum verification,
  and lists unresolved references. 512MiB/member, 2GiB total, 10,000 members. No archive
  extraction, external-link/formula/macro execution or silent evidence inference.
- Long spreadsheet cells exposed a real defect: openpyxl/Excel silently truncated
  nested evidence strings. Shared CSV/XLSX now segment values above 30,000 UTF-16 code
  units into a Long cell values table. Chunks <=12,000 Unicode characters, location,
  order/count and per-chunk formula-escape flag allow exact reconstruction. Regression
  tests reconstruct long astral Unicode evidence without losing a character.
- A 121-page QA PDF was reduced to 33 pages by explicit bounded cell excerpts. Full
  values remain in snapshot and lossless structured exports. Summary notices are visible;
  warnings/provenance outside summary cells remain mandatory. No calculation reruns.
- Performance probes exposed all-pairs interval validation and repeated whole-register QA
  invalidation. A grouped sorted interval check now matches independent pairwise cases;
  transactional batch invalidation runs once. Current new-row imports no longer repeat
  the same QA scan for every inserted row. Rollback still restores the old state.
- Full UI tests exposed an automatic-backup/Save As race. One foreground operation now
  queues visibly behind an active automatic backup, and executes on backup success or
  failure. Additional actions remain blocked explicitly. Two deterministic regression
  cases verify the queued report bytes. The timer responsiveness test now requires a
  timer event while the job is active, rather than an arbitrary minimum job duration.
- Added app icon and prerelease Windows version metadata; pinned PyInstaller one-folder
  build and Inno Setup 7.1.0 per-user installer/Start menu shortcut, notices and guides.
  Early frozen multiprocessing dispatch remains before Qt runtime hooks.

## Actual commands and evidence

Use repository .venv/Scripts/python.exe. Logs below are local evidence, not independent
engineering validation. Earlier failing runs are retained; only final logs qualify the
final payload. Final installation/uninstallation outcomes are recorded in the appended
qualification section and output JSON, not inferred from a successful compiler exit.

| Command/check | Actual outcome/evidence |
|---|---|
| `python -m pytest tests/reports tests/integration/test_projects.py -q` | 35 passed in25.58s, initial reporting/storage check |
| focused import/report checks | 23 passed in44.59s, output/p10-import-report-focused.log |
| queued Save As/storage UI regression | 8 passed in47.96s, output/p10-save-race-regression.log |
| full suite before final queue regression additions | 251 passed in442.47s, output/p10-release-pytest.log |
| final full suite | See output/p10-qualified-pytest.log and appended result |
| `python -m ruff check .`, format, compileall, pip check | See final checks log; no fabricated pass if not recorded |
| `python -m geopy_lepro --release-test output/p10-frozen-journey` frozen equivalent | Passed: one project, 12 workflow steps, 50 exported format artifacts and PDF for39 activity kinds; backup/restore preserves identity and dossier |
| `GeoPy.lePRO.exe --self-test output/p10-frozen-self` | Passed: frozenTrue, bundled Python3.12.14, Qt event loop/PDF preview, spawned NumPy/SciPy diagnostic; Qt-free numerical worker |
| `python tools/audit_release_exports.py ...` | Independent pypdf/Poppler/OOXML/stdlibCSV/openpyxl readers passed9 representative PDF and9 workbook/CSV pairs; output/p10-frozen-document-audit |
| current source versus frozen archive | All115 packaged Python modules matched compiled current source, output/p10-frozen-source-match.json; rechecked after final build |
| `python tools/reliability_probe.py output/p10-reliability-qualified` | Unicode create/report/reopen; duplicate writer refused; injected ENOSPC/denied export preserved prior bytes; non-directory backup destination refused; schema1 premigration backup and future-schema non-destructive refusal passed |
| actual long-directory creation | FAILED at293 characters on host (WinError3); short local paths required; long-path qualification open |
| source metadata/install/notices | Local editable metadata installed; pinned dependency inventory generated output/licenses/manifest.json without incomplete notices |
| PyInstaller | output/p10-qualified-pyinstaller.log; final frozen archive match required |
| Inno compilation | output/p10-installer-build.log then final recompile log; signing NOT implied |
| initial per-user installer | Exit0, log: privilegesNone, administrativeNo, x64Yes; HKCU entry and Start menu target verified in output/p10-install-registration.json |

### Single-project workflow and snapshot audit

Create synthetic project -> six CSV datasets through real import service -> SPT raw/
refusal profile -> local model/water submit/check/approve -> hydrostatic stress ->
explicit synthetic axial design -> installation matching same design geometry ->
concrete ledger/reconciliation -> static setup/readings/settings/interpretation ->
distinct Cartesian design/survey points -> QA issue assigned and kept open -> draft
incomplete dossier -> all applicable exports -> backup and restore same identity.

Composition-root diagnostic uses real application/persistence/worker services and actual
native report register/QtPDF rendering. It does NOT claim a fully manual click-through
of every form or native chooser. Module UI tests and previous stage desktop proof logs
supply additional control-level evidence; manual high-DPI/native-dialog acceptance remains open.

Independent workbook checks against immutable register snapshots passed for effective
stress61kPa, preliminary unfactored resistance334.800749509145kN, placed volume8m3,
synthetic static intersection51.041666666666664kN (the same-pile 0.5m/4m fixture),
and radial deviation0.04999999999999431m. These are synthetic software checks. The
separate original static arithmetic benchmark remains90kN for its 0.6m/10m fixture.
See output/p10-frozen-journey/snapshot-value-audit.json and engineering benchmark tests.

### Visual inspection scope

Rendered grayscale first/middle/last representative pages for project/basis, imports,
investigation/stress, ground review, design, construction, static and QA (also SPT).
Agent inspected page contact sheets: headings repeat, status/units/provenance remain
legible, sampled page content has no visible clipping; QA summary is33pages. No claim
of inspecting every page of all39 activity-kind reports. Some final provenance pages
are sparse. PDFs are table/text summaries; figures are separate PNG/SVG supplements.
Viewed stress/static/QA figures: scenario, depth/axis conventions, units, legends and
revision/status captions visible. A human print/physical-DPI/grayscale acceptance review
of all plot styles remains outstanding. Desktop Excel and third-party desktop PDF GUI
opening were NOT performed; independent parsers and Poppler/Qt rendering were used.

### Performance and recovery

Windows11x64 22621, Python3.12.14. CIM hardware discovery was denied by the execution
environment; no validated hardware baseline is claimed. Concurrent development tools
ran during these measurements; do not generalize them to end-user hardware.

Final service workload:100 boreholes0.20796s;20,000 soil intervals19.88706s;
2,000 design piles4.35539s; reading22,100 records0.84731s. output/p10-performance-final/
performance.json. This is not the <=2s paginated UI target or full PRD performance pass.
1GiB attachment workload, cold startup/navigation and cancellation latency
against the complete documented dataset remain unperformed. Limited free disk space
and unqualified host hardware do not justify fabricating those passes.

The original slow20,000-interval validation was terminated after several minutes.
Reopening preserved100 committed boreholes, no partial interval batch, and recorded an
interrupted attempt: output/p10-performance/interruption-recovery.json. A second slower
pre-batch-invalidation attempt was also terminated. Existing tests include actual worker
exit/process-death recovery plus transaction/export fault injection. Injected ENOSPC is
not physical disk exhaustion; a non-directory backup fixture is not a physical disconnect.

## Remaining release gates

- Clean supported Windows11x64 VM without Python/network: install, all supported
  workflows, upgrade, uninstall and restore UNPERFORMED. Development-host PATH isolation
  is supporting evidence only. No clean-machine or production-ready claim.
- Independent engineering reviewer, licensed/adopted standards applicability/factor
  authorization and field benchmark acceptance PENDING. All numerical methods synthetic.
- App and installer unsigned. Code-signing ownership/certificates not supplied.
- Distribution/licensing model and dependency obligations unresolved, notably QtCharts
  GPL/commercial terms and Qt source/relink requirements. Inventory is not clearance.
- Physical 200% scaling, keyboard/accessibility/native chooser/manual export audit and
  complete PRD reference workload remain unqualified; long host directory paths fail.
- CSV uses labelled table sections rather than separate named files per table. Full
  diagram/section/monitoring/integrity/structural/settlement capability remains unavailable.

Recommended next stage: close qualification/engineering/licensing gates, improve trained
operator workflows and large-table pagination, and validate a clean Windows deployment
before enabling live engineering methods or adding more solvers.

## Final qualification results (development host)

- Final complete suite:253 passed in457.72s. Ruff check passed;148 files formatted;
  compileall on src passed; pip check reports no broken requirements. A broader
  compileall over tools/node_modules failed on read-only third-party cache folders;
  it was narrowed to owned source, not counted as a successful broad compile.
- Normal `python -m geopy_lepro` entry point remained running after3s with no early
  exit; the isolated empty start-window process was terminated by the probe. This
  is not a measured cold-start or manual user-interaction acceptance pass.
- Final build source match:115 packaged modules match current source; installed copy
  match independently verified. App/installer signatures:NotSigned. Runtime inventory
  includes1296 files with SHA256/size in output/release/application-files-sha256.json.
- Installed final runtime, working from an empty directory with PATH only System32
  and no PYTHONHOME/PYTHONPATH: `--release-test output/p10-installed-final` passed,
 50 format exports,39 activity-kind PDFs and same-project backup/restore. Installed
  `--self-test output/p10-installed-self` passed Qt/NumPy/SciPy/ReportLab and PDF preview.
  This remains development-host evidence, not a clean-machine pass.
- Per-user installation and in-place reinstallation both exit0. HKCU registration
  and real Start menu shortcut point to the isolated installed executable. Logs show
  user privilegesNone, administrative installNo,64-bitYes. This is a same-version
  payload replacement test, not a historical-version installer migration claim.
- Additional workload:50 draft static setups and600 committed readings,262.197s on
  the22100-record project. No50-test solver/UI timing claim. Hardware environment:
  Intel64 Family6 Model142 Stepping9;4 logical processors. CIM model/RAM discovery
  denied.1GiB original/object/restore test skipped with4.4GB free plus ongoing builds;
  insufficient conservative headroom. Performance targets remain unqualified.
- Uninstall/project-preservation and final package digest outcomes are delivered
  separately in Qualification_Final.json; do not infer them from these earlier checks.

## Final supplemental outcomes

The1GiB check was subsequently performed after confirming the actual runtime size:
two distinct512MiB compressible SYNTHETIC files,1,073,741,824 original bytes preserved.
Create/attach12.888s and13.850s; backup48.307s; restore55.583s. Peak traced Python
allocations202,464,322bytes (not total native process RAM). Restored50 static setups
and22,100 imported records remain present. Original copied bytes/hashes verified.
This supersedes the earlier conservative free-space skip; full UI timing targets
remain unqualified. See attachment-workload.json and Qualification_Final.json.

Final installer reinstallation exit0. Final uninstallation exit0; app executable,
Start menu shortcut and HKCU registration removed. The unregistered synthetic project
inside the installation remains readable with the same UUID/code, as does the external
installed-workflow project;89 immutable registered artifacts still verify.
Qt scale-factor2 shell captures passed with device pixel ratio2.0; physical Windows
200%/manual operator qualification remains unperformed. The final installed/runtime
byte hashes match the1296-file frozen distribution and115 archived source modules.

Final release supplemental JSON and evidence are authoritative for tests completed
after the installer documentation was staged. The installer bundles the same tested
application runtime; external deliverables include these last qualification outcomes.
