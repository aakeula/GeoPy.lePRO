# Implementation limitations

## Current Prompt11E supplement /0.11.5.dev1

Offline manual/CSV/XLSX scalar observation registers, experimental differences/
interval rates/exact-time comparisons, versioned baselines/thresholds, explicit
events/responses and snapshot reports are implemented. See Monitoring_Workflow.md
and Monitoring_Movements_v1.md. Historical monitoring-unavailable wording below
belongs to earlier stages. No monitoring result establishes capacity, structural
adequacy or automatic serviceability acceptance.

No continuous sensors, external notifications, cloud or closed-app monitoring.
Automatic evaluation is opt-in while the Monitoring workspace is open. No time
interpolation, network adjustment, physical uncertainty propagation, vendor adapters,
temperature compensation or instrument/benchmark stability inference. Location
metadata and declared cap/structure IDs are attributed, not surveyed/cap-designed
by this module. Scalars need exact units; US survey feet are unsupported.
Schedule processing is limited to2000slots per point/run; plot exports to four
quantity/unit/sign groups. Large registers lack pagination. JSON setup and response
editors need training. Raw/import originals and historical revisions remain available.

Missing observations never become zero. Suspect/invalid/missing readings have no
movement result and interrupt interval rates. Differential acquisition and baseline
epochs must match exactly. New series cannot silently inherit old baselines.
Unreviewed thresholds and unverified calibration/benchmark assumptions are visible.
No event closes automatically; acknowledgement is not a disposition.

All numerical use remains experimental pending genuine independent review and
permitted representative field evidence. Live preliminary execution needs a current
passing validation package and explicit acknowledgement. Formal engineering release,
clean Windows qualification, physical high-DPI/assistive/manual-operator testing,
signing and distribution licensing remain pending.11D code-specific EC2 gates are
unchanged. Actual checks are recorded in Prompt_11E_Verification.md.

Scope: Prompts 1ÃƒÂ¢Ã¢â€šÂ¬Ã¢â‚¬Å“4, bootstrap/deployment proof and desktop interface shell. The product name is
GeoPy.lePRO and the import package is `geopy_lepro`.

The application has a Windows desktop shell, dependency/packaging configuration,
architectural boundaries, pure numerical diagnostic and shared reporting contracts.
It is not a foundation-design tool.

- No production geotechnical calculation, code factor profile, engineering
  interpretation, compliance verification, or foundation acceptance is available.
- The numerical diagnostic is synthetic deployment evidence. It is not an
  engineering method or an independently validated calculation capability.
- Local project create/open/close, SQLite migrations, revisioned draft records,
  immutable attachments, autosave, backups and restore are implemented. Records
  remain unvalidated drafts. SQL uses the Python SQLite adapter behind application
  ports; SQLAlchemy/Alembic are not introduced. Cloud-drive detection is a known-name
  guard, not comprehensive detection of every synchronization client or mapped share.
- The navigation shell and synthetic layouts are implemented for every module.
  Recorded-data imports are implemented for eight datasets. Engineering
  investigation calculations, ground-model approval,
  foundation design, construction, testing, QA and monitoring workflows remain
  unimplemented. Layouts never imply that these operations succeeded.
- Temporary-demo edits are session-only. Project module draft values persist;
  filters, selection and active tabs remain session state. Draft saving does not
  validate engineering data. Recent-project history records local paths.
- Quantity fields validate decimal syntax only; there is no unit conversion or
  engineering validation. Tables contain unvalidated synthetic text. Evidence
  links open fixture metadata, not nonexistent source documents.
- Reporting in this stage covers contracts, background diagnostic PDF generation,
  cancellation, embedded preview, native Save As and a file-backed diagnostic register.
  Project storage activity PDFs and a provenance-bearing CSV register now exist.
  A bootstrap diagnostic is not a persisted project activity or an engineering
  deliverable. Future module-specific providers,
  and applicable tabular/figure formats must accompany every implemented project
  activity. Do not defer those obligations to Prompt 10.
- No standards text or reviewed design factors are bundled. Exact adopted
  standards, editions, annexes, and independently validated methods remain required
  before formal engineering checks can be enabled.
- Typed local attribution will not constitute authenticated identity or a verified
  digital signature. Security, review authority, and organizational signing need
  their specified later design.
