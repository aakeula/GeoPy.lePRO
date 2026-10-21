# GeoPy.lePRO — Prioritized improvement plan

Planning baseline: 21 October 2026  
Status: proposed backlog; work and ownership have not been independently confirmed  
Source: [Capability audit](../audits/Capability_Audit_2026-10-21.md)  
Audited repository: [aakeula/GeoPy.lePRO](https://github.com/aakeula/GeoPy.lePRO) — private  
Audited commit: `c434d5a387c2ec1b234be4d6e8352843d6cc595e`  
Audited application version: `0.11.6.dev1`

## Purpose and evidence boundary

Turn the dated capability audit into actionable work without implying that implementation, engineering review or release qualification has already occurred. This plan derives from a read-only repository/documentation assessment and selected source/test inspection. It is not a fresh audit or independently reproduced test run.

The audited package is classified **DEMONSTRATION / DEVELOPMENT**. Its recorded 409 passing source tests and development-host packaged journeys are developer-reported evidence, not tests rerun during the audit. The plan must be reconciled with subsequent commits before implementation; later completed work must not be repeated unnecessarily.

Repository placement, 21 October 2026: the existing `Prioritized_Improvement_Plan.md` was byte-for-byte identical to the supplied dated baseline, with no newer progress to merge. It is now maintained here as `docs/roadmap/Improvement_Plan.md`, alongside the dated audit. Placement and link corrections do not change item statuses, owners, acceptance criteria or release decisions. Preserve the audit's reviewed commit and evidence boundaries; update this backlog through version control with new, commit-bound evidence. The baseline does not assess later commits.

## Tracking conventions

- **P1:** foundational evidence or qualification needed for a defensible first reviewed release. These items can progress in parallel where dependencies allow.
- **P2:** release hardening, usability and maintainability. Individual items may still block the intended release; priority is not permission to skip them.
- **P3:** supervised evaluation and scope expansion. Representative field evidence needed for a method's acceptance belongs to P1 even if a wider pilot programme is P3.
- All items start **Not started — completion not verified** and **Owner: Unassigned**. Suggested roles identify skills, not appointments.
- Suggested workflow: Not started → In progress → Evidence ready → Reviewed → Closed. Use Blocked only with a stated dependency. Each closure records the deciding person, date, scope, commit/build and evidence links.
- Software implementation, automated verification, engineering validation and independent review are separate statuses. One must not silently promote another.
- Track issues in GitHub when authorized, using these item IDs and cross-links. This document does not create issues or change repository settings.

## Backlog overview

| ID | Priority | Workstream | Owner | Initial status |
|---|---|---|---|---|
| IMP-01 | P1 | Reproduce source build and test evidence | Unassigned | Not started — completion not verified |
| IMP-02 | P1 | Obtain independent engineering validation | Unassigned | Not started — completion not verified |
| IMP-03 | P1 | Approve standards and design profiles | Unassigned | Not started — completion not verified |
| IMP-04 | P1 | Qualify clean Windows deployment | Unassigned | Not started — completion not verified |
| IMP-05 | P2 | Add Windows continuous integration | Unassigned | Not started — completion not verified |
| IMP-06 | P2 | Resolve long-path and recovery limits | Unassigned | Not started — completion not verified |
| IMP-07 | P2 | Improve forms, accessibility and register scale | Unassigned | Not started — completion not verified |
| IMP-08 | P2 | Reconcile documentation and capability claims | Unassigned | Not started — completion not verified |
| IMP-09 | P2 | Resolve distribution licensing and signing | Unassigned | Not started — completion not verified |
| IMP-10 | P3 | Run supervised Nigerian pilot evaluations | Unassigned | Not started — completion not verified |
| IMP-11 | P3 | Expand solver scope according to demand | Unassigned | Not started — completion not verified |

## IMP-01 — Reproduce source build and test evidence

Priority: P1. Owner: Unassigned. Suggested role: software/release engineer. Dependencies: authorized repository access, documented Windows/Python environment and locked dependencies.

Actions:

- Check out the audit commit for historical reproduction or explicitly select a newer commit for current qualification; do not blend evidence from different versions.
- Recreate an isolated environment from the declared dependency configuration.
- Run relevant full tests, lint/dependency checks, numerical benchmarks and source qualification journeys.
- Build from clean packaging directories, verify source/bundle correspondence, and record exact artifact hashes.
- Retain permitted logs and a machine-readable evidence manifest. Redact confidential data and credentials.

Acceptance criteria:

- Evidence identifies commit, application version, runtime, dependencies, hardware/OS and commands actually run.
- Failures, skips and unperformed checks are explicit; historical counts are not copied as new passes.
- Generated artifacts identify the source that produced them. Differences from the audited record are explained.

Required evidence: test/qualification logs, environment manifest, build manifest, artifact checksums and discrepancy disposition. A reproducible software pass does not establish engineering acceptance.

## IMP-02 — Obtain independent engineering validation

Priority: P1. Owner: Unassigned. Suggested roles: independent geotechnical reviewer, structural reviewer and testing specialist as required. Dependencies: IMP-01 evidence; method specifications; adopted provisions from IMP-03 where relevant; permission-cleared datasets.

Actions:

- Select a bounded first scope, such as explicit-factor SPT, simple hydrostatic stress and supported bored-pile axial resistance, subject to reviewer agreement.
- Establish reviewer competence, independence/conflicts, scope and agreed deliverables.
- Use independently established expected results and predeclared quantity-specific tolerances.
- Obtain representative field evidence where appropriate; separate calibration data from withheld validation cases.
- Record findings, restrictions and unresolved cases against exact method/version/build.

Acceptance criteria:

- Genuine review evidence is attached and attributable; fictional test reviewers do not count.
- Reviewer decisions identify applicable inputs, methods, restrictions and evidence checked.
- Discrepancies are resolved or explicitly constrain use. Failed or unsupported cases cannot be promoted by changing labels.
- The app and reports show method-specific acceptance, experimental status and restrictions consistently.

Required evidence: engagement/scope record, independent benchmarks, permitted data manifest, comparison results, signed or otherwise verifiably attributable review disposition and validation-register entries. Local typed names/file hashes alone do not authenticate a reviewer.

## IMP-03 — Approve standards and design profiles

Priority: P1. Owner: Unassigned. Suggested roles: accountable geotechnical/structural engineers. Dependencies: licensed authorized access and project adoption decisions; coordination with IMP-02.

Actions:

- Confirm exact standard editions, amendments, National Annexes/project provisions and supported project types.
- Record clause references, factor application, model scope and source of each configuration value.
- Keep different Eurocode generations separate and preserve the distinction between characteristic and already factored actions.
- For structural work, resolve the pending EC2 edition, provisions, licensed-copy access and independent reviewer.
- Enable only implemented, validated checks. A configured standard profile does not implement missing pile-cap/member/detailing checks.

Acceptance criteria:

- Each enabled profile has a complete approved basis and independently checked examples.
- No invented defaults or factors, incompatible provisions or hidden double factoring.
- Licensed originals remain outside ordinary repository/distribution contents unless explicit rights allow inclusion.
- Missing required provisions keep the affected checks unavailable or incomplete.

Required evidence: versioned adoption register, authorized-access reference, clause/factor mapping, benchmark results and engineering review disposition.

## IMP-04 — Qualify clean Windows deployment

Priority: P1. Owner: Unassigned. Suggested role: release/QA engineer. Dependencies: reproducible artifacts from IMP-01; representative test projects; IMP-06 findings where relevant.

Actions:

- Test a clean supported Windows environment without Python/developer tools and with internet disabled during user workflows.
- Exercise installer, launch, calculations within allowed scope, reports, saving/reopening, backup/restore and uninstall.
- Test cross-version upgrades using real earlier fixtures, pre-migration backups and recovery paths.
- Check supported display sizes, native dialogs, account permissions and user-project preservation.

Acceptance criteria:

- All declared supported workflows run using bundled dependencies.
- Upgrade and uninstall preserve user data as documented.
- Failures recover safely; unsupported platforms/paths are documented rather than silently accepted.
- Evidence distinguishes clean-machine tests from development-host proofs.

Required evidence: clean-environment specification, installer/build hashes, executed checklist, logs/screenshots, upgrade/restore comparisons and outstanding-defect register.

## IMP-05 — Add Windows continuous integration

Priority: P2. Owner: Unassigned. Suggested role: developer/release engineer. Dependencies: reproducible commands from IMP-01; authorized workflow configuration.

Actions:

- Add Windows CI for tests, architecture boundaries, lint, dependency checks and appropriate packaging smoke tests.
- Run checks on intended pull-request/push events with least-privilege permissions.
- Retain permitted logs and artifact manifests tied to exact commits.
- Separate fast checks from lengthy qualification jobs. CI must never manufacture engineering approval or publish releases automatically without authorization.

Acceptance criteria: at least one completed run on the intended commit; failures are visible; secrets/confidential data are excluded; retained evidence is reproducible. A hosted Windows runner is not automatically equivalent to the clean-machine qualification in IMP-04.

Required evidence: workflow files, run URLs, job outputs, artifact manifest and workflow-permissions review.

## IMP-06 — Resolve long-path and recovery limits

Priority: P2. Owner: Unassigned. Suggested role: Windows/persistence engineer. Dependencies: reproducible path and recovery cases; packaged application from IMP-01.

Actions:

- Reproduce the recorded failure at a 283-character directory path and establish the actual supported path envelope.
- Fix the underlying issue where practical, or validate paths early and present a clear supported limit.
- Exercise Unicode paths, export interruption, write denial, disk exhaustion, unavailable backups and failed project publication.
- Verify atomicity/recovery of database plus external evidence/report files.

Acceptance criteria: regression cases reproduce and then verify the fix or documented constraint; no false successful saves; existing committed projects/artifacts remain intact. Fault injection and physical/OS observations are recorded separately.

Required evidence: reproduction details, regression results, packaged-system checks, recovery integrity checks and updated user guidance.

## IMP-07 — Improve forms, accessibility and register scale

Priority: P2. Owner: Unassigned. Suggested roles: desktop developer and engineering users. Dependencies: current workflow inventory and representative datasets; IMP-04 operator access.

Actions:

- Replace technical JSON setup controls with validated, unit-labelled task forms where appropriate.
- Preserve advanced configuration without requiring ordinary users to edit implementation structures.
- Add pagination/lazy loading to large registers and avoid loading unnecessary attachments eagerly.
- Improve keyboard paths, focus, labels, DPI behaviour, plot legibility and native Save As interaction.
- Measure startup/navigation/calculation/cancellation against declared workload targets on documented hardware.

Acceptance criteria: representative users can complete core workflows without editing JSON; small-screen/high-DPI paths are usable; reference-workload results are measured and exceptions documented. No implementation formula duplication in forms.

Required evidence: operator-task results, UI captures, accessibility checklist, performance measurements and regression tests.

## IMP-08 — Reconcile documentation and capability claims

Priority: P2. Owner: Unassigned. Suggested role: technical lead/documentation owner. Dependencies: current inventory and findings from other workstreams.

Actions:

- Align the PRD status, architecture, dependencies, README and user guides with the actual code.
- Preserve historical stage reports as dated records; identify the current authoritative inventory.
- Clearly state that groups are bounded elastic response, structural sections are generic, and some original planned methods are not enabled.
- Keep the dated audit unchanged and add later assessments with their own commit references.
- Maintain links from requirements to implemented scope, tests, review evidence and known limitations.

Acceptance criteria: no claim of a supported capability without evidence; no contradiction between enabled UI, method register and release description; dependencies documented as implemented rather than forcing unnecessary rewrites to match an early proposal.

Required evidence: documentation diff, reviewed capability matrix and working links to commit-bound evidence.

## IMP-09 — Resolve distribution licensing and signing

Priority: P2. Owner: Unassigned. Suggested roles: product owner, release engineer and appropriate licensing adviser. Dependencies: intended distribution model and dependency inventory.

Actions:

- Select application distribution terms and review obligations for Qt and other bundled components.
- Prepare required notices/materials and confirm handling of fonts, artwork, benchmark data and templates.
- Establish authorized signing ownership if signed distribution is planned; protect signing keys outside the repository.
- Produce immutable installer artifacts, checksums and accurate release classifications.

Acceptance criteria: distribution obligations for the chosen model are addressed; signatures are verified if claimed; unsigned status is disclosed otherwise. No public release or visibility change is implied by this plan.

Required evidence: approved licence/distribution decision, third-party inventory/notices, required materials, signing verification where applicable and release manifest.

## IMP-10 — Run supervised Nigerian pilot evaluations

Priority: P3. Owner: Unassigned. Suggested roles: pilot engineering lead, independent reviewer and site/testing partners. Dependencies: bounded qualified pilot scope, IMP-01/04, permission-cleared records and appropriate IMP-02/03 review conditions.

Actions:

- Select representative permitted projects and retain their investigation, construction, test and survey provenance.
- Run alongside existing independently checked workflows; do not substitute unreviewed application decisions for required professional decisions.
- Collect numerical discrepancies, usability issues, report omissions and practical data gaps.
- Keep calibration, validation and general user feedback distinct.

Acceptance criteria: consent/data permissions and limitations are documented; comparisons are reproducible; findings have accountable dispositions; pilot success is not generalized beyond its scope.

Required evidence: pilot protocol, anonymized/controlled data references, comparison dossier, user feedback and review decisions. Field validation essential to an initial method's acceptance is undertaken under IMP-02 rather than postponed to this wider programme.

## IMP-11 — Expand solver scope according to demand

Priority: P3. Owner: Unassigned. Suggested roles: engineering/product leads and specialist developers/reviewers. Dependencies: stable core, prioritized user needs and evidence/resources for each proposed method.

Candidate capabilities: pile-group/block resistance; consolidation and long-term settlement; lateral/uplift response; driven piles; validated structural/cap checks; shallow foundations/rafts; CPT/CPTu interpretation; supported cross-sections; additional testing or sensor integration.

Acceptance criteria for each addition:

- Separate specification, physical assumptions, applicability and data contract.
- Independent benchmark/validation plan and review ownership.
- Usable workflow, immutable provenance, report provider and change propagation.
- Versioned migrations and regression tests protecting existing results.
- Experimental status until the applicable engineering review gate is met.

Required evidence: feature-specific specification, implementation/test results, reviewer dossier, updated scope register and qualification results. Do not imply every candidate is committed roadmap scope.

## Suggested execution sequence

1. Establish the baseline with IMP-01, reconcile current claims through IMP-08 and automate repeatable checks through IMP-05.
2. Progress standards adoption and independent engineering evidence through IMP-03 and IMP-02 in parallel with Windows qualification and reliability work through IMP-04 and IMP-06.
3. Improve operator workflows/performance through IMP-07 and resolve distribution decisions through IMP-09.
4. Conduct bounded supervised pilots under IMP-10; feed findings back into verification and review.
5. Select individual scope additions under IMP-11 only where demand and validation resources justify them.

Do not wait for every advanced method before qualifying a narrower release. Conversely, one reviewed method does not approve the entire application.

## Release decision checklist

- [ ] Intended release scope and supported conditions are explicit.
- [ ] Current source and artifacts have reproducible, commit-bound verification evidence.
- [ ] Applicable standards/configurations have genuine adoption and review evidence.
- [ ] Methods claimed as reviewed have scope/version/build-specific independent decisions.
- [ ] Unsupported, experimental and incomplete assessments remain visible in the UI and reports.
- [ ] Clean Windows installation/offline/upgrade/recovery checks cover the intended scope.
- [ ] Critical platform, data-integrity, report and usability defects are resolved or constrain release scope.
- [ ] Distribution/licensing and actual signing status are documented.
- [ ] Capability matrix, user guidance and known limitations match the delivered build.
- [ ] An accountable release decision identifies remaining restrictions and evidence.

No boxes are checked by creating this plan. No remote files, issues or release settings are changed by this document.
