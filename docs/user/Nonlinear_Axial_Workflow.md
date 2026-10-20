# Experimental nonlinear axial load-settlement workflow

Launch from PowerShell at the repository root: `.\.venv\Scripts\python.exe -m geopy_lepro`.
The separate **Foundation Design → Experimental load-settlement** tab implements
one circular bored pile under monotonic axial compression. Existing capacity methods
and capacity reports remain separate and continue to mark settlement unavailable
within their own assessment. This feature is synthetic-only pending engineering acceptance.

## Complete synthetic demonstration
Run `.\.venv\Scripts\python.exe -m geopy_lepro --settlement-test output/p11a-demo`.
This creates a clearly labelled synthetic project, simulated local ground/water review,
an original prediction and mesh comparison, six-format registered reports and a
restorable `SYN-axial.ngfpack`. It never changes an existing user project. Inspect
`settlement-proof.json` for actual results. Restore the backup through the start page
into a new directory, then open the experimental tab. Simulated named local review
is not independent approval of the engineering method.

For a manual journey, create a SYNTHETIC project. Prepare the existing synthetic
investigation demo in the pile-design workspace, then submit/check/approve the
ground scenario in Ground Model. Resave groundwater against that approved model,
then submit/check/approve groundwater. In the experimental tab select these sources,
click **Fill SYNTHETIC example**, inspect every parameter and click **Save input revision**.
Click **Run analysis**, then inspect the response, displacement, internal element
force, mobilization, toe and convergence tabs. **Cancel** interrupts the numerical job;
failed/partial results remain diagnostic, never successful predictions. Save editor
changes before running. **Load input** reopens a saved model; **Inspect run** shows
its stored snapshot and current freshness. Source changes require explicit resaving
and recalculation; old runs/reports remain preserved and stale.

The editor uses explicit JSON to make every curve point and numerical setting
reviewable. `examples/settlement/SYN_model.json` documents the schema. All movements
and depths are metres, forces kN, stresses and E kPa. No engineering defaults are
inserted into real projects. Curves start at zero and plateau after their final point.
Each curve, geometry and E require source, category, uncertainty and applicability.
Every excluded condition must explicitly be confirmed absent. Groundwater is an
approved scenario/provenance link; this solver does not derive spring curves from it.

Sensitivity JSON is a list of `[label, settings_object, load_steps_kN]`. Copy all
settings from the model and change mesh size or the explicit load list. At most four
variants run alongside the original. The report preserves each actual case input.
Resource bounds: 600 elements, 100 load steps, 100 Newton iterations and 120 seconds
per worker batch. These are software bounds, not engineering applicability limits.

## Stored static-test comparison and calibration
Select a stored prediction run and a processed static test. Enter declarations such as:

```json
{"load_reference":"Describe applied incremental head load and zero",
 "movement_reference":"Describe head movement datum and gauge zero",
 "construction_differences":"Describe age, installation and geometry differences",
 "purpose":"comparison only", "branch":"B1", "static_revision":3,
 "load_reference_compatible":true, "movement_reference_compatible":true}
```

Use actual stored revision and loading branch. Click **Compare selected static revision**.
Geometry, levels and datum are checked; mismatches remain visible and do not become
acceptance. Reference declarations are engineer statements, not authenticated approval.
Observations and predictions use common movement units on the comparison plot, with
original readings retained. No field fit is labelled independent validation.

For manual calibration load the original input, edit only E/provenance or spring
curves, add a `reason` to the declarations JSON, and click **Create calibrated copy
from editor**. This saves a separate model with before/after values, parent snapshot,
selected test revision and non-uniqueness warning. It does not optimize parameters,
overwrite the original, change layer geometry or approve serviceability. A different
pile/test requires engineering assessment of transferability; no applicability is
inferred from a fit. Changes to calibration evidence make dependent predictions stale.

## Reporting and limits
For the selected activity use **Generate report**, **Preview**, then **Save As**.
PDF summary, literal CSV/XLSX tables, PNG/SVG figures and an evidence ZIP use the
central report register. Issued artifacts are immutable; regeneration creates a new
report revision. Large detail tables are explicitly excerpted in PDF and retained in
tables/snapshots. Historical static comparisons can already be stale on creation.

No groups, cyclic/unloading, downdrag, consolidation, lateral/time effects, rock sockets,
cracking, self-weight body force, automatic correlations, calibration optimizer or
serviceability approval. Independent bored-pile benchmark/field validation, reviewer
acceptance and clean Windows qualification remain outstanding. See the method dossier
and Prompt 11A verification assessment before engineering review.
