# Prompt 6 verification record

18 October 2026. Version 0.6.0.dev1. Windows 11 development host, Python 3.12.14.
Independent engineering reviewer and acceptance evidence: **PENDING**. Production
capability and formal-code allowlists remain empty. All numerical demonstrations
are labelled synthetic; execution success never implies engineering approval.

## Implemented scope

Single circular conventional uncased clean-base bored pile in axial compression.
Explicit sourced alpha/su clay shaft, beta/effective-stress sand shaft with exact
piecewise cap integration, supplied Nc/su clay base and bounded FHWA 2018 N60 sand
base. No coefficient lookup or assumed engineering property populates live data.
The method specification and benchmark ledger were written before the kernel.
They document equations, units, assumptions, applicability, references, versions,
predeclared tolerances and the outstanding named-reviewer gate.

The design workspace links approved current ground/water scenarios and parameter
revisions; stores geometry, material, construction assumptions, coefficients,
limits, sources, actions, optional separately supplied characteristic components
and explicit factor configurations. Geometry-scoped synthetic partial-factor
arithmetic is separate from empirical estimates and formal code verification.
Serviceability and structural checks remain unavailable; overall assessment is
always incomplete. Bounded comparison grids retain invalid candidate diagnostics.

Pure kernels, application typed ports, Windows spawned workers, transactional job
completion, cancellation, recovery, immutable revisions and transitive staleness
are implemented. Report providers render stored snapshots into PDF/CSV/XLSX and
PNG/SVG with central registration, preview and Save As. No export recalculates.

## Actual source checks

- Entry regression: 34 Prompt 5 tests passed in 50.40 s, covering preceding
  investigation, persisted workflows and interface behavior.
- `.\.venv\Scripts\python.exe -m pytest -q tests/engineering_benchmarks/test_axial_piles.py tests/integration/test_pile_workflows.py`:
  **36 passed in 50.64 s** after final focused changes.
- `tests/ui/test_pile_design_widgets.py`: **1 passed in 68.67 s** in its focused run.
  Drives the actual workspace, local scenario review, async execution, responsive Qt
  ticks, five formats, preview/native Save As adapter, comparison and unsaved-edit gate.
- `ruff check .`: passed. `ruff format --check src tests`: 90 files formatted.
- `pip check`: no broken requirements. `compileall -q src`: passed.
- `pip install -e . --no-deps --no-build-isolation`: installed 0.6.0.dev1.
- `tools/collect_third_party_notices.py`: generated the notice inventory. No new
  runtime dependency was introduced in this stage.
- Normal `python -m geopy_lepro` startup remained running for four seconds, then
  the test-owned process was stopped. This is a bounded launch smoke test.
- `python -m geopy_lepro --self-test output/p6-source-self`: passed; Qt 6.10.2,
  spawned NumPy 2.3.5/SciPy 1.16.3 diagnostic and three-page registered PDF.

Full `.\.venv\Scripts\python.exe -m pytest -q`: **161 passed in 279.97 s**.
This includes the previous import, validation-report, storage and investigation
regressions as well as the new pile workflows. Frozen-build outcomes follow below.

## Packaging isolation issue found and resolved in the spec

The first PyInstaller build completed, but `--pile-test output/p6-frozen-pile`
failed its worker-isolation assertion: the saved calculation was successful and
the sandbox resistance was 300 kN, but `worker.qt_loaded` was true. Inspection
identified PyInstaller's upstream Qt runtime hook importing QtCore to install
embedded qt.conf before the guarded application entry point could dispatch spawn.
The spec now places the upstream multiprocessing compatibility hook first, followed
by a minimal early freeze-support runtime hook, then the remaining desktop hooks.
No numerical formula or benchmark was changed. Entry-point/boundary regression
after this packaging change: **5 passed in 0.56 s**; ruff passed.
The original failed proof is retained rather than overwritten.

## Final frozen development-host checks

`.\.venv\Scripts\python.exe -m PyInstaller packaging/windows/geopy_lepro.spec --noconfirm`
completed successfully after the runtime-hook correction; log
`output/p6-build-final.log` (117.6 s). Bundle:
`dist/GeoPy.lePRO/GeoPy.lePRO.exe`. The build emits the existing optional
`scipy.special._cdflib` hidden-import warning; exercised NumPy/SciPy diagnostics
pass. This does not establish availability of every SciPy feature.

