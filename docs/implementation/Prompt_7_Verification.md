# Prompt 7 construction verification

19 October 2026 (Africa/Lagos), GeoPy.lePRO 0.7.0.dev1, Windows 11 development
host, Python 3.12.14. This records actual software evidence. Named independent
engineering acceptance remains PENDING. Numerical reconciliation is synthetic only;
live construction record entry is available. No construction/founding/strength or
structural acceptance is automatically inferred.

## Scope delivered

Persistent construction installations link existing canonical pile UUIDs, selected
design revisions and immutable planned snapshots. Actual levels, coordinates and
geometry remain separate. Production, trial, test and replacement roles are explicit.
Draft observations include chronology, boring depths, strata, casing/fluid
applicability, base/cage/cover/tremie records, interruptions and founding instructions.
Missing/contradictory observations remain findings and traceable assigned issues.

The project-wide ticket ledger records originals/hashes, supplier/mix/batch,
timestamps, deliveries/deductions and net split allocations. Duplicate ticket IDs,
their previous aliases and cross-ticket allocation IDs are blocked. Corrections
preserve old revisions and evidence. A ledger revision prevents an earlier snapshot
remaining current after a new ticket is added. Source geometry changes mark related
design jobs for review without overwriting design inputs or recalculating them.

The pure bounded cylinder/quantity method documents all equations, selected extent,
above-cut-off concrete, explicit allowances, units and reference comparisons. It
distinguishes totals from synchronized level/volume pairs; ticket totals cannot
produce depth curves. Static-test interpretation, PIT and automatic acceptance are
unavailable. Native construction forms, allocation table, planned/actual table,
reconciliation table, search, timeline, issue/evidence records and local review
are integrated. Advanced reconciliation/paired-reading configuration uses JSON.

Every record entry, inspection, review, issue and reconciliation has an immutable
activity/provider, Generate report, preview, native Save As path and central register.
PDF is common; CSV/XLSX preserve detailed literal values; PNG/SVG render only
meaningful stored totals or paired points. No export recalculates a result.

## Checks and commands actually run

- `.\.venv\Scripts\python.exe -m pytest -q tests/engineering_benchmarks/test_concrete_reconciliation.py tests/integration/test_construction.py`:
  initial **22 passed in 13.45 s**, then **25 passed in 17.74 s** as revision/export
  coverage grew. Final focused set: **28 passed in 23.08 s**.
- Construction integration plus entrypoint/boundary checks after provenance updates:
  **14 passed in 16.32 s**. Pure subprocess import checks prove no Qt, database or
  renderer dependency in the numerical service.
- First full `.\.venv\Scripts\python.exe -m pytest -q`: **187 passed in 307.86 s**,
  including all previous import/storage/investigation/pile-design regressions and
  the new construction desktop proof. Final expanded-suite outcome follows below.
  Final expanded full suite: **190 passed in303.09s**. This includes all current
  construction tests and earlier Prompt4/5/6 regression coverage.
- `ruff check .`: passed. `ruff format --check src tests`: 104 files formatted
  at that check; subsequent files were formatted and linted as added.
- `pip check`: no broken requirements. `compileall -q src`: passed.
- `pip install -e . --no-deps --no-build-isolation`: installed 0.7.0.dev1.
  Notice collection completed. No new runtime dependency or schema migration.
- Normal `python -m geopy_lepro`: remained running for four seconds; the
  test-owned process was then stopped. This is a bounded launch smoke check.

## Independent arithmetic identities and interface observations

Method and benchmark ledger were written before the numerical implementation.
Decimal identities used a literal pi before the kernel was written, with predeclared
absolute tolerances and relative tolerance zero. They are independent arithmetic
identities, not independent engineering acceptance by a named engineer.

The labelled mixed quantity fixture records D1m, toe0, cut-off9, placement top10,
allowance0.2m3; delivered10 minus rejected1, returned0.5 and otherwise-unplaced0.5.

| Quantity | Expected / observed |
|---|---:|
| Body below cut-off | 7.068583470577035 m3 |
| Above cut-off | 0.7853981633974483 m3 |
| Full extent plus allowance | 8.053981633974483 m3 |
| Net placed | 8 m3 |
| Difference | −0.053981633974483 m3 |
| Placed/theoretical ratio | 0.993297522091835 |
| Percentage excess/deficit | −0.670247790816531% |

