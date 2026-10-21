# Prompt11F integration and release qualification — 21 October2026

Version0.11.6.dev1. Classification **DEMONSTRATION / DEVELOPMENT**, unsigned.
Read PRD, architecture, staged prompts, actual implementation and prior assessments.
Starting tree was clean, `main` tracking intended private `aakeula/GeoPy.lePRO`, both
at `0c07ce2c4092c509c03fa615d630542fae9f4659`. No unrelated local changes existed.

## Changes and impact

- Version-derived application/installer recipe, versioned build directories, public-only
  deliverables, bundle inventories, portable ZIP and distribution checksums; stable
  per-user AppId and no wildcard user-project deletion. Older artifacts preserved.
- Source/frozen qualification runner checks actual process completion, JSON status,
  application version and runtime identity. It cannot create engineering acceptance.
- Same-pile nonlinear/static compatibility now requires bound persistent design UUID;
  unbound/cross-pile matching geometry is insufficient. Optional binding is checked
  against the current design and included in dependency tracking. Historical inputs
  and reports are not rewritten. Regression covers absent/different/same identities.
- Expanded same-project release journey links design/installation/static/QA/prediction
  by UUID, compares prediction to stored test, changes groundwater, verifies stale
  dependencies/immutable issued artifacts, backs up, closes source and restores every
  record revision/payload/freshness, evidence hash and report hash at a new location.
- Report scope labels updated for new investigation/construction/static/QA activities:
  checks outside an activity no longer imply experimental workspaces are globally absent.
  Capacity result numbers/methods/factors unchanged; added explanation of capacity-only
  scope. Existing issued artifacts preserved. Build-bound review must be reassessed.
- Current module/readiness, standards, review, user/build/backup and clean-machine
  instructions replace conflicting historical availability summaries. Historical stage
  assessments remain attributable to their versions.

## Actual checks (local evidence)

Use `.venv/Scripts/python.exe` from the repository root. Generated evidence is ignored
by Git and is not independent engineering validation. Final results below are updated
only after completion; an absent/unperformed check is not a pass.

| Check | Observed outcome |
|---|---|
| Initial/development full suite |400 passed in856.01s; output/11f-baseline-tests.log; source edits occurred during development, so not a final freeze qualification |
| New identity/recipe cases |6 passed in1.23s |
| Source release/validation/import journeys |Passed; output/11f-source/qualification.json; release241.665s, validation13.994s, import13.459s under concurrent host load |
| Ruff / dependencies |Passed; output/11f-ruff.log; pip check no broken requirements |
| Compilation |src/tests passed. An overbroad initial compileall of tools also traversed ignored node_modules and hit denied cache writes; narrowed to application/test sources, no application syntax failure |
| Reliability |output/11f-reliability/reliability.json: Unicode create/report/reopen, duplicate writer refusal, ENOSPC/denied atomic export injection, unavailable backup path, schema1 backup/upgrade and future-schema non-destructive refusal passed |
| Long directory path |FAILED at283 characters on development host; use short local paths; qualification remains open |
| Source PDF/table audit |11 representative summaries, CSV/XLSX via independent readers, source contact sheets inspected; final frozen audit recorded below |
| Source audit |Tracked plus proposed source files scanned with tools/audit_source.py; no credential-pattern/active-spreadsheet findings at audit time; final staged audit recorded with upload |
| First frozen source match |Detected stale modules after report-label edits; first artifact rejected for final qualification, rebuild required. This failure is retained, not counted as a pass |

## Outstanding engineering and platform gates

No independent reviewer/acceptance has been invented. Every method remains experimental.
Current passing build-specific evidence plus explicit acknowledgement is necessary for
permitted live preliminary execution; failed verification/missing inputs/unsupported
conditions cannot be bypassed. Genuine evidence requirements per method are in
release/Engineering_Validation_Register.md and release/Readiness_Inventory.md.

EC2 edition, National Annex/project provisions, licensed-copy location and structural
reviewer remain pending. Formal structural/cap/detailing and code-factor checks remain
disabled. Calibration data are not independent validation. Typed local names/hashes
are not authenticated signatures. Application distribution terms/Qt source-offer/relink
obligations and code signing remain unresolved.

Clean supported Windows without Python/internet is unavailable: NOT PERFORMED. Exact
reproduction checklist in release/Windows_Qualification.md. Actual disk exhaustion,
power loss, device disconnect, physical/manual high-DPI/accessibility/native-dialog and
Excel desktop qualification remain unperformed. Automated/fault-injected Qt checks
cannot substitute for those observations. Full interactive PRD performance acceptance
is open even when service data-volume tests pass.

## Final source and reliability evidence

- Final full suite: **406 passed in915.29s (15m15s)**, exit0,
  `output/11f-final-tests.log`. Focused report/identity/recipe checks after scope-label
  and build-gate updates: **24 passed in11.10s**, output/11f-final-focused.log.
