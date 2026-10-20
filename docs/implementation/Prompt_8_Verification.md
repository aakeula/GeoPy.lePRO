# Prompt 8 â€” static axial compression implementation and verification

Date: 2026-10-19. Development host: Windows x64, repository Python3.12 virtual
environment. Version0.8.0.dev1. Read PRD, architecture, build prompts, AGENTS.md and
existing workflows. Implemented only top-down static axial compression. Named
independent reviewer/validation evidence promised by the user is **still pending**.
No live numerical method or foundation certification was enabled.

## Baseline and scope

Before implementation, `.\.venv\Scripts\python.exe -m pytest -q
 tests/integration/test_pile_workflows.py tests/integration/test_construction.py`
completed **20 passed in64.54s**. This exercises pile design, construction records,
revisions and reports. Existing project save/reopen/backup paths remain reused.

Added test register/setup/calibration, original CSV/XLSX/manual readings, import
preview/validation and explicit exclusions, immutable processing decisions and
spawned jobs. Four individually documented methods: Davisson (metric4mm and
customary0.15in profiles), Chin-Kondner extrapolation, De Beer fitted yield, explicit
diameter fraction. Observed maximum load never substitutes for capacity. Configured
project checks, method outcome, execution completeness and engineering acceptance
are separate. Stored compatible design references have no invented settlement solver.
Reviewed findings can create a draft design revision while retaining history.

Pure engineering modules contain formulas; application uses storage/file/executor
ports; infrastructure handles files, atomic persistence and report rendering.
Original unit/sign basis is captured with each reading. Source changes stale dependent
results, and explicit revalidation/recalculation preserves originals. Historical
source snapshots now read the exact requested revision, fixing a shared provenance bug.
Interrupted jobs recover without a reentrant database-worker deadlock. A common
revision-reason field no longer falsely blocks recalculation as an unsaved setup edit.

## Benchmarks and focused checks

Methods/sources/applicability are recorded in
[method dossier](../engineering/methods/Static_Tests_v1.md), established before kernels;
[algebra ledger](../engineering/validation/Static_Test_benchmarks_v1.md) documents
independent equation identities. FHWA2006 metric4mm and GEC8April2007 customary0.15in
are intentionally distinct. Automated arithmetic is not independent engineering acceptance.

Predeclared absolute tolerances, rel0: load1e-7kN, movement1e-8mm, time1e-6s,
regression coefficients1e-10 and dimensionless diagnostics1e-9. Expected values include
Davisson88.1/90kN, Chin100kN, De Beer100kN and diameter criterion150kN for their separate
algebraic fixtures; hold0.5mm/min and1.660964047443681mm/log cycle. Tests cover unit
conventions, missing/disagreeing gauges, no intersection, invalid/unstable regression,
branches, irregular time/holds, explicit corrections/exclusions and unsupported live scope.

Final focused command:
`.\.venv\Scripts\python.exe -m pytest -q tests/engineering_benchmarks/test_static_tests.py tests/integration/test_static_workflows.py`
â€” **33 passed in21.52s**. Includes real spawn/progress cancellation, changed-in-flight
inputs discarding numerical results, atomic import/result rollback, interrupted-job
recovery, old-unit preservation, exact historical source revision, reviewed finding to
draft design, all report formats, cancelled/denied/interrupted/overwrite exports,
reopening and backup restoration. Prior focused runs25/29 also passed; one new test
initially used an incorrect normalized-key name, corrected to `raw_gauges_mm`.

## Full regression and final source checks

`.\.venv\Scripts\python.exe -m pytest -q` completed **220 passed in379.68s**.
Four further tests were added after that run collected its tests; all four pass in
the final33-test focused run above (actual in-flight cancellation/source-change and
three missing/inconsistent-level/instrument cases). Current collection is224 tests;
the full run plus final focused run cover all224, without claiming a single224-test
full invocation. The final domain level-validation change was covered by that final
focused run and the frozen proof. Final lint, formatting and compilation passed:
`ruff check .`, `ruff format --check .` (126 files), `compileall -q src tests`.
`pip check` reports no broken requirements. No automated blocking failure remains.

## Observed native source desktop

