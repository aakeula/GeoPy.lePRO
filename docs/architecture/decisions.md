Prompt11F Windows publication follow-up: project creation has bounded retries for
WinError5/32/33 only, with no overwrite and permanent denial still failing. Import
qualification startup failures now produce failed JSON/exit1 rather than a windowed
crash dialog. An observed rename denial is not attributed conclusively to antivirus
or another process. Regression preserves previous project state and tests both transient
and permanent cases. No engineering equation/approval state changed.

Prompt11F qualification correction: PyInstaller incremental PYZ reuse retained old
module bodies after re-analysis. Build work directories now have unique timestamps;
mandatory source-to-frozen comparison runs before public staging/installer compilation,
including InstallerOnly. A compiler success or matching version alone is insufficient.
Failed/interrupted artifacts remain excluded from final qualification. No recursive
cleanup of global developer caches is needed. See Prompt_11F_Verification.md.

# Bootstrap architecture decisions

## Prompt11E /20 October2026 — offline monitoring

Version0.11.5.dev1 adds domain input contracts, pure `geomonitor_py.movements`,
application orchestration/file ports, a SQLite mixin and native Monitoring workspace.
It reuses schema2 records/revisions/attachments/activities: no destructive migration
or new schema is necessary. The protected monitor namespace rejects generic draft
writes. Batch imports and event/result commits are transactional and cancellable.
Existing capacity, structural equations and reporting providers are unchanged.

Baseline/threshold/configuration revisions are explicit dependencies; new data and
event responses conservatively stale older monitoring snapshots/reports. Historical
event assessments retain their exact configuration and source revisions. Fingerprints
deduplicate repeated assessment; local responses are append-only revisions. No
return-to-normal auto-closure is implemented. Replacements/recalibration/references
start a separate series with a new baseline/schedule; no interpolated joins.

Application-time automatic evaluation is opt-in while the workspace is open. No
service, network, sensor, email or cloud adapter is introduced. User-supplied
thresholds have separate local review and remain provisional until that review.
The numerical method uses the existing exact-build independent validation gate;
software test success never supplies independent approval.11D's pending normative
EC2 basis remains separate and unchanged.

All setup, import, processing, response and review activities use the existing
immutable ActivityRecord/report register and PDF/CSV/XLSX pipeline, plus grouped
PNG/SVG where stored measurements exist. Rendering never reruns processing.
Current JSON setup is explicit but requires training; generic in-memory registers
and bounded schedule/figure limits remain documented performance limitations.

Qualification exposed repeated global Qt style replacement inside application
lookups during an active import wizard. `create_application` now initializes each
QApplication once; subsequent calls retain its live style/palette. A style-identity
regression and the20-test existing/monitoring UI sequence pass. This display-lifecycle
fix changes no engineering equation, evidence gate or initial appearance.

Status: Prompt 1 decisions, subject to the actual verification results recorded in
the implementation evidence. The source PRD and architecture remain the target
specifications; this file describes the bounded bootstrap decisions.

## Native desktop and package identity

Use PySide6 with Qt Widgets for the offline Windows desktop. Display GeoPy.lePRO
and import `geopy_lepro`; the dot in the displayed name is not Python package
nesting. Use a `src/` layout and an explicit composition root. Guard startup and
invoke `multiprocessing.freeze_support()` for frozen Windows process spawning.
Do not start Qt, launch processes, or write files as an import side effect.

## Layered modular monolith

Domain contracts and engineering kernels are independent of Qt, SQL, filesystem
access, and concrete external adapters. Application services depend on ports;
infrastructure supplies those ports; desktop widgets call application interfaces.
The composition root wires implementations. Reporting and the UI never duplicate
engineering equations. A headless synthetic NumPy diagnostic provides deployment
evidence without adding a production geotechnical method.

Create modules as features are implemented, rather than scaffolding every future
solver as an apparently functional capability. No production design factors or
geotechnical formulas are included in this stage.

