# Prompt 11F implementation and readiness inventory

Version **0.11.6.dev1**, 21 October 2026. Classification: **DEMONSTRATION / DEVELOPMENT**.
This is an inspection of the actual services, kernels, persistence adapters, widgets,
report providers and tests, not a claim that every item in the PRD is complete.
Current commands and observed outcomes are in `../implementation/Prompt_11F_Verification.md`.
Final source suite:409passed; all listed module test files passed. Final frozen runner:
10journeys passed. Earlier stage logs qualify their own versions only. Every method below awaits genuine
independent engineering acceptance. No test pass supplies a reviewer decision.

| Module | Implemented scope | Incomplete / unavailable | Verification source | Standards / engineering gate | Reports |
|---|---|---|---|---|---|
| Projects / basis | Local SQLite directory, immutable evidence, revisions, single writer, schema migration backup, ngfpack restore | Shared editing, encryption, authenticated signatures, cloud sync | integration/test_projects.py, ui/test_durable_shell.py; release/reliability journeys | Basis records are local attribution, not authenticated adoption | PDF/CSV/XLSX; referenced-evidence ZIP |
| Imports | Eight investigation/design/survey datasets, CSV/XLSX templates, mapping, explicit units/references, preview, validation, exclusions, atomic commit | OCR, proprietary formats, automatic ambiguous-date/decimal resolution | integration/test_imports.py, ui/test_import_wizard.py, native import proof | No inferred properties from examples; source bytes/hash/row preserved | PDF/CSV/XLSX; evidence ZIP |
| Investigation | Explicit-factor N60, bounded sand square-root overburden normalization, hydrostatic piecewise stress, borehole/SPT/stress display | Empirical property correlations disabled; perched/artesian/flow models and cross-sections unavailable | engineering_benchmarks/test_investigation.py, integration/test_investigation_workflows.py | Explicit factors and applicability; method dossiers Investigation_v1.md; independent scope review pending | PDF/CSV/XLSX/PNG/SVG; ZIP where evidence exists |
| Ground modelling | Ordered layers, parameter categories/sources/uncertainty, observation/sample/lab links, alternative water/model records, local review states | Spatial interpolation, automatic design parameters, authenticated approval | Investigation integration/UI tests | Approved *local record* does not approve method; groundwater/model revisions explicit | PDF/CSV/XLSX; meaningful stored plots only |
| Pile design | Circular bored axial compression, explicit alpha/beta shaft and documented clay/sand base models, resistance/action breakdown and spawned jobs | Driven/uplift/lateral/rock/downdrag; formal ULS profiles unconfigured, no automatic SLS/structural acceptance | engineering_benchmarks/test_axial_piles.py, integration/test_pile_workflows.py | Exact edition/annex/clauses/authorized factor review missing; formal allowlist empty | PDF/CSV/XLSX/PNG/SVG/ZIP |
| Construction | Same-pile installation/inspections, tickets/deductions/allocations, cylinder/ledger reconciliation; paired level/volume observations | No defect inference from volume ratio; no depth curve from ticket totals alone | engineering_benchmarks/test_concrete_reconciliation.py, integration/test_construction.py | Explicit project geometry/allowances; execution standards adoption separate | PDF/CSV/XLSX/PNG/SVG/ZIP |
| Static compression | Calibrated channel data, branches/holds, explicit Davisson/diameter fraction/Chin-Kondner/De Beer windows, diagnostic outcomes | Procedure compliance not inferred; no automatic acceptance/failure capacity; unstable/insufficient fits inconclusive | engineering_benchmarks/test_static_tests.py, integration/test_static_workflows.py | Adopted test procedure/edition/calibration and criterion applicability/reviewer pending | PDF/CSV/XLSX/PNG/SVG/ZIP |
| Nonlinear settlement | Single circular bored pile, monotonic compression, explicit piecewise t-z/q-z, pile elasticity, convergence/mesh/step sensitivity, stored-test comparison and separate calibration revisions | Groups/cyclic/consolidation/downdrag/lateral/time effects; no automatic serviceability approval | unit/test_settlement.py, integration/test_settlement_workflows.py | Numerical identities not field validation; external representative response/specialist acceptance pending | PDF/CSV/XLSX/PNG/SVG/ZIP |
| PIT | Documented text signals, repeats, reversible baseline/integration/filter/gain settings, wave-speed/time-zero uncertainty, reflectograms and local specialist interpretation history | Proprietary binary adapters/high-strain/CSL, unique defect/area reconstruction and automatic acceptance | unit/test_pit.py, integration/test_pit_workflows.py | Adopted procedure unresolved; historical D5882-16 status in dossier; real ground truth and specialist pending | PDF/CSV/XLSX/PNG/SVG/ZIP |
| Groups | Bounded immediate linear elastic interaction, identical vertical piles, explicit reciprocal influence/stiffness evidence, cap compatibility/equilibrium and sensitivity | Consolidation, nonlinear soil response, block/group resistance, cyclic and structural cap design | unit/test_groups.py, integration/test_group_workflows.py | Artificial interaction examples not physical spacing laws; isolated-response/interaction applicability evidence pending | PDF/CSV/XLSX/PNG/SVG/ZIP |
| Structural | Generic circular strain compatibility with explicitly supplied material models/limits; N-M response, action factoring/axes/references and as-built guards | Formal structural pass/fail, code pile caps, detailing, biaxial/slenderness and production approval disabled | unit/test_structural_*.py, integration/test_structural_workflows.py | Intended EC2 only: edition pending, Annex/provisions not adopted, licensed copy absent, independent structural reviewer unappointed | PDF/CSV/XLSX/PNG/SVG/ZIP |
| As-built / QA | Distinct survey/design coordinates, compatible Cartesian comparison, configured tolerances, evidence checklist, issue disposition/authorized local closure and draft dossier | No inclination from one head point; Pe screening is not structural acceptance; no automatic completion | engineering_benchmarks/test_quality.py, integration/test_quality_workflows.py | Project tolerance/evidence authority must be supplied; local closure not digital signature | PDF/CSV/XLSX/PNG/SVG/evidence ZIP |
| Monitoring | Offline instruments/series, manual/CSV/XLSX, explicit baselines, UTC rates, exact-epoch differentials, configured thresholds, quality/overdue events, acknowledge/investigate/close history | Sensors/cloud/external alerts/closed-app scheduler; interpolation, uncertainty propagation, automatic event closure or safety diagnosis | unit/test_monitoring.py, integration/test_monitoring_workflows.py, native monitoring proof | Limits require their source and engineer; field reference stability/calibration/applicability and reviewer pending | PDF/CSV/XLSX/PNG/SVG; ZIP only with referenced evidence |
| Validation & Reviews | Exact method/version/build/scope packages, benchmark origins/tolerances, evidence hashes, independent status axes, restricted decisions and impact history | Genuine identity/signature authentication; seeded acceptance deliberately absent | integration/test_validation_reviews.py, native validation proof | Pending reviewer may be unnamed; typed name/hash cannot authenticate identity | PDF dossier, CSV/XLSX register, referenced-evidence ZIP |