`python -m geopy_lepro --static-test output/p8-source-proof4` exited0 and recorded
**passed**, version0.8.0.dev1. Drives actual setup/calibration attachment, template
Save As, XLSX wizard, manual append, processing, stage charts and zoom/reset, local
review and central registration. Saves all five formats, previews via Qt and renders
the22-page PDF. Confirms stageS2 chart's three points exactly match stored specifications;
worker reports `qt_loaded:false`, event loop remained active. Synthetic observed150kN,
31.5mm maximum,2mm residual, Davisson90kN and explicit diameter criterion30kN match stored
outputs. Explicit exclusion/rerun retains13 raw rows with12 processed; previous activity
hash remains unchanged and stale. Reopen/backup restoration pass.

Visually inspected source result screen, PDF first/last pages and six-panel figure:
legible axes, explicit units/conventions, provenance, warnings and status. Outer generic
placeholder inspector is distinct from the actual static-test register. Source proof
attempts1â€“3 were diagnostic failures (Qt form argument type, stage series segmentation,
revision-reason comparison); fixed and retained as evidence, never called successful.

The automated UI test repeats the complete native journey. Filename chooser adapters
are substituted; this is not manual native-dialog operation. Manual dialog cancellation,
physical scaling/accessibility and large workload performance remain unperformed.
Normal `python -m geopy_lepro` remained running for3seconds; only that smoke-test process
was terminated. The full proof supplies the actual widget/event-loop evidence.

## Packaging and final verification

Editable metadata refreshed with `pip install --no-build-isolation --no-deps -e .`.
`tools/collect_third_party_notices.py` generated the current license inventory.
`pip check`, `ruff check .`, `ruff format --check .` and `compileall -q src tests`
passed. No new external Python dependency was installed. QtCharts is newly exercised
from the existing PySide6 Addons distribution; module-specific commercial/GPLv3 terms
and upstream deprecation are recorded in THIRD_PARTY_NOTICES.md. No distribution license
was selected or release clearance claimed.

## Frozen development-host results

`.\.venv\Scripts\python.exe -m PyInstaller packaging/windows/geopy_lepro.spec --noconfirm`
completed successfully in214.95s; log `output/p8-build.log`. Existing early
multiprocessing bootstrap ordering and Agg/SVG collection were preserved. A recursive
compiled-code comparison confirmed the archived domain, processing, UI, service,
persistence and proof modules match final source. Bundled THIRD_PARTY_NOTICES.md
matches the final QtCharts-specific inventory.

With process-local PATH restricted to Windows System32 and PYTHONPATH/QT_PLUGIN_PATH
cleared, hidden `Start-Process -Wait -PassThru` checks all exited0 and reported
**passed**, `frozen:true`, version0.8.0.dev1:

- `--static-test output/p8-frozen-final`: new QtCharts interface, source-consistent
  numerical values, worker Qt-free,20 event-loop ticks,22-page PDF, all five formats,
  preview, three-point stage chart, immutable exclusion/recalculation, reopen/restore.
- `--construction-test output/p8-frozen-construction`: preceding installation/ticket/
  reconciliation workflow,7-page PDF, five formats, revisions/reopen/restore.
- `--pile-test output/p8-frozen-pile`: preceding design workflow, Qt-free worker,
  26-page PDF, six comparison candidates, revisions/reopen/restore; engineering
  assessment intentionally remains incomplete.
- `--self-test output/p8-frozen-self`: Qt6.10.2, spawned NumPy2.3.5/SciPy1.16.3
  diagnostic and3-page ReportLab/QtPDF proof. Not an engineering result.

Inspected frozen1280x720 reopened workspace and PDF first page; source full figure
and PDF final page were inspected separately. Nested scroll areas expose the long
forms at small sizes. Optional SciPy hook warnings do not qualify all SciPy functions;
the exercised probes passed. No clean-machine deployment claim is made.

## Remaining qualification and Prompt 9

Named independent engineering acceptance, representative field data, authorized
procedure/edition/applicability and accountable project acceptance remain outstanding.
No uplift/lateral/bidirectional/PIT/dynamic testing or automatic working-load/foundation
certification. No settlement design solver, automatic regression-window selection or
universal project limits. JSON editors configure methods/requirements; a stored job key
selects a design prediction. Local review identities are not authenticated.

Clean Windows deployment without Python, manual native choosers, DPI/accessibility,
large-file performance and distribution/license obligations remain unqualified. A local
frozen executable is not a clean-machine pass. Prompt9 implementation may proceed
behind its own evidence gates; this stage grants no PIT interpretation authorization.
