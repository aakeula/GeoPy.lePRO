# Prompt11D — authorized generic numerical scope

## Current scope and authorization,19 October2026

Version0.11.4.dev1. User explicitly authorized generic section mechanics while the
EC2 edition, National Annex/project provisions, licensed-copy location and independent
structural reviewer remain pending. No approved code profile is selected. Formal
structural conclusions, detailing compliance, code-specific caps and production
approval remain disabled in application services. This supersedes the original
basis-only stop recorded historically below; it does not satisfy that code gate.

Pure `circular-explicit-strain-section/1` implements plane sections with explicit
elastic-perfectly-plastic compression-only concrete and symmetric steel laws, exact
piecewise circular integration with circular bar holes removed and centroid steel
areas, a bounded strain-plane response locus and constrained action matching with
admissible hybrid equilibrium refinement. No adopted factors or material values.
Equations, applicability, references, independent closed forms and tolerances are in
`docs/engineering/methods/Structural_Sections_v1.md`.

Native workspace: explicit JSON model/provenance/action/settings editor, editable
reinforcement table, conceptual drawing, N-M/action points, bar/concrete strain and
stress plots, sensitivity variants, immutable setup/run/review activities, pending
versioned standards drafts, central reports and stored-run inspection. Blank setup
contains no engineering values. Exact revision links propagate stale status. A bounded
separate as-built head-section contract requires the same pile, approved actual
diameter/survey, compatible coordinates/axes/levels/datum and actual reinforcement
evidence; second-axis offsets are unavailable. It does not redistribute group actions
or close QA issues. Full physical as-built qualification remains pending.

Persistence uses existing managed evidence, transactions, optimistic revision checks,
immutable dependency snapshots, stale propagation, interrupted-job recovery and build
tracking. Bounded spawn workers remain Qt/DB-free. Every setup, basis draft, analysis,
numerical evidence and review submission is reportable. Shared PDF preview/native
Save As and CSV/XLSX/PNG/SVG/ZIP feed the central register; export never recalculates.
Public analytical fixtures remain separate from confidential project/review evidence.

## Current observed verification

Commands use the repository `.venv\Scripts\python.exe` at its root.

| Command/evidence | Actual outcome |
|---|---|
| Resumed focused actions/sections/sources/architecture/application/UI suite |39 passed in52.40s, before additional combined/pure-bending/refinement guards |
| Latest sections/source-contract/architecture checks |23 passed in1.67s |
| Final focused suite after strict as-built source guards |43 passed in122.72s, exit0; `output/p11d-final-focused.log` |
| `-m ruff check .` |Passed at latest source freeze |
| `-m compileall -q src/geopy_lepro` |Passed |
| `-m pip check` |No broken requirements |
| `-m geopy_lepro --structural-test output/p11d-source-final` |Exit0: editor, drawing,3 charts,2 sampling variants,5 numerical benchmarks, pending unnamed review,6 exports, Qt PDF preview, submission/dossier, backup/restore and reopen |
| `-m pytest > output/p11d-full-pytest.log 2>&1` |370 passed in1117.25s (18m37s), exit0 |
| Editable metadata refresh / notice inventory |`pip install --no-deps --no-build-isolation -e .` and `tools/collect_third_party_notices.py`: exit0 |
| PyInstaller separate `dist/p11d`, `build/p11d` |Exit0; unsigned0.11.4.dev1 directory build; prior releases preserved |
| `tools/verify_frozen_source.py` |168 modules match final source; `output/p11d-frozen-final-source.json` |
| Frozen `--structural-test output/p11d-frozen-final` |Exit0; complete native numerical/report/reopen/restore journey; source/frozen cases and benchmark actuals identical |
| Frozen `--self-test output/p11d-frozen-final-self` |Exit0; Windows11, Python3.12.14, Qt6.10.2, NumPy2.3.5, SciPy1.16.3, shared ReportLab4.4.9/PDF preview and spawn diagnostic |
| Frozen `--group-test output/p11d-frozen-final-groups` |Exit0; existing11C native workflow, benchmark package, reports, preview, reopen/restore |
| Source/frozen PDF/table audit |39-page analysis and19-page validation dossier; sampled1/middle/last pages and plots inspected;2,503 nonempty CSV/XLSX data cells match;2,587 OOXML cells, no executable formulas |
| Clean Windows / physical manual UI / Excel desktop |Not performed; no clean-machine, manual chooser or Excel compatibility claim |

Release record finalized20 October2026 (Africa/Lagos). The full370-test run preceded
the last as-built input guard: repeated survey/installation roles and blank/None
reconciliation/reinforcement sources now reject explicitly. Final43 focused checks
cover that guard and the complete numerical/application/report/UI lifecycle. Equations,
material laws and numerical tolerances did not change. The new source proof and
refreshed bundle receive new build-bound numerical evidence, not inherited approval.
The new UI integration test exercises Generate/Preview/Save As using substituted file
chooser destinations. Cancellation, overwrite, denied destinations and interrupted
saves preserve existing artifacts. Backup/reopen, transaction rollback, interrupted
jobs, changed-source/build staleness and review separation are covered. The as-built
guard test uses explicitly synthetic DTOs, not real source approval or field evidence.

Executable: `dist/p11d/GeoPy.lePRO/GeoPy.lePRO.exe`.
SHA-256: `156b64f1d205ff71492fc6dcf83fb0a7ec8e9c6889440a2580a5fef28b85013d`.
Keep the entire directory together. `Deliverables/Prompt11D` includes the guides,
genuine-review checklist, public fixtures, restorable synthetic backup, sample reports
and plot with a file-hash manifest. It contains no genuine signed review or confidential
project data. Reports and backup retain their original immutable build identities.
The build emitted an optional `scipy.special._cdflib` hidden-import warning; the used
section optimization, group NumPy and shared SciPy/PDF runtime paths passed their
frozen checks. This does not qualify every possible SciPy feature or a new installer.