- A local frozen build, if successful, does not establish installation or export
  behavior on a clean Windows machine without Python or network access. Clean
  Windows deployment, Unicode paths, non-administrator use, DPI/accessibility,
  cancellation, recovery, disk-full, and distribution qualification must be
  distinguished from checks actually completed on the development host.
- Qt rendering was checked at device ratios 1 and 2 and three logical window
  sizes. Physical Windows scaling changes, mixed-monitor transitions and screen
  reader operation still require manual qualification. Session navigation and
  keyboard checks do not constitute a full accessibility certification.
- The application distribution license, code-signing identity, installer release
  process, and support/retention policies remain undecided. No application LICENSE
  is assigned by this bootstrap.

See the README and implementation verification record for commands, actual
results, environment details, and remaining deployment checks. No capability in
this register is approved for production engineering use.

Prompt 3 operational limits: packages allow at most 10,000 content files, 512 MiB
per file and 2 GiB expanded content. Automatic backups run only while the app and
project are open; the default sibling folder is same-disk recovery, not disaster
recovery. Local files and audit history are not encrypted or tamper-proof. CSV is
the project-history supplement. Import activities also support CSV/XLSX findings;
engineering figures are unavailable.
See Prompt_3_Verification.md for actual evidence and remaining checks.

## Prompt 4 import limits

Recorded observations are validated structurally and remain draft/unreviewed. No
SPT correction/N60, soil correlation, stress profile, survey deviation, foundation
calculation or method approval is enabled. Coordinate systems/datums are explicitly
recorded, never transformed. Links refer to existing records; each import handles
one dataset/sheet. Corrections require explicit revision, preserve source bytes and
keep prior record/report snapshots. Local attribution remains unverified.

CSV requires UTF-8/comma-delimited input, with explicit date/decimal interpretation.
XLSX must be macro-free and free of external relationships/embedded objects.
Formula/error cells cannot be committed; original files are retained, never executed.
Supported length units are m/mm/ft, normalized to m. Laboratory units are bounded to
%, kPa, MPa, kN/m3, kg/m3, mm and 1; no engineering plausibility is asserted.

Source limits are 32 MiB, 128 MiB expanded XLSX, 2,000 workbook members, 20,000 data
rows/sheet, 100 columns, 120-character column names and 16,000 characters/cell.
These bounds are resource guards, not measured performance guarantees. PDF summaries
show at most 100 row dispositions; CSV/XLSX supplements retain full findings and
original/normalized values. Native dialogs are substituted in automated tests.
Clean Windows deployment, native-dialog manual interaction, physical DPI/accessibility,
actual disk exhaustion, large-dataset performance and engineering validation remain
unperformed. See Prompt_4_Verification.md for actual source/frozen evidence.

## Prompt 6 initial pile design

Synthetic-only single circular bored-pile compression supports explicit alpha/beta
shaft integration and bounded clay or corrected-N60 base estimates. All methods
remain pending named independent engineering acceptance. Formal code-profile
allowlists are empty; user-entered edition/reviewer metadata cannot enable them.
Separate characteristic values and synthetic factoring are not code compliance.
Overall assessment is always incomplete. Settlement, structural checks, displacement
compatibility, groups, lateral/moment loading, uplift, downdrag, rock sockets,
scour, casing/slurry, post-grouting, cyclic/seismic and buckling are unavailable.

The initial uniform base influence zone must be covered to 2D below the toe with
consistent supported parameters. No unsupported weak/mixed base-zone model is
inferred. Limits and coefficients are explicit and sourced. Comparisons have at
most 100 candidates and 50 action cases; these are resource guards, not performance
qualifications. Plots show discrete candidates without interpolation. PDF tables
are bounded summaries; CSV/XLSX retain full tables. Issued old reports remain
immutable, so current project status must be checked before reuse. Native-dialog
manual interaction, independent engineering acceptance and clean Windows deployment
remain unperformed. See Prompt_6_Verification.md for actual verification evidence.

## Prompt 7 construction

