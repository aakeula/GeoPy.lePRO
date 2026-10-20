# Prompt 11A assessment — experimental axial load transfer

19 October 2026. Version 0.11.0.dev1. Implementation for numerical and engineering
review, not production or live settlement design authorization.

## Scope delivered
Separate Foundation Design experimental workspace for one circular bored pile under
monotonic compression. Constant elastic EA and explicit bounded piecewise-linear t-z
and q-z springs; no supplied empirical curve coefficients. Layer-boundary mesh,
incremental force-controlled Newton/tridiagonal solution, residual-reducing line
search, explicit numerical settings, global equilibrium and displacement diagnostics.
Resistance exhaustion/nonconvergence/cancellation retain diagnostics, not successful
partial engineering predictions. Six plots cover head response, internal force,
displacement, mobilization, toe response and convergence. Explicit mesh/load-step
sensitivity runs retain separate case inputs.

Geometry, material and curves retain measured/assumed/correlated/calibrated category,
source, units, applicability and uncertainty. Approved/current ground and water
revisions are required. Groundwater is a scenario link, not a hidden curve generator.
Inputs, immutable calculation snapshots, source revisions, method versions and old
issued reports persist; dependency changes propagate stale status and recalculation
is explicit. Original capacity methods and reports retain their previous scope.

Stored static-test revision/branch comparison records geometry, reference and
construction declarations; mismatches remain diagnostics. Manual calibration creates
a separate model with before/after parameters, parent snapshot, selected test and
non-uniqueness warning. It does not optimize or create independent validation.

Every persisted experimental input, job and comparison uses immutable activities and
the central report register, PDF/Preview/native Save As, CSV/XLSX tables and meaningful
PNG/SVG figures; evidence ZIP also uses the existing shared adapter. Exports read
stored snapshots. Existing formula-injection protection and atomic destination
handling remain shared. Long PDF detail is explicitly excerpted; complete tabular
values remain in CSV/XLSX/snapshots.

## Actual verification evidence
- Initial focused numerical + workflow suite: 13 passed in 42.53 s, before final
  negative-case additions. Final pure numerical/architecture checks: 13 passed in 2.27 s.
- Full repository ` .\.venv\Scripts\python.exe -m pytest -q `: **270 passed in 572.42 s** (9 min 32 s).
- `python -m ruff check .`: passed; `python -m pip check`: no broken requirements;
  `python -m compileall -q src`: passed, all using repository venv.
- Native editor/run/six charts/report generation/Preview/native Save As test passed
  earlier (63.88 s); final full-suite repetition covers current implementation.
- `python -m geopy_lepro --settlement-test output/p11a-source-final`: passed.
  Real source desktop, spawned Qt-free numerical worker, sensitivity, registered
  PDF/CSV/XLSX/PNG/SVG/ZIP, PDF preview, backup/restore and reopening exercised.
- Normal `python -m geopy_lepro` process started and stayed running until stopped.
  Separate OS window-title inspection was unavailable; the deterministic desktop
  proof is the observed GUI evidence, not a claim of manual keyboard/DPI acceptance.
- Independent PDF/CSV/OOXML readers passed for the source artifacts. 34 PDF pages;
  first/middle/last sampled pages and six-panel nonlinear figure visually inspected.
  13,536 nonempty spreadsheet data cells matched CSV values; no executable formulas.
- PyInstaller directory build passed with separate `dist/p11a` and `build/p11a`.
  All 125 archived application modules match current source bytecode. Runtime before
  staged guides: 1,296 files, 278,600,466 bytes. No new installer issued.
- Frozen executable `--settlement-test output/p11a-frozen`: passed; complete synthetic
  GUI/report/save/reopen/restore journey, six charts and Qt-free spawned worker.
  Source and frozen numerical result dictionaries are identical.
- Frozen `--self-test output/p11a-frozen-self`: passed, exercising Qt, NumPy/SciPy,
  selected ReportLab renderer, PDF preview and process spawn on development Windows 11.
  Executable SHA256: d18d1257c050dc871670f842793e799a0b9097e604a0d2abf461909bfdd43ef2.

## Numerical evidence versus engineering acceptance
Predeclared tolerances and references were written before the kernel in
`docs/engineering/methods/Nonlinear_Axial_Load_Transfer_v1.md`. The independently
derived toe-only result is 0.005160864287993193 m (error 0 m at displayed precision;
tolerance 1e-10 m). Linear distributed-shaft continuum result 0.001614120676068244 m
versus finite mesh 0.0016141197668315492 m, relative error 5.633e-7 against 0.002 tolerance.
Synthetic nonlinear response at 700 kN: 0.03353700078404426 m; half mesh relative
difference 6.207e-16, maximum equilibrium error 2.274e-13 kN and compatibility error
3.389e-21 m. Explicit load-step sensitivity, resistance caps and nonconvergence are
software checks, not field calibration or independent engineering acceptance.

The TZPILE 2021 section 5.2 plateau mechanics comparator gives 259.6460032938488 kN
and 15.595657082611346 mm against rounded 259.6 kN/15.600 mm; declared tolerances
0.2 kN/0.01 mm. This is a different pile type and an assumed plateau-extension test;
the cited source has a 90/92 kN toe-load discrepancy. It is not reproduction of a
complete published bored-pile nonlinear response or independent physical validation.
See `examples/settlement/numerical_verification.json` for the actual numeric ledger.

## Remaining gates and instructions
Named independent reviewer, independently accepted bored-pile response/field evidence,
parameter applicability/uncertainty assessment and engineering acceptance: PENDING.
Clean Windows without Python/network, physical manual keyboard/high-DPI qualification,
code signing and distribution licensing acceptance remain unperformed/unresolved.
No engineering method gate was opened by software tests. Unsupported groups, lateral,
cyclic/unloading, consolidation, downdrag, rock sockets, cracking, body-force and
other time effects remain excluded. SI-only input, uniform E, JSON model editor,
monotonic non-softening curves and manual calibration only. No SLS approval.

Launch `.\.venv\Scripts\python.exe -m geopy_lepro`, or keep the entire directory
and launch `dist/p11a/GeoPy.lePRO/GeoPy.lePRO.exe`. The old Prompt 10 installer remains
unchanged and does not contain this feature. See the user guide for a full manual
journey, historical static comparison, calibrated copy and restorable demonstration.
The portable directory includes Prompt11A guide, method dossier and sample JSON in
Deliverables/Prompt11A. Ready for engineering review of this experimental scope and its numerical evidence;
not ready for live design use. All available automated checks above passed.