Launch with `.venv\Scripts\python.exe -m geopy_lepro` or the complete experimental
bundle. Follow `docs/user/Structural_Section_Workflow.md`: create a labelled synthetic
project, Foundation Design > Experimental RC sections, SYN demonstration, numerical
benchmarks, save, run, inspect and Generate/Preview/Save As. Read the review checklist
before any attempt to adopt normative provisions.

Development checks caught and corrected a hand-derived half-section axial expectation
(steel forces cancel; semicircle concrete holes contribute), strict action-unit mismatch,
NumPy boolean serialization, figure string concatenation and minimizer stopping before
the declared equilibrium tolerances. The documented hybrid refinement resolves the
combined/pure-bending cases without relaxing tolerances. Failed/interrupted development
runs are not release evidence; the paused draft desktop command was interrupted.

## Numerical evidence is not engineering acceptance

Expected values were derived independently of the kernel: uniform elastic compression
7967.078969503715kN; plateau compression15934.15793900743kN; half-section compression/
bending1664.755044407846kN and501.6177848394169kNm; reversed curvature gives the opposite
moment. Absolute tolerance1e-7 in the declared force/moment unit plus relative1e-10.
Additional checks use independent composite linear rigidity, pure-bending equilibrium
and split high-order quadrature (relative1e-5). Sampling refinement preserves vertices
and common points; exact integration has no spatial mesh. Synthetic action tolerances
are1e-4kN/1e-5kNm; optimizer success is separate from residual/strain checks.

These are analytical software verifications. No published circular code-resistance
comparison, physical material-law validation, field-calibrated resistance, named review
or authentic signature is asserted. Software verification can pass while engineering
validation remains not assessed and independent review remains pending, unnamed.

The precise genuine evidence needed is listed in
`docs/engineering/Structural_Review_Enablement_Checklist.md`. Intended EC2 is not an
adopted edition. The N-M curve is a strain-boundary response locus, not a certified
envelope; numerical matching is not structural pass/fail. Member stability, second
order, restraint, SLS, durability, detailing, cap checks, biaxial/confinement/post-peak
effects remain unavailable. Head-only survey does not establish shaft inclination.
Physical manual UI/high-DPI, Excel desktop, clean Windows without Python/internet,
installer/signing and distribution licensing remain separately unqualified. No new
production installer or distribution license. This numerical scope can be submitted
for engineering review; full code-specific11D and readiness for11E remain pending.

## Historical preparation record (superseded as an implementation stop)

Started only after Prompt11C completed. Prior release:0.11.3.dev1,330 broad tests,
25 post-report checks,156 matching frozen modules, source/frozen group and11A journeys.
See `Prompt_11C_Verification.md` for exact artifacts, limitations and pending review.

Read PRD, architecture, standing/activity amendments,11D attachment, validation framework,
existing methods and release assessments. No structural standard, exact edition/annex,
licensed clauses/copy, approved structural factor/material/strain profile or independent
structural review is supplied. An asynchronous clarification asks the user for this
required basis. The question requests missing information, not permission to continue.
Do not invent adoption from public educational examples or catalogue pages.

Read-only action audit:8 stored11C force/moment balances and16 stored11A load balances
passed, `output/p11d-prerequisite-actions.json`. Applied head load is distinct from the
first rod-element force.11C cap moments are not pile-section moments. Source action
factoring/classification is undeclared for structural purposes and must be explicit.
No structural resistance calculation or cap solver has been enabled at this point.

Method/basis and predeclared action tests are documented in
`docs/engineering/methods/Structural_Sections_v1.md` before coding. Independent
numerical research and data/provenance workflows may proceed; code-specific section
or cap checks require the actual governing provisions. Genuine method review and
validation remain separate from software tests and local reviewer attribution.

### Historical action preparation while basis clarification was pending

Added pure `engineering/foundationdesign_py/structural/actions.py`: explicit SI
normalization, characteristic-component factor application with sources, already-
factored protection, signed uniaxial reference transfer and eccentricity-ID accounting
that rejects duplicate Pe additions. Missing moments never receive zero defaults;
biaxial offsets, incompatible references and undeclared classifications fail explicitly.
These are mechanical preparation operations, not section/code/member/cap checks.

Repository-venv command
`python -m pytest tests/unit/test_structural_actions.py tests/unit/test_boundaries.py -q`:
**15 passed in1.47s** (12 action cases and3 architecture checks). `python -m ruff check .`:
passed. No new persisted user-facing structural activity exists yet; therefore no
partial structural report, successful resistance result or cap design is fabricated.
The current completed desktop feature is11C; the11D section/cap interface and resistance
engines are not implemented or enabled. Existing capacity,11A/11C and reporting methods
were not changed by this preparation. The completed11C frozen artifact remains preserved.

The required next input is the project's structural standard/edition, applicable
National Annex or project provisions and licensed-copy location/relevant adopted
clauses. The11D request expressly requires this basis before implementation; public
teaching examples or a guessed Nigerian default cannot supply adoption. Section
strain-domain/material/reduction-factor rules must then be specified and independently
benchmarked, followed by the bounded cap method. Independent method acceptance can
remain pending for labelled preliminary operation, but numerical prerequisites and
actual governing provisions cannot be invented.11D is incomplete and not ready for11E.