- Ruff passed; pip check found no broken requirements; src/tests compileall passed.
- QT_SCALE_FACTOR=2: first run10passed/1failed because keyboard test assumed inspector
  initially open. At a smaller logical desktop the dock starts collapsed. Regression
  now checks toggle/restore relative to initial state: **11passed in8.17s**. Actual
  screenshot/navigation diagnostic captured 1440x900,1280x720,1000x650 at DPR2.0.
  Overview1280 screenshot inspected; scrolling/layout remains available. This is
  automated Qt scaling and the illustrative shell, not physical/manual Windows DPI
  acceptance of every persisted module. Native current module proofs remain separate.
- Service workload on shared Windows11 build22621 host:100BH0.211s;20k intervals24.115s;
  2k piles5.281s;22,100 records listed1.198s;50 static setups/600 readings323.112s.
  `output/11f-performance/performance.json`. Concurrent build/tests mean these are not
  isolated PRD latency measurements. No paginated/UI/50-solver target pass is claimed.
- Hardware: Intel64 Family6 Model142 Stepping9,4 logical processors,8,450,076,672 physical
  memory bytes via Windows API. CIM access to exact CPU model/physical cores was denied;
  no hardware name was invented. `output/11f-hardware.json`.
- One GiB of distinct compressible SYNTHETIC attachments: passed create/attach/backup/
  restore/hash checks, `output/11f-performance/attachment-workload.json`. Two512MiB
  attachments, backup40.388s, restore66.665s, peak traced Python allocations202,462,816
  bytes (not total native RAM). The performance.json unperformed1GiB label predates
  this separate follow-up; the attachment-workload result supersedes that skip.
- Incremental freeze retained six stale module bodies despite re-analysis; both
  source-match failures retained in output/11f-first-source-match.json and
  output/11f-final-source-match.json. The first frozen runner was interrupted after
  its self-test, and is **not** final qualification. Build recipe now uses a unique
  fresh work directory and mandatory source match before *any* installer compilation,
  including InstallerOnly. Final evidence uses a separate directory below.

## Windows publication fault discovered during frozen qualification

The matched first clean bundle completed the core integrated journey (200.707s) and
self-test, then failed the next import proof before its normal event loop: Windows
WinError5 denied renaming a newly created project directory. SQLite was explicitly
closed; the cause of the external denial is not proven. The windowed early exception
showed a crash dialog, so that runner was stopped and is not counted as final all-module
qualification. No previous project/result was overwritten.

Project creation now retries only Windows access/sharing codes5/32/33, at bounded
50/100/200/400/800ms delays, refusing any newly appeared destination. Other errors fail
immediately; persistent denial still fails and cleans only the newly owned staging
folder. The import proof records startup failure with exit1/failed JSON instead of
leaving a windowed crash dialog. New tests cover transient interference, permanent
denial/no successful project and failed diagnostic evidence. Storage/packaging/import
regression: **30passed in51.05s**, output/11f-publish-regression.log. Engineering
numerics/method versions unchanged. Final source/bundle evidence below supersedes the
interrupted runner. General physical device/OS failure qualification remains open.

## Final source freeze and packaged journeys

**409passed in783.80s (13m03s)**, `output/11f-release-final-tests.log`, exit0 after the
Windows publication fix. Ruff/pip check/src-tests compileall pass. No engineering
formula, factor or review gate was changed. `output/11f-release-source-match.json`
confirms all180 packaged application modules match final source. Executable SHA256:
`6d66bfaf0c551b1631ce56dd2d29b4157c290b530de16c6908533681507097c7`.
The final freeze uses fresh `build/11f-publish-final`, not the rejected cached payloads.
PyInstaller's optional scipy.special._cdflib hidden-import warning persists; the used
SciPy/numerical paths passed, not every possible SciPy API.

`python tools/qualify_release.py output/11f-release-qualified --executable
 dist/0.11.6.dev1/GeoPy.lePRO/GeoPy.lePRO.exe` with explicit journey order:

| Frozen journey | Exit/status | Seconds |
|---|---|---|
| import |0/passed |24.229 |
| runtime self-test |0/passed |4.513 |
| integrated core / comparison / stale / close-restore |0/passed |218.615 |
| Validation & Reviews |0/passed |12.275 |
| nonlinear settlement |0/passed |28.868 |
| PIT |0/passed |44.441 |
| elastic groups |0/passed |31.933 |
| generic structural sections |0/passed |24.786 |
| monitoring |0/passed |17.827 |
| QA issue lifecycle / dossier |0/passed |24.878 |

`output/11f-release-qualified/qualification.json` records10 successful software
journeys, exact version/frozen identity and all actual process exits. Source flags are
listed in Windows_Qualification.md. The core journey covers A/B/E through real services
with native register/PDF rendering; advanced and monitoring proofs drive their native
editors/charts/activity tools. This is not a manual click-through of every form.
Synthetic local ground/QA acknowledgements do not create independent method approval.
The SPT refusal fixture correctly reports incomplete/no invented N; that is an expected
failed/incomplete activity, not an unnoticed successful SPT correction.

## Final document/export audit