Live installation/ticket/evidence/issue recording is available; numerical quantity
reconciliation is synthetic only until named independent acceptance. The current
method assumes a constant circular cylinder and explicitly matching reference
extents/datums; no coordinate transformations, varying-shaft/overbreak model or
defect inference is implemented. Actual and planned geometry stay separate.
Allowance values and project requirements are supplied explicitly, never universal
defaults. Strength results and review attributions are recorded, not automatically
interpreted against invented limits. No automatic founding or construction acceptance.

Total tickets do not support depth curves; explicit synchronized source readings
are required. Point plots contain no inferred depth interpolation. Reconciliation
configuration and paired measurements use a labelled JSON editor; installation,
tickets and allocations have native forms. Strata, cages and instructions are
recorded descriptions, not a geometric cage/strata interpretation engine. Issue
assignment is local text, not authenticated organizational authorization. Ledger
revisions conservatively stale all reconciliation dependencies across piles.
PDFs are bounded summaries, with full CSV/XLSX supplements and immutable snapshots.
Manual native chooser interaction, physical DPI/accessibility, large-workload
performance, clean-machine deployment and engineering acceptance are unqualified.
Static-test interpretation was introduced in Prompt8 under the synthetic-only gate below; PIT remains unavailable.


## Prompt 8 static compression tests

Conventional top-down compression only. Live raw evidence/imports are supported;
processing and Davisson, Chin-Kondner, De Beer and explicit diameter-fraction criteria
are synthetic-only pending named independent engineering validation. Algebraic benchmark
checks and passing software tests do not satisfy that gate. No approved working load,
foundation acceptance, settlement prediction, uplift/lateral/bidirectional/dynamic/PIT.
Two documented Davisson offsets remain separate; Chin is extrapolated, De Beer fitted
yield and diameter thresholds explicitly sourced. Unsupported windows give diagnostics.

Explicit gauge selection, missing-channel policy, zeros/reference changes, exclusions,
load/stage tolerances and project requirements are mandatory inputs, never universal
standard defaults. Calibration authenticity and procedure compliance require human
verification. Equal selected Chin increments and observed hold coverage are limited
software checks. Settings/method/requirement editors use labelled JSON. Design-prediction
selection currently uses a record key. Plots use stored specifications shared with reports;
raw gauge plots retain uncorrected normalized observations. Report figures cover full test.
Manual native dialogs, physical DPI/accessibility, large datasets and clean Windows remain
unqualified. Review is local attribution; live method enablement remains blocked.

QtCharts is a development adapter, documented by Qt6.10 as deprecated and commercial/
GPLv3. Module-specific distribution review remains open; no application license was
selected. A future adapter replacement can reuse the stored plot specifications.


## Prompt 9 as-built QA/QC

Live record capture/review is available; Cartesian deviations, uncertainty screening and
two-centre shaft inclination run only in labelled synthetic projects pending named method
acceptance. Compatible projected Cartesian reference declarations are required; no CRS
registry audit/transformation or datum equivalence inference. Input reference identity,
calibration/survey uncertainty and external report authenticity require accountable review.
Uncertainty screening uses explicit conservative bounds, not statistical confidence;
angular uncertainty propagation is unavailable and inclination criteria are inconclusive.
No head-only inclination, Pe/structural/group/cap/reinforcement/redistribution solver,
PIT/dynamic interpretation, automatic remedy or foundation certification.

Tolerance profiles and evidence policies are explicit versioned project decisions.
External evidence cannot be accepted without source, attribution/revision, original files
and local review. Local review names and closure-authority lists are unverified attribution.
The issue history preserves replacement relationships and reopening basis. Readiness means
only ready for accountable review when configured evidence and current reconciliation
exist; it never means certified. Mixed-reference plan figures are blocked. JSON editors
configure profiles, policies, explicit alias matching and external evidence. Long native
forms use nested scrolling; the surrounding generic draft inspector remains illustrative.
PDF row displays are bounded summaries; full literal CSV/XLSX and immutable snapshots
retain detail. Prompt 10 adds explicit-reference ZIP evidence bundles; ngfpack remains a separate backup.
Conservative cross-pile staleness is intentional. Large-workload performance, manual
choosers, physical DPI/accessibility, clean Windows and release licensing remain open.

## Prompt 10 release qualification

