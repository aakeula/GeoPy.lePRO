# Genuine structural-basis and review requirements

19 October2026 / Prompt11D / generic numerical method0.11.4.dev1.
This is an outstanding-evidence checklist, not a statement of compliance.

| Required record | Current status | Precisely what must be supplied/decided |
|---|---|---|
| Standards family | Eurocode2 intended | Confirm the exact applicable part(s), project jurisdiction and intended use |
| Structural standard edition | Pending confirmation | Exact designation, year, amendments/corrigenda, authorized document reference; each edition gets a separate profile/version |
| National Annex | Not adopted | Country, exact compatible edition/amendments, applicable NDP selections; or a documented project decision where no Annex applies |
| Project provisions | Not adopted | Approved deviations, action combinations, execution/material specifications and project-specific applicability |
| Licensed-copy location | Not provided | Authorized accessible document location and controlled references; do not redistribute standards text |
| Independent structural reviewer | Not appointed | Genuine name, organization, qualifications, registration where applicable, relationship/conflicts and independence declaration |
| Code-specific verification | BLOCKED | Approved basis, clause-to-implementation mapping, independent numerical evidence and authorized review |

## Clause and parameter mapping required before a code profile can be enabled

Clause numbers are deliberately pending the exact adopted edition. The reviewer must
identify and record the actual numbers/tables/figures and amendment status for each
topic below. A catalogue entry or teaching example is insufficient. Do not mix
coefficients from different editions or assume an Annex applies to another edition.

1. Design situations, action classification and combinations: applicable structural
   and geotechnical action references, characteristic/design values, combination and
   action factors, accidental eccentricity/imperfections, transfer of head/section
   actions, axes and reference point. Decide how already-factored supplied actions
   are certified and how duplicate factoring and duplicate `Pe` are prevented.
2. Concrete and reinforcement: strength definitions and grades; characteristic versus
   design strengths; partial factors and permitted modifications; modulus definitions;
   stress-strain equations or permitted equivalent blocks; every adopted coefficient,
   strain-domain limit, strain pivot, reinforcement ductility assumption and any
   confinement treatment. Document applicability to bored piles and construction
   conditions. The generic elastic-perfectly-plastic laws are explicit analysis inputs,
   not an implemented Eurocode material profile or normative ultimate strain domain.
3. Section resistance: force/moment sign conventions, displaced-concrete treatment,
   permitted strain-domain construction, axial limits, interaction interpolation,
   failure-mode classifications and limits, biaxial exclusions, equilibrium/convergence
   tolerances and the intended interpretation of action demands. Review independent
   pure compression, pure bending and combined circular-section benchmarks covering
   yielding, limiting strains and reinforcement arrangements. Independently assess
   the finite bar-area idealization and supplied material-law applicability.
4. Member adequacy: effective lengths, end restraints, unsupported/exposed/scour and
   weak-ground lengths, slenderness limits, geometric imperfections, second-order
   effects, creep, stiffness definitions and soil restraint evidence. Decide the exact
   boundary between section and member checks. Do not treat burial as full restraint.
5. SLS/durability/detailing: applicable crack and stress limits, cover/exposure/service
   life, execution tolerances, minimum/maximum longitudinal reinforcement, spacing,
   transverse reinforcement/confinement, laps, anchorage/development and construction
   joints. No compliance field becomes passed merely because the generic solver runs.
6. Future bounded pile-cap scope: explicit supported arrangement, cap/column/pile
   geometry and compatible reactions/load path; adopted strut/node/bearing models and
   effective dimensions; tie reinforcement and anchorage; flexure/shear/punching and
   interfaces. Record all coefficients/factors, clauses, independent examples and
   exclusions. This release implements none of these code-specific cap checks.
7. As-built applicability: approved actual section and reinforcement evidence,
   measured coordinate/reference/level uncertainty, construction differences, the
   source of redistributed actions where applicable, and how uniaxial limitations
   affect eccentric surveyed piles. A head-only survey does not establish inclination;
   a numerical section response cannot automatically close a QA departure.

## Independent evidence and decisions

For the exact method/profile version and software build, provide permitted benchmark
originals, hashes, input definitions/units, expected outputs, independence of expected
results and tolerances declared before evaluation. Numerical tests must cover
equilibrium, compatibility, integration/sampling refinement, boundary cases, missing
inputs, unsupported conditions and report consistency. Include independently published
or externally checked circular-section examples using the actual adopted model;
generic hand-integral fixtures alone do not validate a code implementation.

The reviewer must record scope reviewed, evidence reviewed, findings, unresolved
issues, applicability decisions, restrictions, date and attached review document.
An authorized local decision-registration record is required by Validation & Reviews.
Typed names are attribution, not authenticated signatures; file hashes establish
integrity, not reviewer authenticity. Confidential datasets and signed documents
belong in the project's managed evidence store, outside version control by default.

Accepted/restricted decisions apply only to the exact version/build/scope. Equation,
factor, numerical dependency or processing changes require an impact assessment and
revalidation where indicated; historical approval must not silently transfer. Software
verification, engineering validation, independent review and freshness remain distinct.
Even a genuinely reviewed generic numerical method does not automatically enable an
EC2 profile or formal structural acceptance: those additional implementations and
scope-specific evidence must be completed first.
