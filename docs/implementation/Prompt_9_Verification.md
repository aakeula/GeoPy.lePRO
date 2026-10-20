# Prompt 9 — as-built reconciliation and QA/QC verification

Date2026-10-19. Windows11x64 development host; repository Python3.12.14 virtual
environment. Version0.9.0.dev1. Read AGENTS.md, PRD, architecture, build prompts and
existing records/revisions/reporting implementation before this stage. Named independent
reviewer and validation evidence promised by the user remain **pending**. Live records
and attributed review are supported; no production numerical method was enabled.

## Baseline and implemented scope

Before implementation:
`.\.venv\Scripts\python.exe -m pytest -q tests/integration/test_pile_workflows.py tests/integration/test_construction.py tests/integration/test_static_workflows.py tests/reports/test_activity_reports.py`
— **45 passed in92.29s**. Verifies design, construction, static analysis and shared
activity/report paths before adding QA.

Implemented consolidated canonical-pile evidence/readiness; explicit applicable-design
basis for competing inputs; original/design/revised/surveyed positions; CSV/XLSX/manual
survey validation with explicit matching, preserved raw files/hash/mapping/physical rows,
visible exclusions and atomic confirmation. Cartesian differences, radial deviation,
level differences and suitably sourced two-shaft-centre chord inclination are pure kernels.

Versioned sourced tolerance profiles have local review. Measurement, tolerance result,
evidence completeness and accountable disposition are separate. Uncertainty can produce
inconclusive comparisons; exceedance creates a review issue, not a remedy or unusable-pile
verdict. Structural/Pe/group/cap methods are unavailable; external checked review is
required for positional exceedance. External test evidence is attributed, never engine
verified. Reviewed test setup alone cannot satisfy required performed-test evidence.

Issues support affected pile/cap/record references, responsibility assignment, proposal,
different local checker, configured named closure authority, supporting originals,
replacement UUIDs and reopening with prior basis/history retained. The per-pile draft
dossier includes design/installation, survey, concrete/material/test evidence, issues,
missing items and limitations. Project-wide readiness register is searchable. No automatic
foundation certificate or authenticated signature. Optional ZIP evidence bundle unavailable.

Every persisted QA/import/review/comparison/dossier activity has shared report provider,
Generate/Preview/native Save As and central registration. PDF/CSV/XLSX plus meaningful
PNG/SVG plans render stored snapshots only. Upstream changes stale relevant summaries;
issued artifacts remain immutable. Evidence/issue changes do not invalidate unchanged
geometry, avoiding a false recalculation/review loop. New evidence additions also stale
readiness even when no prior dependency edge existed.

## Numerical and software verification

[Pre-implementation method/benchmark dossier](../engineering/methods/As_Built_v1.md)
records assumptions, units, equations, applicability and limitations. Cartesian
3–4–5 example gives +.03/+.04m, radial.05m and level−.02m. Millimetre coordinates give
the same result. A3/4/1ft example gives radial1.524m and level.3048m. Two suitable
shaft centres separated by10m vertically and.05m horizontally give ratio.005 and
angle.2864765102770745deg. Head-only/zero-height pairs are unavailable.

Predeclared absolute tolerances, rel0: Cartesian/radial/level1e-9m, ratio1e-12,
angle1e-10deg. Independent arithmetic uses analytical identities; **not independent
engineering validation by a named reviewer**. Uncertainty is explicitly a conservative
absolute positional/elevation bound in source units, not per-axis standard deviation
or a claimed confidence level. Angular uncertainty propagation remains unavailable.

Focused tests cover known values, unit conversions, mismatched/unresolved references,
duplicate/unmatched points, invalid dates/uncertainty, live gate, head-only measurements,
profile review/change, incomplete/inconclusive evidence, real atomic rollback, immutable
corrections, report consistency, denied/interrupted/cancelled/overwrite exports, safe
spreadsheet output, issue assignment/closure/reopen/replacement and stale propagation.
Competing-design tests exercise explicit selection/review and block a revised draft
basis rather than silently falling back to an arbitrary design. A first added basis test
caught a missing review allowlist entry; it was fixed and subsequent focused tests passed.

Actual development runs:
- Initial17 checks passed in8.07s; expanded native+integration22 passed in30.64s.
- Full regression `python -m pytest -q`: **246 passed in395.49s** before the final
  competing-basis/test-setup refinements.
- Focused benchmarks/integration/native UI: **23 passed in46.66s** after applicable-basis
  implementation. Subsequent final integration run: **10 passed in24.26s**, including
  the additional reviewed-setup-is-not-test-evidence case.
- Native UI repeated after the legend fix: **1 passed in23.27s**.
- `pip check`: no broken requirements. `ruff check .`, `ruff format --check .`
  (141 files) and `compileall -q src tests` passed. Normal `python -m geopy_lepro`
  stayed running3seconds; only that smoke-test process was terminated.

## Final full source verification

Final `.\.venv\Scripts\python.exe -m pytest -q` completed **248 passed in416.17s**
(6min56s), including final competing-basis and test-setup completeness cases. No failure
remains in that full run. Final lint, formatting and compilation passed; dependency
consistency and normal startup were checked separately as above. A direct headless
foot benchmark also verified radial1.524m and level+.3048m within1e-9m absolute tolerance.

## Observed source desktop and reports