Demonstration only. Per-user Windows installer and runtime are unsigned. Clean Windows
without Python, fully manual native chooser/high-DPI/keyboard acceptance, complete
PRD-scale UI performance, code signing and distribution licensing remain release gates.
QtCharts GPL/commercial obligations are not resolved by a notice inventory.
PDFs have bounded row/cell excerpts with explicit CSV/XLSX/snapshot detail notices.
Excel values above the cell limit are losslessly segmented into a Long cell values
sheet; per-segment escape flags permit exact reconstruction. CSV uses labelled
table sections in one file, not separate named files per table. Evidence ZIPs resolve
only explicit original attachment references, list unresolved references, verify
hashes and enforce member/total/count limits. They are not backups or authenticated
signatures. No engineering gate was enabled by release software tests.


## Prompt 11A experimental axial response
Separate synthetic-only, single circular bored pile monotonic compression with explicit
bounded piecewise-linear user t-z/q-z curves and uniform elastic E. No automatic
serviceability approval or live engineering enablement. No group/cyclic/downdrag/
consolidation/lateral/time/rock/cracking/body-force effects. Manual calibrated copies
are non-unique and not independent validation. SI-only inputs; JSON parameter editor;
no automatic fitting. Published comparator checks mechanics for a different pile type.
Named reviewer, independent bored-pile response evidence and clean Windows acceptance
remain pending. Prior capacity outputs retain their original unsupported-SLS status.


## Prompt 11A
Experimental synthetic-only circular bored-pile monotonic load transfer; explicit SI user curves and uniform elastic E. No serviceability approval, groups, cyclic loading, downdrag, consolidation, lateral, time effects, rock sockets, cracking or body forces. Manual calibration is non-unique. Named reviewer, independently accepted bored-pile/field response and clean Windows qualification remain pending. See docs/user/Nonlinear_Axial_Workflow.md.


## Prompt 11B experimental low-strain PIT
Synthetic execution only; specialist and permitted real-field validation pending. Accessible uncapped solid circular concrete, single motion channel per separately retained impact. Explicit time zero, calibration, polarity and processing settings; no resampling, automatic averaging or exclusions. Depths are wave-speed-dependent candidate estimates; absent toe stays inconclusive. No defect type, unique section, capacity, acceptance, remediation, CSL/high-strain/group/structural analysis. ASTM D5882-16 is listed withdrawn 2025, no replacement; reinstatement work item is not an adopted standard. Exact contractual adoption is recorded, never compliance inferred. SI output and explicit s/ms/us, acceleration/velocity input units; 20 impacts and 20000 samples total. Native JSON forms, no proprietary formats, no Excel desktop/clean Windows qualification.

## Validation-evidence framework, 19 October 2026

Version/build/scope-bound evidence and three independent status axes now replace ad hoc gate tracking. Synthetic development is preserved; explicit non-synthetic preliminary operation additionally needs recorded current passing numerical evidence and acknowledgement. No production method/factor allowlist is populated. Accepted local review records require evidence and configured registrar attribution, not authenticated digital signatures. Missing genuine specialist/field evidence remains unresolved. See docs/release/Validation_Framework_Assessment.md for the complete method inventory and exact missing evidence.
# Prompt11C — current group capability and missing engineering checks

Version0.11.3.dev1 adds experimental **immediate elastic response** only:3–25 identical
vertical circular bored piles, non-collinear layout, one homogeneous approved elastic
layer interpreted as a halfspace, common head level and perfectly rigid free-standing
cap. Supplied evidenced alpha matrix and isolated linear head stiffness already including
EA; no automatic spacing law, efficiency, location-based property or empirical curve.
Static vertical actions/couples support eccentric load points with declared right-hand
axes. Tension and out-of-linear-range demands fail the supported analysis; signed
diagnostics remain, without clipping or nonlinear redistribution. Collinear groups,
unequal stiffness/geometry, layered elasticity and finite bearing boundaries are unavailable.

Group/block and individual resistance checks, structural pile/cap reinforcement,
punching/shear/bending, lateral/battered/flexible cap response, cyclic effects,
downdrag, piled-raft contact, consolidation and time-dependent settlement remain
unavailable. A converged response never establishes overall acceptance; immediate
response is not total long-term settlement. No engineering method gate is passed by
software tests. Named genuine review, representative external bored-pile group evidence,
source factor/stiffness applicability/convergence and scope-specific validation remain
pending. The published driven-pile/final-settlement comparator verifies matrix mechanics
only. Prior single-pile/PIT/capacity scopes remain separate; this entry supersedes older
blanket statements that every group response is unimplemented, not their method exclusions.