## Shared report contracts first

Establish immutable activity/report contracts before project persistence. A report
is derived from a recorded snapshot with its provenance, status, warnings, and
version identifiers. Artifact metadata includes its hash. Keep rendering behind
an application port so a renderer cannot contaminate the numerical or domain
layers. Bootstrap diagnostic reports demonstrate the adapter and packaging path;
they do not represent project activities or engineering reports.

With the first persisted user-facing activity, implement the provider, Generate
report, preview, native Save As, and central report register together. Include
record-entry, validation, import, and review activities as well as calculations.
Export must use stored revisions, preserve issued artifacts, and never silently
rerun a solver. Later stages add meaningful tabular and figure supplements.

## PDF renderer selection: ReportLab

Select ReportLab's Python PDF API for the initial renderer. It generates PDF
directly from application content without Qt, a browser engine, HTML/CSS runtime,
network access, or an externally installed office application. This keeps report
generation independently testable and avoids adding a second interface runtime
to the Windows bundle. ReportLab flowables provide pagination and repeated table
headings as later reports grow.

ReportLab is a Python-based renderer, but installed wheels and its Pillow
dependency may contain native components. Do not treat the renderer choice as a
proof that native packaging is unnecessary. The PyInstaller spike must collect
ReportLab font/data resources and Pillow resources/plugins used by the renderer,
then render a PDF from the frozen executable. Include Qt and NumPy in the same
proof. A successful local bundle does not replace clean Windows testing.

## Dependency and packaging evidence

Resolve versions against official package documentation and the available Windows
environment, then pin the versions exercised by checks. Record the exact Python
version and architecture with the lock. Dependency compatibility is a measured
result, not a claim inferred from an unconstrained dependency declaration.

Use an initial PyInstaller directory bundle for an inspectable deployment spike.
It is a proof artifact, not a signed production installer. The final Windows
release still needs installer/version metadata, notices, code-signing ownership,
clean-machine qualification, and preservation of user projects on uninstall.

### Windows ICU and build-path isolation

The actual first frozen runtime check exposed a deployment-host PATH collision.
Qt 6.10.2 imports Windows' unversioned `icuuc.dll` API. PyInstaller instead
collected Poppler's ICU 78 from a tool directory on PATH. PE inspection found
none of QtCore's 20 required unversioned ICU exports in that DLL; all 20 were
present in Windows System32's ICU. Foreign UCRT/API-set shims were also collected
from a separate tool directory. The numerical worker succeeded before Qt failed.

The Windows build spec therefore restricts its PATH to the environment's Python
launcher directory and Windows System32. It excludes ICU/ICU-data and UCRT/API-set
OS-library copies from the final binary list, retaining Python/Qt/numerical MSVC
redistributable DLLs. Windows 11 provides these OS APIs; do not copy or modify
System32. Future dependencies needing a separate ICU ABI require an explicit
packaging decision rather than inheriting the development host's PATH.