Report options are capability-driven from the immutable activity, not from this table.
Plots are unavailable for activities without stored plot data; ZIP includes only
explicitly referenced, permitted originals. PDF is the common summary. CSV retains
named table sections in one file; a separate-file CSV bundle is still unavailable.
Some setup editors use validated JSON and require training. Large registers currently
load into memory; interactive paginated reference-workload qualification is open.

## State and integration contracts inspected

- UUID/project ID is authoritative. Borehole/sample IDs resolve within the project;
  import duplicates cannot silently overwrite. Design and surveyed positions remain
  distinct. Pile UUID is retained in construction, static tests and QA. Group member
  design UUIDs and cap/group reference frames are explicit. Monitoring point/series IDs
  are distinct from optional linked pile IDs. No equality is inferred from coordinates.
- SI numerical units, explicit source conversions, datum/reference metadata, positive
  depth/down movement and declared action axes persist in inputs and outputs. Stress
  uses the selected hydrostatic scenario, not an unlabelled latest water observation.
- Action adapters declare factoring state, target/source reference and included
  eccentricities. Structural guards reject second factoring or repeated eccentricity.
  Group action hand-off is bounded; no unsupported redistribution is silently applied.
- Nonlinear/static comparison now requires a bound design UUID for a compatible
  same-pile result. Unbound/cross-pile comparisons remain reportable as incompatible.
  Predictions/calibrated copies and independent validation observations stay separate.
- Execution/review/freshness are separate. Changed groundwater/soil/model/design/action,
  processing/survey or monitoring-baseline records preserve historical snapshots and
  mark declared/conservatively related outputs stale. Recalculation is explicit.
  Version/build changes do not inherit method acceptance. See per-module integration
  tests plus the current same-project release journey for exercised paths.
- Shared ActivityTools and central register provide Generate, Qt preview and native
  Save As. Module proofs automate destination choosers; physical operator acceptance
  of every activity remains unperformed. Reports render stored data, never rerun kernels.

## Release blockers versus intentional exclusions

Production blockers: no independent method acceptance/representative external field
validation, formal standard profiles incomplete, clean offline Windows qualification
unperformed, signing/distribution licensing obligations unresolved, manual accessibility/
physical DPI and full interactive workload targets unqualified. Long directory paths
failed historically and remain unsupported pending qualification; use short local paths.

Intentional exclusions are the unsupported methods in the table. Missing standards or
reviewers are evidence gates, not defects repaired with fictional coefficients/names.
This package is suitable for development demonstrations and preparation for engineering
review; it is not an engineering-approved or production release.
