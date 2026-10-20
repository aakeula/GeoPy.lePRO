# Experimental circular-section analysis

Prompt11D authorized numerical scope, version0.11.4.dev1,19 October2026.
Eurocode2 is the intended standards family only. Edition pending confirmation;
National Annex/project provisions not adopted; licensed copy not supplied;
independent structural reviewer not appointed. Code-specific verification is BLOCKED.

This workflow predicts section resultants for explicitly supplied material laws and
strain limits. It does not establish code resistance, member adequacy or foundation
acceptance. The N-M plot is the image of a bounded strain domain, not a certified
resistance envelope. Do not use plot inclusion as a structural pass/fail test.

## Run the complete synthetic demonstration

1. Launch `.venv\Scripts\python.exe -m geopy_lepro` from the repository, or the
   complete experimental `dist/p11d/GeoPy.lePRO` directory distribution when built.
   Create a new project with **Synthetic project** explicitly selected. Use a
   distinctive code such as `SYN11D`. Existing project data are not replaced.
2. Open **Foundation Design > Experimental RC sections**. Choose **SYNTHETIC
   demonstration**. The editor contains a1m diameter circular section with four
   artificial bars/material laws and an explicitly attributed axial action pair.
   These inputs are numerical fixtures, not recommended design values.
3. Inspect the complete JSON, reinforcement table and conceptual drawing. Bar
   x/y/diameter values are metres; material stresses/moduli are kPa; strain is
   dimensionless. To edit reinforcement, change the table then **Apply bar edits**.
   Add/remove rows explicitly. Geometry and material settings remain in the editor.
4. **Record standard-profile draft** optionally records the displayed pending EC2
   profile. This creates a separate reportable activity; it does not adopt a standard.
   Changing its edition/provisions requires a different visible profile version.
5. **Record SYN analytical benchmarks** records the independently derived expected
   values before running the kernel and stores actual numerical evidence. Software
   verification can pass while engineering validation remains **not assessed** and
   independent review **pending**, unnamed. This action is for synthetic projects.
   Existing packages require the Validation & Reviews impact/rerun workflow.
6. **Save setup revision**, then **Run numerical section analysis**. Saved editor
   values must exactly match the run input. Cancellation discards partial results.
   A completed calculation remains **EXPERIMENTAL / overall INCOMPLETE**. A failed
   equilibrium match has execution **failed** and explicit unresolved diagnostics.
7. Inspect the conceptual section, strain-boundary N-M response, bar/concrete strain
   and stress plots. The full result contains raw and normalized/factored action
   components, reference transfers, each bar force/stress/strain, concrete profiles,
   iteration/evaluation counts, optimizer messages, residuals and strain admissibility.
8. To compare sampling, copy the complete saved model into a list entry
   `{"label":"Refined boundary","model":{...}}` in the sensitivity editor and
   explicitly double `settings.edge_subdivisions`. Up to four variants are allowed.
   Each variant's complete input is retained; the original prediction is preserved.
9. Use the module's **Generate report / figure**, **Preview**, and native **Save As**
   controls. PDF, CSV, XLSX, PNG, SVG and evidence ZIP are available for meaningful
   section activities. Scroll down to the module controls; the shell's generic draft
   controls are a separate activity. Issued artifacts appear in **Reports**. Export
   reads snapshots and never reruns the calculation. Regeneration creates a new
   report revision. Spreadsheets store literal, formula-protected values.
10. Enter review notes and **Submit review notes** for the selected stored run. This
    records a pending submission, not an independent acceptance. Save/close/reopen
    the project or restore its `.ngfpack`; models, immutable runs, evidence, review
    history and report-register entries remain available. Editing a linked source or
    setup marks dependent results stale; explicitly reassess/save/recalculate.

## Explicit model inputs

Use **New blank setup** for real input: no diameter, bars, actions, material values
or numerical settings are filled. The schema is also demonstrated in the clearly
labelled `examples/structural/SYN_circular_section.json`; do not copy artificial
properties into real project records.