The JSON editor and editable member plan are functional but are not a graphical cap
designer or spatial mesher. Sensitivity requires full explicit alternative inputs and
provenance. Local member-basis edits create individually versioned design records;
partial setup changes are visible if a later member fails. No automatic parameter fit,
stiffness extraction from nonlinear11A predictions, field calibration or acceptance is
provided. Numerical source refinement evidence belongs to the supplied factor/stiffness
basis. Clean Windows, physical manual UI/high-DPI, Excel-desktop and signed distribution
qualification remain unperformed; no new installer or distribution license is selected.

## Prompt11D authorized generic circular-section scope (19 October2026)

`circular-explicit-strain-section/1` supplies experimental plane-section mechanics with
explicit elastic-perfectly-plastic compression-only concrete and symmetric steel laws.
Exact circular segments remove concrete bar holes; steel acts at bar centroids with
intrinsic bar bending inertia omitted. Reinforcement must be mirror symmetric about
the y-axis. No post-peak, tension stiffening, confinement or biaxial response. The N-M
plot maps the boundary of a declared strain domain; it is not a certified resistance
envelope, and inclusion or equilibrium matching never gives structural pass/fail.
Unresolved matches fail execution. Method inputs, residuals, iterations/evaluations,
strain limits, pending evidence and stale status remain reportable.

EC2 is intended only: edition pending, Annex/project provisions not adopted, licensed
copy absent, independent structural reviewer not appointed; code-specific verification
BLOCKED. Explicit strengths/moduli/limits are analysis inputs, not verified EC2 values.
Versioned draft profiles do not adopt provisions. No hidden factors, strain/block
coefficients or detailing limits. Member stability, second order, effective restraint,
SLS/crack control, durability, detailing and pile-cap models remain unavailable.
Burial does not establish restraint. No code or production approval is enabled.

Stored11A head loads and11C supported member loads can supply exact-revision axial
components; neither supplies structural bending/classification automatically. Do not
substitute an11A first-element force or11C cap moment. Factoring, action sources,
reference transfer and eccentricity accounting remain explicit. No automatic group
redistribution, soil restraint or QA issue closure. Separate as-built head sections
require exact same-pile original, approved installed diameter and head survey, actual
reinforcement evidence, compatible references/levels and the explicit right-handed
northing/easting map; second-axis deviations are unavailable. This is not a full
field-qualified as-built structural workflow or a shaft-inclination interpretation.

Analytical/SYN fixtures verify mechanics, not physical material applicability, code
resistance or independent review. Published/external circular code examples and the
genuine decisions in `Structural_Review_Enablement_Checklist.md` remain required.
The JSON editor and conceptual drawing are not a production detailing/CAD tool.
Clean Windows, physical manual UI/high-DPI and Excel-desktop checks, signed installer
and distribution qualification remain separate and unperformed for this stage.

# Prompt11F current qualification limits — 0.11.6.dev1

Current inventory: `../release/Readiness_Inventory.md`. No independent engineering
approval, authenticated local signature or production acceptance has been added.
Formal standards profiles/EC2 basis remain pending. Nonlinear/static compatible
comparison requires the same bound design UUID as well as geometry/reference declarations;
unbound and cross-pile responses can only be inspected as incompatible comparisons.
No engineering equation or hidden coefficient was introduced by final integration.
Clean offline Windows, physical high-DPI/accessibility/native chooser acceptance, actual
disk exhaustion/power loss and full interactive PRD performance workload remain unqualified.
Use short local paths; historical long-path failure is not silently declared fixed.
Unsigned local artifacts and notice inventories do not complete distribution licensing.

# Launch presentation qualification (2026-10-21)

Version 0.11.6.dev2 adds only the approved Geo.pylePRO startup presentation and
startup diagnostics. Raster branding shrinks on small screens; native stage text
and an indeterminate bar cover the artwork's decorative loading area. Simulated
display scaling and a development-host frozen build do not establish clean-machine
or physical multi-monitor/accessibility qualification. Engineering methods and
their release/review gates are unchanged. See `docs/implementation/Launch_Screen.md`.