Tolerance:1e-9m3,1e-10 ratio,1e-8 percentage/metres, rel=0. Definitions and negative
sign meaning are displayed; no defect diagnosis or acceptance follows from a ratio.

`python -m geopy_lepro --construction-test output/p7-source-proof`: **exit0,
passed**, five registered formats, seven-page PDF and actual PDF/table/PNG/SVG
previews. Inspection record and installation/ticket summaries were generated too.
Two explicitly paired readings supported a point curve; ticket-only input did not.
Ticket correction marked old results stale while preserving their snapshot hash.
Reopening and backup restoration passed. Native chooser methods were substituted
in this automated proof; manual chooser operation remains unperformed. Source
PDF first page and total-volume figure were visually inspected. The initial
1280 capture exposed long controls; the final layout bounds combo widths, splits
review actions and gives the form more space. Final frozen captures qualify below.

Coverage includes complete/incomplete records, duplicate IDs, split allocations,
rejected/returned/unplaced amounts, immutable selected design references, reference mismatch,
timezone/chronology errors, missing paired data, unit conversion, immutable originals,
issue review/closure, requirement revision propagation, design-job review flags,
new-ticket staleness, snapshot agreement, all formats, literal spreadsheet injection
protection, cancellation, overwrite, denied export and transaction interruption.

## Packaging

Initial PyInstaller build succeeded in156.5s. A final rebuild after provenance
changes succeeded in119.5s (`output/p7-build-final.log`). Inspection of the compiled
PYZ confirmed the final construction chronology and allocation-link code is present.
Keep the full `dist/GeoPy.lePRO` folder and notices. The spec retains Agg/SVG
renderers and early frozen multiprocessing dispatch from Prompt6.

Visual inspection found a collapsing register selector in the first compact
capture. The final layout sets explicit search/selector bounds and displays pile
or ticket identity rather than an opaque UUID alone. The proof now asserts usable
selector width. Final layout rebuild completed in147.1s, log
`output/p7-build-layout.log`. A recursive compiled-code comparison confirmed that
the archived construction UI, proof, service and persistence code match final source.

With process-local PATH restricted to Windows System32 and PYTHONPATH/
QT_PLUGIN_PATH cleared, all final hidden `Start-Process -Wait -PassThru` runs
exited **0**, reported **passed**, version0.7.0.dev1 and `frozen:true`:

- `--construction-test output/p7-frozen-final`: installation/ticket/inspection
  forms, five report formats, actual Qt previews, seven-page PDF, two paired
  consumption points, stale immutable history, reopen and backup restoration.
  Register selector width192px at proof measurement; final1280x720 capture was
  visually inspected and the selector remains visible. Earlier PDF first/last
  frozen pages were inspected for legibility and required provenance.
- `--pile-test output/p7-final-pile`: preceding Prompt6 full synthetic workflow,
  twenty-six-page PDF, all formats, comparisons, revisions, reopening and restore;
  numerical worker explicitly reports `qt_loaded:false`.
- `--self-test output/p7-final-self`: Qt, spawned NumPy/SciPy diagnostic, registered
  three-page PDF and Qt PDF rendering.

Additional direct headless verification converted the declared geometry to feet
and ticket delivery/deductions to ft3; the independent theoretical8.053981633974483m3
and ratio0.993297522091835 matched their predeclared absolute tolerances. Final
ruff, formatting and compilation checks passed. The bundle's optional SciPy
hidden-import warnings do not qualify every SciPy function; the exercised
dependency probes passed. A development-host frozen bundle is not clean Windows
qualification or a production installer. No automated blocking failure remains.

## Remaining limits and Prompt 8

Named independent method review/acceptance, representative site records and
engineering suitability checks remain required before live numerical enablement.
Project requirements are explicit recorded references for human review, not an
automatic materials acceptance rule engine. Local typed reviewers are unverified
attribution. No varying-section/overbreak interpretation, coordinate transformation,
defect diagnosis, static-test interpretation, PIT or automatic pile acceptance.
Manual native dialogs, physical DPI/accessibility, large-workload performance and
clean Windows deployment are unqualified. Prompt8 implementation can proceed behind
its own method/benchmark/reviewer gates; this stage authorizes no static-test or
PIT interpretation method.