Independent pypdf/Poppler and OOXML/openpyxl/stdlibCSV checks passed **17 representative
PDFs** and **66,368 nonempty table-cell comparisons** across core and six additional
module audit directories. Evidence: output/11f-qualified-report-audit and
output/11f-{validation,settlement,pit,group,structural,monitoring}-qualified-audit.
These compare software exports, not independently validate engineering predictions.
Native Qt preview, central registration and immutable source snapshots are exercised
by the module journeys and report tests. Applicable PDF/CSV/XLSX/PNG/SVG/ZIP are tested;
unsupported activity formats remain unavailable rather than fabricated.

Rendered first/middle/last representative pages were visually inspected for project,
imports, investigation/SPT/stress, ground review, capacity, construction, static tests,
QA/dossier, comparison, validation, settlement, PIT, groups, structural and monitoring.
Updated scope labels, repeated table headings, units, provenance/status/fonts and page
flow remain readable with no sampled clipping. Some final provenance pages are sparse.
Stored plots inspected for axes/signs, legends and scenarios, including stress/static/
QA/group/section/PIT/monitoring/nonlinear response. Many sensitivity variants make
legends dense; SVG permits zoom. A suspected settlement-footer crop in resized tool
preview was checked against its full-resolution crop: complete text is intact.
No all-page/every possible user dataset or physical printer/Excel acceptance is claimed.

## Distribution evidence locations

Installer: output/release/GeoPy.lePRO-0.11.6.dev1-demo-Setup.exe.
Portable: output/release/GeoPy.lePRO-0.11.6.dev1-demo-portable.zip.
Exact final hashes: output/release/checksums-0.11.6.dev1.json; full bundled file inventory:
output/release/bundle-0.11.6.dev1.json. Keep the whole application folder together.
The local installer qualification record is output/11f-installer-evidence.json; its
actual outcomes are appended after installation. Bundled documentation records the
state at compilation; the repository verification record and local JSON are the final
post-install evidence. No release tag, public distribution or GitHub Release is issued.

Clean-machine availability probe found no Get-VM/VBoxManage/vmrun command and no clean
guest image/remote executor was supplied. It does not claim an exhaustive inventory
of every possible host hypervisor. Clean supported offline Windows remains unperformed.

## Actual installer qualification and final classification

Inno7.1.0 compilation passed in76.750s. Per-user install into the isolated workspace
qualification directory, version0.11.6.dev1/HKCU registration and Start menu shortcut
passed. All**1,306 runtime files** and**101 public deliverables** matched their staged
hashes. Installed --self-test and --monitoring-test passed (5.919s and18.127s), including
Qt/numerics/PDF, actual workspace, observations, reports, reopen and backup/restore.
Same-version reinstall exit0 preserved all49 unregistered synthetic project/report files.
Uninstall exit0 removed registered program/registration and preserved those49 exact
file hashes plus the external backup. Local test copy was uninstalled; portable bundle
and installers remain available. Cross-version installer upgrade on a clean machine is
still unperformed; schema migration and recovery tests are separate evidence.

Evidence: output/11f-installer-evidence.json,11f-installed-workflows.log,
11f-preserved-user-files.json and install/reinstall/uninstall logs. First installer
attempt stopped before installation because a sandbox-owned secure temporary backup
was unreadable by the desktop account. An explicitly synthetic export copy was written
with normal destination inheritance; original permissions/data unchanged. This is test
account separation, not a permission bypass or weakening of confidential project storage.
The public synthetic copy is output/SYNTHETIC-11F-user-readable.ngfpack (SHA256
`e67cc0adee69fc282f8df528ed98e0ec02671d7bdd709a24abc44b911255afba`).

Exact distribution artifacts, kept locally and excluded from Git:

| Artifact | Bytes | SHA256 |
|---|---|---|
| GeoPy.lePRO-0.11.6.dev1-demo-Setup.exe |75823104 |47b471d37af9e93cafd9f38f746fe1d7f33ec31d7c1f39cda299ed87d55776b5 |
| GeoPy.lePRO-0.11.6.dev1-demo-portable.zip |115070132 |47ca879d34017b41ede01d57be4ddf355cd604a84406c4efcec8823268bc7873 |
| GeoPy.lePRO.exe |14470049 |6d66bfaf0c551b1631ce56dd2d29b4157c290b530de16c6908533681507097c7 |

Both application and installer Authenticode status **NotSigned**. No signing key,
application licence or standards adoption was invented. Source plus proposed files
(350previously tracked,359candidates) passed final sensitive-pattern/type/source-root
review; current42 task logs also had no credential-pattern hits. Logs can contain paths
and remain local/ignored; this is not proof that every possible private log is redacted.
No confidential datasets or genuine signed reviews are staged. Archives/import guards,
formula injection defenses, immutable reports and validation/review gates retain their
passed regression evidence.

Final classification remains **DEMONSTRATION / DEVELOPMENT**. Ready for bounded
engineering evaluation and collection of genuine review evidence, not formal reviewed
use or production. Outstanding production gates: independent scope/version/build and
representative external engineering acceptance; adopted standard profiles/structural
basis; clean offline Windows; physical accessibility/native-dialog/DPI and interactive
performance qualification; long-path failure; signing and distribution obligations.
Commit/push verification is recorded separately after final source review; no tags,
GitHub Releases, visibility changes or force pushes are authorized or performed.
