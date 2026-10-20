# Experimental pile-group immediate response

GeoPy.lePRO 0.11.3.dev1. Run `.\.venv\Scripts\python.exe -m geopy_lepro`
(from PowerShell use `.\.venv\Scripts\python.exe -m geopy_lepro`). The new tab is
**Foundation Design > Experimental pile groups**. Earlier capacity and 11A tabs
retain their separate methods and scope. PIT completion is not required.

## Complete synthetic demonstration

1. Create a project explicitly labelled **SYNTHETIC** (project synthetic flag true).
2. Open the experimental pile-group tab and choose **Create SYNTHETIC demonstration**.
   This records artificial observations, one homogeneous interpretation, a water
   scenario and four registered member geometries. Its simulated local ground
   review is not independent engineering acceptance. No capacity result is fabricated.
3. Choose **Record SYN numerical benchmarks** once. Fixed independent hand-balance
   and published mechanics expectations are persisted before a spawned worker
   produces actuals. Inspect the six results and open **Validation & Reviews**:
   software verification passed, engineering validation not assessed, independent
   review pending, reviewer unnamed. A pass never approves the group method.
   Existing packages are preserved; subsequent attributed runs/impact assessments
   are recorded through Validation & Reviews rather than replacing expectations.
4. Inspect the JSON parameters and their source/category/units/uncertainty/applicability.
   The off-diagonal0.2 coefficients and isolated10000kN/m stiffness are artificial
   arithmetic inputs, not engineering recommendations or properties inferred from
   the site. Select **Save setup revision**, then **Run and compare baseline**.
5. Inspect the plan, cap translation/rotations, member actions/movements, residuals,
   spacing and condition diagnostics. The four-pile concentric example gives100kN
   each, immediate cap movement0.016m with interaction and0.010m without interaction.
   The eccentric case has explicit right-hand moments and does not force equal load.
   Native response legends use Vn for variant order, An for action order, I for
   interaction and B for independent baseline; full names remain in the table and
   cap summary. Plan Loadn markers follow action order. Plan axes have display padding.
6. Use **Generate report**, **Preview**, and native **Save As** for PDF, CSV/XLSX,
   PNG/SVG or evidence ZIP. Setup, analysis/comparison and review-submission activities
   appear in the central report register. Exports use saved snapshots, never recalculate.
7. Optional sensitivity: in the sensitivity JSON provide a list of `{label, model}`
   with a full copy of the setup and explicitly changed inputs/provenance/evidence.
   Halving isolated stiffness doubles movements in this artificial linear example.
   Changed spacing or ground needs a reassessed, evidenced coefficient basis;
   the app does not supply a spacing-to-interaction formula. Maximum four variants.
8. Enter review/submission notes and **Submit review notes**. This records an activity
   with the selected immutable analysis, not an independent acceptance. Record a genuine
   method review, evidence/restrictions/authority in Validation & Reviews when supplied.
9. Close/reopen or backup/restore the project; input and result revisions, evidence
   and reviews remain. Change a source design, coordinate/material basis, ground or
   water revision: dependent results become stale. Explicitly re-establish approved
   sources, factor/stiffness applicability and recalculate; history is preserved.

## Existing project members and explicit parameters

Select3–25 distinct registered designs, matching ground and water records, then
**New from selected piles**. Engineering inputs start blank. The model requires:

- Identical vertical circular bored-pile diameter, length, EA and common head level.
  Each member links exact UUID/key/design revision. EA is pile material axial
  stiffness in kN, not a geotechnical resistance. Group setup does not run or change
  capacity methods. Member design `group_basis` holds x_m,y_m,EA_kN,crs and
  coordinate_kind=`design`; raw surveyed coordinates remain distinct.
- One current locally approved homogeneous layer covering the piles; explicit
  representative/characteristic/design Es(kPa) and nu(unit`1`) parameter IDs/values,
  plus the matching approved hydrostatic water revision. The half-space continuation
  is an interpretation requiring evidence, not proof that investigations reach infinity.
- Cartesian SI design coordinates, datum, cap reference/level, axes
  `right_handed_z_down`, and applied-load/dead-weight convention. Head displacement
  is w0+theta_xY-theta_yX; Mx=sum(PY), My=-sum(PX). Load-point eccentricity is added
  to the explicitly entered couples. Do not count that eccentricity twice.
- Common isolated linear head stiffness k(kN/m), compression working-range limit,
  source/category/uncertainty/applicability, managed evidence IDs and exact D/L/EA/
  ground/water basis. k must already include elastic pile shortening; no PL/EA term
  is added. Optional `single_pile_run` `{key,revision}` is a matching current11A
  evidence link; it does not generate k or justify linearity/interaction automatically.
- Full symmetric dimensionless pair alpha matrix (unit diagonal), evidence and exact
  geometry/ground/reference basis. Positive definiteness and conditioning are checked.
  No coefficients or efficiency factors are generated from coordinates or Nigerian location.
- Explicit vertical action/couple/load-point cases, numerical residual tolerances and
  condition ceiling; every unsupported-condition declaration must be consciously confirmed.

The editable plan table updates the draft JSON. **Store member bases** explicitly
creates design revisions for changed coordinates/EA; supply source/reason. Earlier
committed member updates remain visible if a later member fails; reload before retry.
**Reassess factor/stiffness basis** needs explicit rationale and binds supplied
coefficients to the revised inputs; it is an attributed declaration, not verification
that those factors are physically appropriate. Attach genuine sources through Audit &
Files or Validation & Reviews; use their managed attachment IDs. Save and run again.

Non-synthetic preliminary use additionally requires a current-build passing validation
package and explicit preliminary-use policy for `elastic-group-interaction/1` in
Validation & Reviews. Failed verification, missing parameters, stale sources and
unsupported conditions block execution. A single-pile approval never approves groups.

## Interpretation and limitations

This is an immediate elastic head-flexibility superposition model, not nonlinear group
t-z/q-z analysis. No pile mesh is solved here. Source coefficient/stiffness convergence
is the evidence supplier's responsibility. Negative pile actions are retained as
unsupported tension diagnostics, never clipped or redistributed. Loads beyond the
supplied linear working range and residual/condition failures do not issue successful
predictions. Cancellation discards partial batch output; interrupted jobs recover as failed.

No individual/group/block ultimate resistance, universal efficiency, cap reinforcement,
punching/shear/bending, lateral/battered/flexible-cap response, yielding, cyclic,
downdrag, piled-raft contact, consolidation or time-dependent settlement is assessed.
Unequal piles/stiffness, collinear layouts and layered elasticity are unavailable.
Overall assessment remains **INCOMPLETE** even for a converged supported response.
Published driven-pile/final-settlement mechanics examples are not physical validation
of immediate bored-pile predictions. Synthetic results are not field validation.

Independent engineering review needs the scope/build-specific method dossier,
source-factor and stiffness applicability/convergence assessment, independently checked
representative bored-pile group responses and genuine reviewer evidence. Confidential
datasets/signed reviews belong in managed project evidence outside VCS by default.
Typed names are local attribution; hashes establish integrity, not authenticity.
