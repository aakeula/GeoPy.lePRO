# Static axial compression test workflow â€” Prompt 8

GeoPy.lePRO 0.8.0.dev1 supports conventional top-down compression records.
Procedure/edition, interpretation configuration and project requirements are separate.
Live projects can store evidence and raw readings; numerical processing and the four
interpretation methods remain **SYNTHETIC ONLY**, pending named independent review.
Local review names are unverified attribution and never certify a foundation.

## Complete synthetic journey

1. Launch `.\.venv\Scripts\python.exe -m geopy_lepro`. Create a **synthetic** project
   and open **Testing â†’ Static-test workspace**. The surrounding generic draft tabs
   and inspector are illustrative; use the static-test register for actual test records.
2. Choose **Prepare clearly labelled SYNTHETIC test fixture**. This fills unsaved forms
   and creates labelled design/installation drafts if none exist. Attach a clearly
   labelled synthetic calibration/procedure file. Enter its attachment UUID in each
   instrument's calibration field. Review the test, geometry, levels/datum, exact
   design/installation revisions, three instruments and explicitly approved SYN schedule.
   Save setup. This does not authenticate a calibration certificate or procedure.
3. In **Original readings / import**, download CSV or XLSX templates. The import wizard
   also offers these downloads. Version `static-readings-1` identifies the schema;
   definitions explain fields/units. CSV Data and XLSX Data are blank. XLSX examples
   occupy a separate **SYNTHETIC examples** sheet and require synthetic consent.
   Supply ISO timestamps with timezone offsets, explicit load units/source, gauge IDs,
   stage, event, branch and reference. XLSX formulas/macros/external links are rejected.
4. For a quick manual demonstration choose **Fill unsaved SYNTHETIC reading/settings/
   requirement examples**. Validate the raw grid; inspect original and normalized values;
   explicitly commit the readings. For file entry use Choose file â†’ sheet â†’ mapping â†’
   decimal/unit/reference confirmations â†’ preview/validate â†’ justified exclusions â†’
   revalidate â†’ confirm. Invalid rows block commitment; originals and exclusions survive.
5. Save processing settings and requirements in their labelled JSON editors. The SYN
   fixture explicitly supplies two-channel arithmetic mean, all-required policy, zeros,
   gauge-spread limit/source, creep window R5/R6 and method inputs. These values are
   fixtures, never recommended site defaults. Corrections/exclusions require reasons;
   raw values and their original instrument units/signs remain immutable.
6. In **Interpretation methods**, select a method and explicit raw reading IDs/branch;
   inspect/edit its JSON parameters. Apply the selection then save settings. Davisson
   needs diameter, effective axial length, area, modulus, units, stiffness source and
   the named metric4mm or customary0.15in profile. Chin and De Beer need explicit fit
   windows and sourced numerical quality controls. Applicability confirmation/notes
   are mandatory. Consult the method dossier before choosing inputs.
7. Process saved observations. Progress and Cancel operate on a spawned numerical
   worker. Inspect diagnostics before interpretation. The SYN fixture gives maximum
   observed150kN, maximum movement31.5mm, residual2mm, R5/R6 creep0.5mm/min and
   1.66096404744mm/log cycle. Metric Davisson criterion90kN and the explicitly supplied
   1%-diameter criterion30kN are distinct interpreted quantities, not ultimate/working loads.
8. Select Full test or a stage and a plot; rubber-band, Zoom and Reset inspect the
   stored points. Positive movement is downward. Reports export the full test plot set;
   stage selection only changes the interface view. Gauge plots show original normalized
   channels; representative movement uses the saved zero/reference corrections.
9. Generate Report, Preview, Save As using the workspace activity selector. PDF,
   CSV/XLSX and PNG/SVG share stored snapshots and central registration. Import/record
   activities provide evidence tables; processing provides numerical plots. No export
   recalculates. Inspect review/freshness/completeness and configured-check outcomes
   separately. Missing project requirements never become an acceptance pass.
10. Submit/check/approve a finding with separate local names and reasons if appropriate.
    A current locally approved finding can initiate a **draft design revision**. It
    preserves the old prediction and interpretation. Any source/configuration edit
    stales dependent results; explicitly revalidate original readings after setup changes,
    resave settings/requirements against current setup and recalculate. Historic raw
    instrument units are preserved during revalidation. Close/reopen or backup/restore
    to verify persistence.

For reproducible evidence run:
`.\.venv\Scripts\python.exe -m geopy_lepro --static-test output/my-p8-proof`
in a fresh output directory. It exercises real widgets, XLSX import, manual append,
worker progress, previews, all formats, revisions and restoration.
Native filename choosers are substituted in the automated proof; manual dialog use
and cancellation remain separate desktop qualification work.

## Scope and limits

[Method dossier](../engineering/methods/Static_Tests_v1.md) and
[benchmark ledger](../engineering/validation/Static_Test_benchmarks_v1.md) define
all equations, applicability and absolute tolerances. Davisson offsets4mm and3.81mm
are separate documented profiles. Chin is an extrapolated estimate with fit/residual/
leave-one-out diagnostics. De Beer reports fitted yield, not automatically ultimate
capacity. Diameter fractions have no universal default. Failed/unsuitable windows
return insufficient/inconclusive/not reached; maximum test load is never substituted.

Optional `design_prediction_key` in saved settings selects an existing `design:job:â€¦`
key (inspect the design record's evidence/history). Compatibility checks UUID/revision,
geometry and datum, and displays saved ground scenario/resistance differences.
There is no settlement prediction solver or automatic test/design acceptance ratio.
Interpretation/requirement editors use explicit JSON rather than bespoke forms for
every method. Calibration is user-declared evidence, not independently authenticated.
Hold coverage checks observed timestamps, not full test-standard compliance.

Uplift, lateral, bidirectional, dynamic/PIT, varying stiffness/shapes, automatic
breakpoint selection, standard loading schedules and automatic foundation certification
are unavailable. Engineering acceptance needs supplied named reviewer, representative
field benchmarks and project-specific procedure/adopted-edition verification.
