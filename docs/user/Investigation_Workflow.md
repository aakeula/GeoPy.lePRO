# Prompt 5 investigation and ground-model workflow

Launch from PowerShell at the repository root:

```powershell
.\.venv\Scripts\python.exe -m geopy_lepro
```

The method gate remains pending: a named independent engineering reviewer and
acceptance evidence have not been supplied. Calculations can run only in projects
explicitly marked SYNTHETIC. Local model approval does not authorize a production
method. No soil-property correlation, cross-section, pile-capacity or settlement
solver is enabled.

## One complete synthetic interface journey

1. File > New Project. Keep **Synthetic project / demonstration data** checked,
   use a new folder and a clearly synthetic project name. Open **Ground Model** >
   **Ground-model workspace**, then **Load SYNTHETIC workflow inputs**. This creates
   six labelled CSV source imports through the existing validator/import transaction;
   it does not inject assumed properties into a live project. The scenario forms
   remain unsaved until the following explicit actions.
2. In **Layers and parameters**, inspect the two layer rows, boundary classifications,
   evidence keys and separate parameter IDs/categories. Save the ground model.
   In **Review and history**, select the ground model, enter a name and reason,
   and submit it. Enter a different checker name, check it, then approve it locally.
   These names are unauthenticated attribution, not independent method acceptance.
3. In **Groundwater scenarios**, inspect the synthetic 1 m design water table,
   ground level/datum, explicit 10 kN/m3 water unit weight and hydrostatic assumptions.
   Save it. In Review, select the groundwater scenario and perform the same
   submitted, checked and approved sequence. Do this after approving the model;
   changing a model revision makes dependent water scenarios stale.
4. Open **Investigation** > **Investigation workflow**. In **Raw / corrected SPT**,
   select the imported borehole and click **Fill SYNTHETIC B1 factor configuration**.
   Inspect the explicit energy convention, calibration source and CB/CR/CS values,
   sources and assumptions. Confirm the drive convention and run the profile.
   The results table shows raw N and N60 together. The first complete test gives
   N=30 and N60=40; the second N=20 and N60=26.6666666667. The refusal record
   remains unavailable and makes the overall attempt incomplete; it is not dropped.
   The detailed snapshot contains raw increments and intermediate steps.
5. Optional normalization: enter exact test ID **SYN-SPT-A**, select normalization,
   and explicitly supply sand applicability, reference/effective pressure, pressure
   unit, limits, cap, source and assumptions. For a synthetic arithmetic check use
   Pa=100 kPa, effective stress=25 kPa, bounds 10-400 kPa and cap=1.7. These limits
   are synthetic user inputs, not recommended engineering values. Expected CN=1.7,
   (N1)60=68. A single effective stress is never applied to a multi-test profile;
   select one test. No automatic stress-to-SPT coupling exists in this stage.
6. In **Total / effective stress**, choose the approved current model and water
   scenarios. Enter evaluation depths `0,1,2,5` (model length units) and run.
   At 5 m, total stress=101 kPa, pore pressure=40 kPa, effective stress=61 kPa.
   Layer boundaries, water level and surface are included. Output stays preliminary
   and draft even though the input model was locally approved.
7. Scroll down to **Generate report / figure**. Select PDF and generate, preview,
   then **Save As** through the native dialog. Repeat for CSV/XLSX calculation
   tables and PNG/SVG plots. Plot artifacts contain the full activity metadata.
   The central **Reports** page lists all activities and issued artifact revisions.
   Ground-model saves and review decisions have their own report actions too.
8. In **Borehole logs / method registry**, select the borehole and capture its log.
   Generate PDF/CSV/XLSX or a PNG/SVG log. Groundwater dates and measurement
   references remain recorded observations. Unsupported correlations explain why
   they are unavailable. Cross-sections remain unavailable.
9. Close and reopen the project. Use **Inspect saved result snapshot** to view
   a stored run without recalculation. Change and save a model parameter or water
   scenario: dependent runs become stale. Old issued bytes and original evidence
   remain intact. Review the revised input scenario and run explicitly again;
   a new result is created. Stale inputs cannot produce a current successful run.

Use the workspace scrollbar on compact displays. Imported source rows and their
corrections remain accessible in **Investigation > Imported records**. Templates
are still downloadable from the relevant imported-record panel or import wizard:
versioned CSV and XLSX, definitions, units and separately labelled examples.

## Repeatable development-host demonstration

```powershell
.\.venv\Scripts\python.exe -m geopy_lepro --investigation-test output/prompt5-proof-new
```

Use a new output directory. This drives native widgets and the shared background
storage runner, previews all five formats, captures two display sizes and verifies
reopening and backup/restore. It writes JSON evidence and a synthetic project.
Automated Save As destination injection is covered separately by the UI tests;
this proof exports through the same storage port. It is not clean-machine or
independent engineering validation.

## Scope and remaining limitations

SPT supports three measured 150 mm increments only, with explicitly supplied
energy and factors. No refusal extrapolation, standard-factor lookup or automatic
soil-property assignment. Square-root sand normalization needs explicit positive
pressure, cap and applicability bounds; no coefficient defaults are supplied.
Stress is one-dimensional piecewise self-weight under a single no-flow horizontal
water table. No suction, external loading, perched/artesian/multiple heads or
nonhydrostatic seepage model. Model layers must be contiguous and ordered; no
extrapolation below the model. Conversion units are bounded and listed in the
method dossier; unsupported units block execution.

Parameter categories are separate UUID records inside immutable model revisions.
Exactly one moist and saturated total-unit-weight parameter per layer is selected
for stress; other parameter records remain distinct. Model/parameter links are
limited to recorded borehole, soil, sample and laboratory evidence. Scenario
alternatives have separate IDs. Review names are local attribution only.

Layer figures currently require layers entered in metres; tables preserve other
input units. PDF summaries explicitly cap long tables, with full CSV/XLSX tables
available. The borehole log plots sample tops and observed interval boundaries;
water levels are annotated with original references instead of silently converting
an unapproved reference. Previous issued artifacts describe status at issue;
the central register separately shows freshness against current inputs.

Before enabling a live method, supply the named independent reviewer, signed
benchmark/method acceptance, applicable adopted standard editions/clauses and
approved scope/configuration. Broader engineering examples, unusual equipment,
reference systems and site interpretation need engineering review. A frozen
executable working on the development host does not qualify a clean Windows
installation or establish distribution licensing.
