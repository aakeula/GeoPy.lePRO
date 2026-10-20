# Prompt 11B release assessment — experimental low-strain PIT

19 October 2026, version 0.11.1.dev1. Capability is software for experimental numerical
and specialist review, not validated field interpretation or project acceptance.
Read the PRD, architecture, standing build prompts, Prompt 10 and 11A assessments
before implementation. Technical basis was written before the kernel.

## Delivered scope
Accessible uncapped solid circular concrete piles; axial low-strain head impact,
one acceleration/velocity channel per individually retained impact. Known positive
geometry is required for this initial setup scope; no inferred geometry or wave speed.
UTF-8 comma CSV and macro-free XLSX long-table exports. Versioned pit-signal-1 CSV/XLSX
templates are in the PIT import tab; blank Data and separate labelled example rows.
Raw counts/voltage require explicit scale/offset, raw and physical units, polarity,
sensor range and calibration evidence. Capture pile UUID, installation revision,
date/time with offset, age/head condition, position, interval, procedure/edition and
wave-speed evidence. Original file objects/hashes, parsed originals, mapping, sheet/
row lineage and every impact are retained. Invalid rows block commit; duplicate batches
are checked transactionally; explicit impact exclusions stay in immutable profiles.

Pure headless functions implement manual time zero, none/mean/linear baseline,
trapezoidal acceleration integration, explicit Butterworth SOS forward/backward
velocity filtering, optional capped exponential display gain, manual-zero repeat
comparison and user candidate depth/uncertainty estimates. No resampling, inferred
peak/zero, automatic averaging, toe/defect/section/capacity diagnosis or acceptance.

The native workspace exposes individual impacts, measured/processed overlays,
repeat comparisons, time and estimated-depth plots, user annotations and wave-speed
sensitivity. Dedicated quality/uncertainty panel and report warnings expose clipping,
duration, noise proxy, filter edges, coverage and repeat diagnostics. Exported figures
shade filter boundaries and declared unobservable intervals. These diagnostic thresholds
are explicit project settings, not invented standard acceptance values.

Separate interpretation records contain notes, recommendations and links to saved
installation/concrete/other evidence. Local submit/check/approve/supersede transitions
retain specialist name, stated role, reasons and prior revisions; attribution is not
authenticated credentials or engineering method acceptance. No QA issue auto-closure
or remedial selection. Source/profile/interpretation changes propagate stale status;
reprocessing and report regeneration are explicit. Old raw evidence/results/reports
remain preserved. PIT records use separate persistence and spawn-safe workers.

Import, processing, interpretation and review activities use shared PDF/Preview/native
Save As/register and literal CSV/XLSX. Meaningful PNG/SVG reflectograms and evidence
ZIP are available. PDF summaries show labelled representative signal samples rounded
to eight significant figures; full-precision samples, original evidence and lineage
remain in CSV/XLSX/snapshot. Existing capacity, static and settlement methods/reports
were preserved; no new production engineering method was enabled.

## Standards and engineering validation gate
Official ASTM D5882-16 catalogue verified 19 October 2026: withdrawn 2025, no replacement.
WK93548 is a reinstatement work item, not a published replacement. Exact contractual
procedure/edition/adoption and withdrawal acknowledgement are required; no test
compliance is inferred. Standards text is not redistributed. Primary reference links
and predeclared tolerances are in docs/engineering/methods/PIT_Pulse_Echo_v1.md.
Official stable SciPy docs were available; version-specific 1.16.3 URLs were not.
Installed 1.16.3 signatures/docstrings were inspected and tested. Specialist reviewer:
PENDING. Permitted real field records: NOT PROVIDED. Synthetic tests do not establish
field interpretation accuracy. Calibration evidence placeholders are labelled synthetic.

## Actual software evidence
- Full repository run: **286 passed in 743.31 s** (12 min 23 s).
- PIT-specific regression after report/import/presentation hardening: **17 passed in
  137.53 s**. Later explicit raw-correction/duplicate regressions: **2 passed in 16.70 s**.
  Final combined PIT run: **22 passed in 101.54 s**. This repeats numerical, real storage/worker, native report actions,
  unit conflicts, formula source rejection, cancellation, rollback, stale changes,
  interrupted recovery, overwrite/denied/interrupted exports and metadata traceability.