This follows Qt's actual
[6.10.2 Windows ICU linkage](https://github.com/qt/qtbase/blob/v6.10.2/src/corelib/CMakeLists.txt#L847-L851)
and Microsoft's documentation of
[Windows ICU libraries](https://learn.microsoft.com/en-us/windows/win32/intl/international-components-for-unicode--icu-).
The frozen runtime check, rather than build completion, determines whether this
correction works for the exercised application paths.

## Licensing and standards

Do not select an application distribution license without an explicit product
decision. No application LICENSE is invented by this stage. Record third-party
packages and retain their license/notice files in distribution artifacts; review
the complete distribution obligations before a release. In particular, selection
of a Qt or PySide6 package is not an assumption that every intended distribution
model satisfies its licensing terms.

Do not redistribute copyrighted engineering standards. Store authorized reference
metadata and project adoption/version decisions in later stages. Public catalogue
pages do not supply engineering clauses, validated factors, or permission to
reproduce licensed text.

## Prompt 2 shell and synthetic state

`application/demo.py` holds immutable synthetic layout descriptors, not an
engineering model or repository. `presentation/desktop/shell.py` composes Start,
the route stack, menus/toolbar, splitter/sidebar, inspector dock and status bar.
Pages are lazily constructed then retained for the session. This preserves draft
edits/filter/selection/tab state during navigation without adding project storage
before Prompt 3. Closing a modified session requires an explicit discard decision.

Reusable desktop components own quantity text syntax, visual status indicators,
validation/evidence presentation, disabled report controls and an undoable Qt
table model. The table keeps identifiers read-only, maps sorted/filtered proxy
rows to their source before edits, and validates an entire TSV paste shape before
an optional single-command commit. These are UI operations on synthetic text,
not engineering validation or persisted activities. No equations or SQL enter UI.

New/Open/Save/Recent and all engineering operations remain visibly unavailable.
Reports composes the existing diagnostic provider through the injected service;
other pages show consistent unavailable controls. No engineering provider or
successful engineering result is fabricated. Subsequent persisted activities
must add their actual report providers and applicable formats with the feature.

Qt layouts, point-based font sizing, scroll areas and native focus/shortcuts
handle available space and high DPI. The inspector auto-collapses below 1200
logical pixels; the main shell supports the PRD's 1280Ãƒâ€”720 logical layout. The
`--shell-test` entry point records exact sizes/device ratios and captures all
routes for visual QA. Qt scale-factor simulation is distinguished from physical
Windows display-setting and mixed-monitor qualification.

## Prompt 3 durable local project storage

Application project protocols isolate storage from Qt. The composition root injects
a LocalProjectGateway; a single-thread persistence executor owns each SQLite
connection, and an OS byte-range lease refuses a second writable session. SQLite
WAL with FULL synchronization stores current records, immutable revision snapshots,
activities and backup history. Explicit versioned SQL migrations use transactions
and pre-migration packages. The standard-library SQLite adapter is sufficient for
this bounded stage; adopting SQLAlchemy/Alembic later must preserve this format.

Attachments use SHA-256 addressed objects, fsynced staging and operation journals.
Reopening replays complete journals or records a failed recovery without inventing
engineering success. Backup uses SQLite's backup API under the persistence queue,
then inventories referenced objects and published reports. Restore checks archive
paths, Windows aliases, checksums, sizes, schema and references before publishing
a new directory. Historical UUIDs survive restore. Draft autosave uses optimistic
revision checks and retains pending forms after failure.

Storage activities capture immutable ActivityRecords and use the shared PDF
renderer/register. Regeneration creates another report revision; old bytes remain.
CSV includes identifiers, revisions, units, versions, status and snapshot hashes;
spreadsheet formula prefixes are escaped. Unsupported engineering workflows stay
unavailable. Local attribution is unverified. No engineering review transition is
implemented in this stage.

## Prompt 4 imports and report supplements

Application/imports owns versioned dataset definitions, pure record validation,
normalization, duplicate/link checks and import orchestration through file/storage
ports. Infrastructure/importers owns bounded CSV/OOXML reads, XML protection,
non-executing spreadsheet handling and atomic tabular exports. Presentation owns
only the wizard, user decisions and table/preview display. Workers signal progress;
all widget updates return to the GUI thread.

The existing schema-2 records/revisions tables store imported entities under
entity:<dataset>:<casefolded-display-ID>. No destructive schema change is needed.
References store the linked UUID and revision. Design and surveyed pile records
use distinct datasets/UUIDs. Each entity retains raw/normalized values, attachment
UUID/hash, mapping, batch ID, source sheet/row, reference metadata and correction
reason. Evidence is attached before parsing through the existing recovery journal.
Failed validation does not create entities. Intentional exclusions remain explicit.

Immutable validation ActivityRecords are the confirmation authority. Commit reads
the stored validation rather than trusting mutable UI data, checks the entity/basis
revision context and batch idempotency, and saves all confirmed records plus one
completion activity in a single serialized transaction. Cancellation/interruption
rolls back all entity changes. Failure diagnostics are recorded separately. Reopening
flags abandoned attempts. Corrections preserve UUID/revision history and mark linked
import activities stale relative to changed records; historical issued bytes stay.

PDF is the common summary. CSV/XLSX are registered immutable import supplements,
rendered from stored snapshots with provenance, mapping, original/normalized field
values, dispositions and exclusion reasons. They never rerun parsing or validation.
Literal spreadsheet cells escape formula prefixes. XLSX supplements store long
row detail as individual fields rather than a single truncated snapshot cell.
PDF row-disposition details are capped at 100 with an explicit supplement notice.
Report manifests preserve hashes and IDs; shorter Windows filenames/restore staging
avoid an observed MAX_PATH failure while retaining full identifiers in manifests.

Bundled XLSX templates were authored with the artifact-tool builder, using blank Data,
Definitions and separate Synthetic examples sheets. Runtime XLSX reading/export uses
openpyxl/defusedxml, with pinned tzdata for offline observation-zone validation.
Known external relationships, macros, embedded objects and formulas are never
executed. Limits and supported units/dialects are explicit in the import guide.

## Prompt 5: investigation kernels and interpretation workflow

Version 0.5.0.dev1 adds pure headless SPT explicit-factor corrections and single
hydrostatic self-weight stress profiles, separate ground/groundwater scenarios,
parameter categories and local review revisions. The production allowlist remains
empty: reviewer and independent engineering acceptance are pending. Execution is
restricted to explicitly synthetic projects; local input approval never approves
calculation output. No pile solver, soil-property correlation or cross-section.

The method dossier and benchmark ledger were written before kernels. Published
FHWA expected examples are distinguished from synthetic hand balances and software
checks. Pressure limits/caps and equipment factors are explicit inputs, never
standard coefficients inferred from catalogue descriptions or regional soil names.

Application services orchestrate through project ports. SQLite serialization,
dependency checks and transactions stay in infrastructure; immutable ActivityRecord
snapshots contain full inputs, dependency revisions/evidence and intermediate
results. Corrections propagate stale flags transitively. Historical issued artifact
bytes remain immutable; current relative freshness is separate register metadata.
New execution requires explicit action and creates a new run. Stale dependencies
cannot commit a current successful result. Review changes themselves are revisions.

Ground models preserve ordered layer UUIDs and separate parameter UUIDs/categories
inside aggregate revision snapshots. Selection of two sourced unit weights is
explicit. Linked evidence is restricted to borehole, interval, sample and lab
records. Water design scenarios link dated observations or record an independent
interpretation basis. Simple stress execution rejects unsupported water conditions.

Shared report providers render stored snapshots, never recalculating. PDF summaries,
literal CSV/XLSX tables, and PNG/SVG figures carry provenance and review/freshness.
Matplotlib 3.10.8 uses the headless Agg canvas behind a render lock; Qt previews its
PNG/SVG artifacts without importing a Matplotlib GUI backend. Plot metadata embeds
the complete activity payload. Limits on PDF tables and metre-only layer figures
are visible. The compact desktop uses scrolling rather than compressing controls.

Frozen qualification found that Agg-only collection omitted the dynamically used
SVG writer. The packaging spec explicitly includes `backend_svg` and selects Agg
and SVG. Both are file renderers, not Matplotlib Qt backends. The corrected frozen
investigation, import regression and spawned numerical/PDF proofs all passed in a
stripped development-host environment; clean-machine qualification is still open.

## Prompt 6: bounded axial design and process isolation

The pure `engineering/foundationdesign_py` kernel accepts serializable explicit
inputs and returns normalized geometry, layer/base traces, diagnostics and method
versions. It has no Qt, persistence or rendering dependencies. Application design
services orchestrate typed project/executor ports. Infrastructure uses Windows
spawn-safe workers, cancellation events and progress messages; workers never touch
widgets. A bounded comparison is one job with retained candidate diagnostics.

Existing generic immutable record revisions store design inputs/jobs; job completion
is transactional. Interrupted queued/running jobs recover as failed diagnostics.
Source revision propagation includes design dependencies. Changed inputs during a
job prevent current result issuance. Characteristic resistances require an explicit
geometry basis and are never inferred from empirical unfactored estimates.

Production capability and formal-code allowlists remain empty. Synthetic factor
arithmetic is distinct from adopted code verification. Shared report providers and
headless adapters render stored snapshots; figures contain provenance metadata.
Successful execution, local review, freshness and overall engineering assessment
remain separate states. No new third-party runtime dependency was added.

The first frozen pile proof found QtCore loaded by PyInstaller's Qt runtime hook
before our guarded entry point. The spec now runs the upstream multiprocessing
compatibility hook followed by an early freeze-support hook before the Qt hook.
Spawned numerical children dispatch and exit before desktop Qt initialization;
the parent continues with the normal Qt hook. Frozen proof checks this explicitly.

## Prompt 7: project-wide ticket ledger and construction evidence

Construction records use existing generic record/revision storage and serialized
transactions. Installation identity links the existing pile UUID and selected
historical design snapshot; actual geometry never replaces design geometry.
Corrections preserve original evidence and require a reason. Ticket identifiers
and their previous aliases remain unique. Net allocations cannot exceed delivered
less explicit deductions, and all split allocations are stored together atomically.
An internal ledger revision changes with every ticket edit/addition, so snapshots
also become stale when a new relevant ticket did not previously exist. This is
conservative across piles. Installation revisions flag related design jobs for
review without editing design inputs or silently recalculating them.

The pure concrete kernel owns cylinder geometry, extent checks and quantity
reconciliation. No construction/strength acceptance limits are inferred. Only
synthetic projects execute this pending-acceptance method. Source-linked paired
level/volume observations are required for depth plots; ticket totals only render
a total-volume bar chart. UI tasks call application ports; no formulas/SQL appear
in widgets. Simple bookkeeping runs through the existing non-widget worker task;
the renderer displays immutable values, never reruns the method.

Inspection/material evidence and issues use the existing local review transitions.
Configured project requirement references are version-linked; missing evidence is
not a pass. Local review is unverified attribution. Every persisted record/review
and reconciliation has a report provider, preview/Save As and central registration.
The source/frozen construction proof creates only its own synthetic project.
No runtime dependency or schema migration was needed. Clean-machine qualification
and named independent engineering acceptance remain open.


## Prompt 8 â€” immutable static compression evidence and separate interpretations

Static records use the existing revision store with typed application storage/file/worker
ports. Domain validates capture and units; pure `engineering/piletest_py/static` owns
processing, four distinct methods and reference-only design compatibility. A bounded
spawn worker never imports Qt; only the UI polls progress and mutates widgets. Numerical
execution is synthetic-only while named method acceptance is pending. Runtime method
registration describes availability and sources; no production allowlist was extended.

Raw instruments capture their original unit/sign basis per row. Later setup changes
cannot reinterpret historical raw values. Revalidation explicitly relinks unchanged
originals; corrections/exclusions are separate settings revisions. Imports persist attempts,
original attachment hashes, mapping/sheet/physical row and visible exclusions. Confirmed
batches and results commit transactionally; interrupted jobs recover as failed diagnostics.
The shared dependency-snapshot helper now reads the requested immutable source revision,
rather than labelling the current payload with an older requested revision.

Procedure, fitted criterion, configured project checks, execution completeness, local
review and engineering acceptance are separate. Reviewed findings initiate draft design
revisions; no silent redesign or settlement solver. QtCharts provides native interaction;
immutable normalized chart specifications feed both Qt and Agg/SVG adapters. Report
adapters render stored results, not engineering formulas. Existing shared artifact
registration/atomic exports protect history. New QtCharts freezing is exercised explicitly.
No new external Python dependency or database schema migration is required.

The QtCharts development adapter is deprecated upstream in Qt6.10 and its module
terms are commercial/GPLv3. Record this specifically in THIRD_PARTY_NOTICES.md;
no application distribution license or release clearance is implied. The stored
specification/adapter boundary permits replacing it without changing results.


## Prompt 9 — evidence-based as-built reconciliation and attributed disposition

QA uses the existing revision store and shared report interfaces, with a typed
QualityService, SurveyFiles port and transactional qa_write/qa_review ports. Domain
owns capture/status invariants; pure pileqaqc_py owns Cartesian differences, uncertainty
screening and suitably sourced two-shaft-centre chord geometry. No standard limits or
structural assessment factors are invented. The method dossier/benchmarks preceded
kernels; independent named acceptance remains pending and numerics are synthetic-only.

Survey roles/point identity/pile UUID are immutable. Original files, hashes, mapping,
physical rows, explicit match maps and justified exclusions remain in import snapshots.
Manual batches also retain immutable originals and validate before atomic confirmation.
Corrections add revisions; source evidence never silently becomes revised design.
Version labels change with tolerance edits; local profile review cannot enable a live method.

The consolidated evidence register joins design/installation/material/concrete/static/
external-test/survey/inspection/issue evidence by canonical pile UUID. It distinguishes
missing/pending/incomplete/inconclusive/reviewed/accepted. A design-position record cannot
satisfy a survey requirement. Review and engineering acceptance remain separate.
Angular uncertainty, Pe, structural/group/cap checks and signal interpretation are
explicitly unavailable; external checked review is required for positional exceedance.

Issues retain attribution, responsibility, proposal, independent local check, configured
closure authority, supporting originals, replacement UUIDs and reopening basis history.
These are typed local acknowledgements, not authentication or digital signatures.
A dossier is a draft readiness snapshot, not a foundation certificate.

Dependency propagation now includes QA records. New source/evidence additions also
invalidate readiness without requiring a pre-existing dependency edge. Survey/profile/
design changes conservatively stale numerical comparisons across piles; external evidence
and issue decisions stale dossiers only. Stored normalized plan points feed QtCharts and
Matplotlib adapters, with role-specific symbols and labels. Mixed-reference plan export
is blocked. Shared atomic exports and literal spreadsheets preserve issued artifacts.
Optional ZIP evidence bundle remains explicitly unavailable; existing project backup is
separate. No schema migration or new external package was required. QtCharts' existing
module-specific distribution review remains open. Prompt10 qualification is not implied.


Competing design inputs sharing one canonical pile UUID require a locally approved
explicit QA basis record (selected key/exact revision/source). Neither record iteration
order nor the latest arbitrary candidate resolves applicability. Survey points capture
this chosen basis and must be explicitly relinked if it changes. Exact selected historical
design revisions remain distinct from current dependency revisions. The consolidated
register uses the chosen immutable design snapshot, and replacement links appear from
both original and replacement pile views.


## Prompt 10: snapshot exports and per-user distribution

Evidence bundles use the shared report renderer/atomic registry, not a project
archive implementation. The persistence adapter resolves only stored attachment
references; rendering verifies hashes while streaming and records unresolved references.
PDF summary excerpts never alter snapshots. CSV/XLSX share lossless oversized-cell
segmentation to avoid silent Excel truncation. Interval validation groups by borehole
and uses sorted prefix maxima/next-start checks instead of all-pairs comparison;
independent pairwise fixtures verify overlap semantics.

PyInstaller remains one-folder with early multiprocessing dispatch before Qt hooks.
Inno Setup 7.1.0 x64 wraps it in a lowest-privilege per-user installer; no wildcard
uninstall deletion or project file associations. Icon/version are bundled resources.
Installer/build are unsigned demonstrations; clean-machine and engineering/licensing
gates remain outstanding. See release acceptance/validation registers.

Automatic backup occupies the existing serialized storage worker. At most one
foreground action is retained visibly while that backup runs, then dispatched
on success or failure; additional requests remain explicitly blocked. This avoids
a backup timer silently refusing a confirmed Save As. Regression tests release
a controlled backup worker in both outcomes and compare saved registered bytes.


## Prompt 11A isolated experimental load transfer
The pure engineering kernel owns spring laws, axial elements, Newton/tridiagonal solution and residual/compatibility evidence. Application ports capture approved model/water revisions and bounded spawned jobs. Separate settlement records preserve inputs, comparisons and calibrated copies; shared transactions, staleness and report adapters retain old snapshots. Original capacity methods/reports are unchanged. Plot adapters display stored points. No curve coefficients/default engineering parameters supplied. Engineering acceptance is a separate pending gate.


## Prompt 11B: isolated low-strain pulse-echo pipeline
Pure engineering functions own unit/polarity conversion, time-zero axes, baseline removal, trapezoidal integration, SOS filtering, display gain, repeat comparison and candidate depth estimates. PIT application ports capture calibration/install/raw/profile/interpretation revisions. Separate PIT storage and spawned jobs reuse transactional immutable activities and stale propagation. Shared snapshot providers render reports and plots without reprocessing. CSV/XLSX use documented versioned long tables, safe parsers and a bundled artifact-tool-authored blank XLSX template. No proprietary instrument decoder or automatic acceptance/defect/toe/capacity engine.

## ADR: independent validation evidence and local review (19 October 2026)

Domain enums separate software verification, engineering validation and independent review. Application ValidationService owns transitions, independent-expected-result declarations, fixed tolerances, scope/build bindings, restrictions and preliminary-use gates. Infrastructure appends immutable validation events using existing SQLite revisions and shared ActivityRecord/report contracts; content-addressed attachments and checked backup already provide managed evidence. Widgets submit explicit metadata through services; no numerical formulas, SQL or approval logic live in widgets. A conservative source/executable plus Python/NumPy/SciPy fingerprint prevents changed builds inheriting acceptance. Impact assessments are recorded rather than silently transferring approvals.

Initial authority configuration and registrar names are attributed local workflow controls, not strong identity authentication. Genuine review documents and organizational identity checks remain external evidence. The explicit user instruction permits experimental preliminary use under verified numerical prerequisites; this supersedes prior blanket synthetic-only operation statements while preserving engineering acceptance, numerical input and separate code-profile gates. Existing engineering outputs remain preliminary; registering review evidence does not certify a foundation.
# Prompt11C — bounded elastic group head-flexibility model

The separate `engineering/foundationdesign_py/groups.py` kernel implements supplied
pair-factor elastic superposition and a rigid-cap force/moment/compatibility system.
No independent t-z/q-z response is mislabelled group interaction. Isolated stiffness
already includes pile elasticity; no extra PL/EA term is added. This first scope permits
identical vertical circular bored piles in a homogeneous elastic halfspace; unequal
stiffness, layered elasticity and nonlinear group redistribution remain unavailable.
No universal efficiency or ultimate group/block resistance check is introduced.

`application/groups` validates source, coordinate/EA, approved ground/water and evidence
bases through typed ports and central method gates. Group storage/worker/report adapters
are separate; Qt contains editor/display state only. One bounded spawn worker runs the
original plus up to four explicitly sourced variants, including independent baseline.
Immutable setup, analysis/comparison and review submission activities use shared reporting.
Failed/cancelled/interrupted work is diagnostic; changed sources discard uncommitted results.

Dependency propagation includes the `group:` namespace. Exact software build identity
is captured; changed builds stale existing group records/activities on reopening and
require explicit input resave/recalculation. Historical approvals/results are preserved.
Independent group review is separate from any single-pile approval. Public numerical
expectations are stored before actuals; all expected origins/tolerances and actuals go
through the validation framework. No reviewer or engineering acceptance is seeded.

## Prompt11D: generic section mechanics separated from normative profiles

Version0.11.4.dev1 adds pure `engineering/foundationdesign_py/structural` mechanics,
typed application orchestration, a serialized `structural:` persistence mixin, bounded
spawn workers, snapshot report tables/figure adapter and a native RC section workspace.
Dependency propagation/recovery/build staleness includes the new namespace; schema2
generic immutable records need no migration. No calculation executes during export.

Exact circular segment integration replaces a spatial fiber mesh for the implemented
piecewise-linear laws. Steel remains concentrated at bar centroids with concrete
holes removed. The image of the admissible strain-boundary polygon is a response
locus, not a certified resistance envelope. Constrained minimization followed by an
admissible equilibrium-root refinement preserves explicit residuals and tolerances.
Unavailable second-axis effects are rejected rather than projected away.

The user authorized explicitly supplied numerical material inputs pending an EC2 basis.
Draft profiles are append-only, identity/version controlled and cannot enable formal
use. Exact editions/Annexes remain separate. Application services reject formal
structural conclusions and cap/code checks even if JSON claims an approved status.
Independent method review remains in the shared Validation & Reviews framework,
separate from successful numerical execution and local record-review attribution.
Historical source results and artifacts are preserved; current reviewed use never
inherits an old version/build acceptance automatically. No prior capacity formula or
report method was silently changed, and no normative cap/detailing method was added.

# Prompt11F final integration decisions — 21 October2026

Release0.11.6.dev1 remains demonstration/development. A version-derived Windows build
recipe replaces stale0.10 installer literals; versioned bundle/work directories preserve
older artifacts. The installer retains its AppId/per-user path and no wildcard data
deletion. Public deliverables are staged only from explicit docs/examples/template roots;
private managed projects and genuine signed evidence are never inferred as deliverables.
Bundle/artifact manifests record hashes; no deterministic-byte or signing claim is made.
The qualification runner requires exit success plus exact version/runtime JSON evidence,
isolates native journeys in separate processes and records failures rather than filling
gaps. Shared report providers still render immutable snapshots.

Integration impact assessment: nonlinear/static comparison previously could declare
compatibility from geometry/references without persistent pile identity. Optional model
`pile_uuid`/`design_key` now bind to a current design with matching display ID and become
revision dependencies. Compatible comparisons require matching stored test pile UUID.
Existing unbound models can still run experimentally and compare as incompatible; no
migration rewrites their historical predictions/reports. Numerical equations, factors,
standards and method versions are unchanged. The software build and current verification
package change; independent acceptance must be reassessed for the exact build/scope.
New regression cases cover absent/wrong/correct identity, while the same-project journey
exercises bound prediction/static comparison and groundwater-to-report stale propagation.

# Launch presentation (2026-10-21)

Normal startup now composes a lightweight PySide6 splash before importing reporting,
storage and the durable workspace. `desktop_startup.py` is a second, normal-GUI
composition root called only after diagnostic dispatch. Non-Qt adapter preparation
runs on a QThread; widget construction and display remain on the GUI thread. The
controller uses queued stages and zero-delay event-loop scheduling, without a
minimum splash duration. The original approved bitmap remains packaged evidence of
the design; a Qt status panel covers its decorative loading area. Resource access
uses `importlib.resources`, shared by source, wheel and frozen distribution.
Startup logging stays in infrastructure and outside project activity/report data.
See `docs/implementation/Launch_Screen.md` for raster/accessibility limits and
verification. No engineering formulas, project formats or storage identities change.

