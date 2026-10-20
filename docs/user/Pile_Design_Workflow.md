# Prompt 6: synthetic pile-design walkthrough

Launch from the repository root with `.\.venv\Scripts\python.exe -m geopy_lepro`.
Execution is restricted to clearly labelled synthetic projects. Named independent
method review and acceptance evidence remain pending; no formal code profile is
enabled. Successful execution always leaves the overall assessment incomplete.

1. Create a new **synthetic** project and open **Foundation Design**, then the
   **Pile-design workspace** tab. Choose **Prepare SYNTHETIC pile model inputs
   (empty project only)**. This imports labelled evidence and creates draft ground
   and groundwater scenarios; it does not approve them.
2. Open **Ground Model**. Load the synthetic model and record submitted, checked,
   then approved local review states with reviewer names and notes. These local
   names are unverified attribution, not independent method acceptance. Reload and
   save the water scenario against the revised model, then submit/check/approve it.
3. Return to Foundation Design, refresh sources and use the explicitly labelled
   synthetic design fixture button. Inspect geometry, selected scenarios, parameter
   UUIDs, sources, alpha/beta/base coefficients, pressure caps, validity ranges,
   construction assumptions, exclusions, actions and factor configuration.
4. Choose **Validate and save design-input revision**, then **Run saved axial
   calculation**. Unsaved edits require another explicit save. Progress and
   cancellation are available; work runs in a separate spawned process.
5. Inspect the saved activity, table and full stored trace. The fixture gives
   shaft resistance 109.170344712245 kN, base 225.630404796900 kN and unfactored
   total 334.800749509145 kN. These are synthetic arithmetic benchmarks.
   Separately supplied characteristic components yield sandbox factored resistance
   300 kN and governing action ratio 1.05. They are not derived characteristic
   resistances or a code verification. Their geometry basis must match exactly.
6. Run the saved comparison grid (diameters 0.4/0.5 m; toe depths 2/3/4 m).
   All six candidates remain visible; unsupported candidates retain diagnostics.
   Characteristic values are not reused for changed geometry.
7. Select the activity and PDF, CSV, XLSX, PNG or SVG; choose **Generate report /
   figure**, **Preview**, then **Save As**. Find issued artifacts in **Reports**.
   Reports render immutable snapshots and never recalculate. CSV/XLSX values are
   protected against formula injection. PDF is a bounded summary; tables preserve
   detailed intermediate values and provenance.
8. Change geometry and save. The previous result becomes stale while its snapshot
   and issued reports remain preserved. Explicitly rerun for a new current result.
   Close/reopen the project and check saved inputs, activities and reports. Project
   backup/restore includes these records and original imported evidence.

For live data, enter every required engineering property and coefficient with its
source; the application supplies no assumed properties. Live numerical execution
remains blocked. Initial scope is a conventional clean-base, uncased, single
circular bored pile in axial compression, with approved contiguous layers and a
supported hydrostatic water scenario. The toe-to-2D base zone must have supported,
consistent parameters. See the method dossier for all conditions and equations.

Settlement, structural resistance, groups, lateral/moment loading, uplift,
downdrag, rock sockets, scour, slurry/casing effects and other listed conditions
are unavailable. A resistance total does not demonstrate displacement compatibility.

Automated interface demonstration, using a fresh output directory:

```powershell
.\.venv\Scripts\python.exe -m geopy_lepro --pile-test output/pile-demo-new
```

This drives real widgets and workers, renders reports and previews, checks stale
revisions, reopening and backup restoration, and records evidence in `pile-test.json`.
It is software verification on the development host, not engineering acceptance.