- ruff passes; pip check reports no broken requirements; compileall src passes.
- Normal `.\.venv\Scripts\python.exe -m geopy_lepro` ran without startup error for
  the observation interval and was deliberately stopped; deterministic proof captures
  the actual desktop. No manual keyboard/high-DPI acceptance is implied.
- Source --pit-test passed the complete labelled synthetic import/mapping/commit,
  profile, worker, five plots, report/preview, simulated review, backup/restore/reopen.
  Final quality-panel source proof passed (`output/p11b-final-source`). The later
  raw-revision path has a separate integration regression; initial-import behavior
  is repeated in the final package proof.
- Independent PDF/CSV/OOXML readers: ten-page summary before final quality warnings;
  6,196 nonempty spreadsheet data cells matched CSV values and no formulas executed.
  First/middle/last pages, signal plots and template Definitions were visually inspected.
- Separate PyInstaller directory build passed. 138 archived modules matched source;
  final rebuilt package has **138 source-matching modules**. Final frozen PIT
  journey (`output/p11b-qualified-release`) and Qt/NumPy/SciPy/ReportLab/PDF self-test
  (`output/p11b-qualified-self`) both passed with exit 0. Source/frozen numerical
  result dictionaries are identical. Bundled template bytes match the source asset.

Numerical ledger: examples/pit/numerical_verification.json. Analytic linear acceleration
integration max error 5.552e-17 m/s versus 1e-12 tolerance; linear baseline residual
1.777e-15 versus 1e-10; independent two-pass cutoff amplitude 0.5000000000000052 versus
0.5 with 0.01 tolerance. Known 0.005 s candidate with 4000 m/s gives 10 m; changing
speed to 3600/4400 gives 9/11 m before explicitly added timing uncertainty. Unit,
polarity/time-zero, invalid/clipped/truncated/noisy, repeatability and reproducibility
cases are software evidence only.

## Remaining limitations and readiness
No permitted field dataset or qualified independent specialist validation yet. No
proprietary binaries, screenshots as measurements, capped/hollow/multi-sensor model,
force/mobility, high-strain capacity, CSL, group, structural or acceptance analysis.
Absent toe stays inconclusive. Different sample grids are not resampled; repeat
correlation is unavailable where complete aligned grids do not coincide. Initial
setup requires known geometry. JSON forms and implementation resource bounds are
explicit; full PRD-scale performance/manual high-DPI/keyboard qualification remains
unperformed. Clean Windows without Python/network, signing/distribution licensing
and Excel-desktop interoperability checks remain unperformed/unresolved.

Launch from the repository venv or the complete dist/p11b/GeoPy.lePRO directory.
Follow docs/user/PIT_Workflow.md for one manual test and synthetic --pit-test command.
Ready for specialist review and a separately scoped next-module assessment.
Production engineering use remains blocked by the independent validation gate. No next
advanced module was implemented or implicitly authorized.


## Final raw-revision and unit checks
A committed raw batch is immutable by revision. Corrected acquisition metadata,
mapping or source files show an explicit revision target; the user must set
confirm_revision=true to revise that same raw record. Prior file bytes, mapping and
readings remain available by revision, and dependent jobs/reports are marked stale.
Exact current source/basis duplicates remain blocked. Uncommitted validation-attempt
edits do not change the committed raw basis; its import revision is historical lineage,
not a mutable numerical dependency. Null/blank exclusion reasons are rejected.
Raw export tables label the original sensor unit (including counts), while processed
velocity uses SI units; linear scaling does not change original values. These paths
have real storage and pure numerical regression checks. One complete raw batch per
test is supported; automatic partial-file merging is unavailable. Multiple legacy
raw candidates require explicit external resolution, never an inferred revision target.

The 286-test full run preceded the final PIT-only report/correction hardening; all
22 PIT numerical/integration/native-interface tests were rerun afterwards. No claim
is made that a separate 292-test full run was performed. This preserves the distinction
between the full legacy regression evidence and final module-specific verification.

Final executable SHA256: 98ee812f02f4edc412d7561c0ce00f1552bb05aaf20528ff0ad08fc54f5c3a38 .
No new installer was produced; use the complete unsigned directory. Source and
frozen demonstration backups remain clearly synthetic. Clean-machine and physical
manual keyboard/DPI/Excel-desktop checks remain unperformed.