`python -m geopy_lepro --quality-test output/p9-source-final` exited0 and recorded
**passed**, version0.9.0.dev1. It drives real native widgets: synthetic setup, explicit
profile/policy review, template Save As, XLSX matching/import, additional manual point,
stored deviation/native chart agreement, external inconclusive report review, issue
assignment/proposal/review/authority closure/reopening, five report formats and previews,
profile-change staleness, issued snapshot preservation, reopen and backup restoration.
Dossier correctly remains incomplete with missing evidence and open issues.

Source output:29-page PDF, literal CSV/XLSX, PNG/SVG, project and restored copy, template
files and original XLSX, named captures and JSON evidence. Inspected source import preview,
PDF first/last pages and plan. A native legend initially used an overlong reference string;
reference metadata moved to a wrapped label, leaving role-only legend entries. Full native
plan capture is now emitted separately. Long forms use nested scroll areas. The generic
outer draft inspector remains illustrative; actual QA state is in the QA workspace.

File chooser adapters are substituted in automated proofs; this is not manual native
dialog operation. Source proof1 also passed before later traceability/layout refinements.
The synthetic fixture intentionally contains missing/inconclusive evidence, not a fabricated
accepted foundation. Optional formats without meaningful plan points return a clear error.

## Frozen development-host proof

The complete bundle rebuilt successfully with the repository PyInstaller spec; the
functional build log `output/p9-build-release-proof.log` records178.50s. A recursive
compiled-code comparison confirmed13 QA/composition/provider modules match final source,
and the bundled third-party notice matches the source notice. The initial0.9 builds
preceded final refinements and are not described as final frozen verification.

With process-local PATH restricted to Windows System32 and PYTHONPATH/QT_PLUGIN_PATH
cleared, hidden `Start-Process -Wait -PassThru` checks all exited0, reported **passed**,
version0.9.0.dev1 and `frozen:true`:

- `--quality-test output/p9-frozen-final`: explicit XLSX matching/import/manual entry,
  profile/evidence review, native point agreement, issue closure/reopen,29-page dossier,
  five formats/previews, immutable stale history, reopen and backup restoration.
- `--static-test output/p9-frozen-static`: preceding static-test workflow,22-page PDF,
  five formats, real Qt-free spawned worker and responsive event loop, revisions/restore.
- `--self-test output/p9-frozen-self`: Qt/NumPy/SciPy diagnostic and3-page PDF/QtPDF proof,
  not an engineering calculation.

Inspected frozen1280x720 register and PDF first page, plus source PDF final page and
plan. Native full-chart capture exposed endpoint symbols touching exact axis limits;
final display padding keeps symbols visible without changing any stored coordinate.
The native legend is role-only, with reference metadata in a wrapped field. This visual
adjustment is followed by a final layout rebuild/proof recorded below. Native chart
axes may scale independently; exported plan uses equal aspect and retains full references.

## Deployment and remaining qualification

Editable metadata refreshed with `pip install --no-build-isolation --no-deps -e .`;
`tools/collect_third_party_notices.py` generated current package/license inventory.
Existing early multiprocessing runtime-hook ordering, Agg/SVG and QtCharts adapters
are preserved. No new external package or schema migration. QtCharts' documented
commercial/GPLv3 module-specific distribution review remains open; no application
license was selected or distribution clearance implied.

Independent named engineering acceptance, representative surveys, verified external
reports, authority identity/authentication and adopted project requirements remain open.
No CRS transformation/registry audit, statistically inferred uncertainty, full shaft-axis
model, angular-uncertainty acceptance, Pe/structural/group/cap/reinforcement redistribution,
PIT/dynamic analysis or automatic foundation certification. Profile/policy/evidence and
alias mapping use explicit JSON editors. Conservative cross-pile stale propagation and
bounded PDF tables are documented; full structured supplements retain stored details.

Manual native choosers, physical DPI/accessibility, large-workload performance, clean
Windows without Python/internet, signing/installer/uninstall and distribution obligations
remain unperformed/unqualified. A development-host frozen run does not satisfy those gates.
Prompt10 can qualify and complete this existing reporting/deployment system; production
readiness is not claimed. See [user workflow](../user/As_Built_QA_Workflow.md).


## Final layout bundle verification

Final layout rebuild completed in152.10s (`output/p9-build-layout.log`). All13 checked
QA/provider/composition modules again match final source by recursive compiled-code
comparison. No numerical source changed in the display-padding adjustment. The final
full source regression remains248 passed as recorded above.

Final bundle checks, System32-only PATH and cleared PYTHONPATH/QT_PLUGIN_PATH:
`--quality-test output/p9-frozen-layout` exited0, **passed**, frozen0.9.0.dev1,29-page
PDF, all five formats, native previews, issue lifecycle, stale history, reopen/restore.
The separately captured final native plan was inspected: both role-specific endpoint
symbols lie inside the axes, labels are legible, and the source coordinates are unchanged.
Final1280x720 register and first PDF page were also inspected on the earlier matching
functional bundle; final source PDF last page shows tolerance version/revision/review,
original hashes, status and required limitations.

Final layout bundle also passed `--static-test output/p9-layout-static` (exit0,
frozen0.9.0.dev1,22-page PDF, all formats/worker/revisions/reopen/restore) and
`--self-test output/p9-layout-self` (exit0, frozen0.9.0.dev1, Qt/NumPy/SciPy and
3-page PDF/QtPDF). No automated blocking failure remains. These remain development-host
checks; clean Windows qualification and independent engineering acceptance are pending.