Each final proof ran with process-local PATH restricted to Windows System32,
PYTHONPATH and QT_PLUGIN_PATH cleared, through hidden `Start-Process -Wait
-PassThru`. All exited **0**, reported version 0.6.0.dev1 and `frozen: true`:

- `--pile-test output/p6-frozen-final`: **passed**. Pure numerical worker reports
  `qt_loaded: false`; 17 Qt event-loop ticks during the job. Expected unfactored
  total 334.800749509145 kN and sandbox ratio 1.05. All PDF/CSV/XLSX/PNG/SVG
  formats, actual Qt previews, 26-page PDF, six comparison candidates, immutable
  staleness, geometry-scoped characteristic input rejection on explicit rerun,
  reopening and backup restoration passed. Final 1280x720 reopened desktop capture
  was visually inspected. Native chooser interaction remains covered by adapter
  substitution in UI tests rather than a manual dialog session.
- `--investigation-test output/p6-frozen-investigation`: **passed**, including
  preceding-stage scenario/calculation/report workflows, eleven-page PDF,
  reopening and backup restoration.
- `--self-test output/p6-frozen-self`: **passed**, spawned NumPy/SciPy diagnostic,
  Qt event loop, registered three-page PDF and Qt PDF rendering.

Final ruff and compilation checks passed after the packaging-only correction.
No application/numerical code changed after the full 161-test run. No automated
blocking failure remains. These are source and frozen development-host observations;
the evidence explicitly records clean-machine testing as NOT PERFORMED.

## Actual synthetic desktop demonstration

`python -m geopy_lepro --pile-test output/p6-source-proof`: **passed**.
Evidence: `output/p6-source-proof/pile-test.json`, screenshots, five issued artifacts,
26-page PDF and first/last rendered pages. The source run recorded 24 event-loop
ticks during the job; child reported Qt not loaded. Six comparison candidates were
retained. Geometry revision marked the original result stale without changing its
snapshot. Explicit recalculation created a new result and did not reuse the old
geometry's characteristic resistances. Reopening and backup restoration passed.
PDF first/last pages, result figure and workspace screenshot were visually inspected.
The detailed PDF is intentionally longer than a one-page summary and contains
bounded tables; complete tabular supplements and immutable snapshots remain available.

Observed synthetic mixed-profile values:

| Quantity | Expected and observed |
|---|---:|
| Shaft estimate | 109.170344712245 kN |
| Base estimate | 225.630404796900 kN |
| Total unfactored estimate | 334.800749509145 kN |
| Separate sandbox factored resistance | 300 kN |
| Governing sandbox action ratio | 1.05 |

Absolute predeclared resistance tolerance is 1e-7 kN, relative tolerance zero.
Other unit/geometry/ratio tolerances and independent identities are in the benchmark
ledger. The FHWA published clay base comparison accounts explicitly for rounding.
A conflicting published sand example total was documented and not adopted as an
expected value. Software agreement is not independent engineering validation.

Coverage includes units/energy-basis rejection, clay/sand/mixed profiles, boundary
toes, partial penetration, exclusion tracing, cap crossing, missing parameters,
insufficient investigation depth, mixed unsupported base zones, wrong N1 basis,
action factors, duplicate IDs/grid values, live execution gate, code spoofing/ASD
mix rejection, cancellation before/after candidate work, real child exit, worker
failure, transactional rollback/recovery, in-flight source change, stale action and
basis revisions, literal spreadsheet safety, all report formats, snapshot agreement,
preview, overwrite handling, cancellation, denied and interrupted saves.

## Remaining qualification and Prompt 7

Named independent engineering review, representative site evidence, applicability
acceptance and authorized exact-edition/annex/clause factor profiles remain required
before production enablement. Local reviewer names are unverified attribution.
Settlement, structural resistance, displacement compatibility and all listed
unsupported checks remain open. Clean Windows deployment, manual native-dialog
operation, physical DPI/accessibility and large-workload qualification are unperformed.
The frozen build is a development-host packaging spike, not a production installer.
Prompt 7 can be implemented behind its own scope and validation gate; this stage
does not authorize additional production engineering capabilities.