Supported section: solid circular concrete;2–100 non-overlapping circular bars,
strictly inside the circle; reinforcement mirrored about the y-axis and at least
two distinct bar y-levels. This avoids silently discarding a second bending axis.
Plane sections, perfect bond, compression-only concrete and symmetric steel use
explicit elastic-perfectly-plastic laws. No code factors, confinement, tension
stiffening, post-peak softening or intrinsic bar bending stiffness are supplied.
Each law requires `E_kPa`, `plateau_kPa`, `limit_strain`, `model`, `category`,
`source`, `uncertainty` and `applicability`. Categories are measured, assumed,
correlated or calibrated; attribution does not validate a law.

`settings` requires integer `edge_subdivisions`4–200 and `max_iterations`10–1000,
positive `optimizer_tolerance`<=1e-6 and explicit N/M equilibrium tolerances
<=0.1kN/0.1kNm. These are numerical guards, not code coefficients. The example uses
1e-14,1e-4kN and1e-5kNm. Exact piecewise circular integration uses no spatial mesh;
sampling refinement is not a mesh-convergence claim. The root refinement is accepted
only with improved residuals and admissible strains. Numerical matching does not
determine a unique ultimate failure mode or an approved design resistance.

## Actions and stored source links

Compression N positive, positive Mx compresses positive y, right-handed z down.
`section_reference` explicitly identifies the centroid in the declared reference
system. Every action requires the same target centroid, a source reference, units,
an explicit characteristic/already-factored classification, component sources and a
separate bending source. A missing M is incomplete; zero requires an explicit source
or attributed assumption. Characteristic components require their own supplied
positive factors and sources. Already-factored components prohibit another factor.
No project combination or material factor is supplied automatically.

Moment transfer is `M_new=M_old+N*(y_old-y_new)`. Separate `Pe` adjustments require
unique eccentricity IDs explicitly declared absent from the source. An included ID
cannot be added twice. Second-axis offsets and incompatible reference systems block.
There is no hidden spatial/CRS transformation.

`source_links` accepts exact `key`, `revision` and `role`. For `axial_action` also
record `action_id`, `component_id`, and zero-based `variant` plus either:

- 11A `settlement:job`: `step`; source N is the selected applied head load.
- 11C `group:job`: `case`, `pile_uuid`; source N is the selected supported member
  axial head load. Cap Mx/My are balanced by axial couples and are not section Mx.

The component's raw normalized N must equal the selected stored value. Source M,
factoring and reference declarations still require explicit engineering attribution.
Other source roles are `geometry`, `survey`, `installation`, `context`. Every linked
record is captured at its exact current revision and participates in stale propagation.
Non-synthetic preliminary execution requires current-build passing verification
evidence and an explicit preliminary policy in **Validation & Reviews**. Populate that
package from permitted independent expectations, actual current-build runs and managed
evidence; a typed result alone is not independent engineering review. The built-in SYN
fixture helper does not populate actual project material/geometry records.

## Separate as-built section assessment

Create a separate setup (`assessment_kind="separate_as_built_section"`), retaining an
exact `original_analysis` key/revision and the same `pile_uuid` in both setups. Link
current approved `qa:survey` and `construction:installation` revisions of that pile,
actual reinforcement evidence/source, and a geometry-reconciliation explanation.
Actual diameter must match the installed record. Head survey and actual cutoff level
and vertical datum must match. The explicit survey axis map is
`x_northing_y_easting_z_down`; target x/y must match the surveyed northing/easting
and reference system. A second-axis offset is unavailable; no biaxial component is
discarded. This bounded path covers an attributed head-section comparison only.
It does not infer shaft inclination, actual reinforcement or group redistribution.
Supply properly sourced actions and account for eccentricity once. No QA issue is
closed by the section result. Local source approval remains distinct from independent
method validation. Full field as-built engineering qualification remains pending.

## Reviews and unsupported checks

See `Structural_Review_Enablement_Checklist.md` for the genuine evidence needed to
adopt a versioned EC2 profile. Formal structural conclusions, code-specific pile-cap
checks, detailing compliance and production approval are disabled in the application
service, even if input JSON claims approval. Member stability, slenderness, second
order, restraint, exposed/scour/weak lengths, SLS, durability and detailing are separate
unresolved checks. Burial is not evidence of lateral restraint. All drawings are
conceptual. This stage supplies no cap strut-and-tie, shear, punching, bearing,
anchorage or reinforcement design and no new geotechnical capacity method.
