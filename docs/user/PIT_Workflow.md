# Experimental low-strain PIT workflow

Launch from the repository root: `.\.venv\Scripts\python.exe -m geopy_lepro`.
Open **Testing → Experimental low-strain PIT**. Static-test workflows remain separate.
Initial supported configuration: an accessible uncapped solid circular concrete pile,
axial low-strain head impact and one motion channel per individually identified impact.
No high-strain capacity, hammer-force/mobility, CSL, group or structural analysis.
Processing is restricted to synthetic projects while specialist/field validation is pending.

## One complete synthetic test
1. Create an empty SYNTHETIC project. In the PIT test/instrument tab click **Prepare
   SYNTHETIC PIT evidence**. This creates explicitly labelled example geometry,
   installation and a calibration placeholder, not genuine instrument evidence.
2. Click **Fill SYNTHETIC setup**, inspect every field, then **Save setup revision**.
   Every impact explicitly declares position, polarity, sample interval, physical signal
   unit, raw unit, scale/offset, sensor limits and calibration reference. Set contractual
   procedure/edition and acknowledge the recorded withdrawal status; no compliance follows.
3. In **Import and validation**, download CSV/XLSX templates as needed. Their Data area
   is blank; XLSX has separate Definitions and clearly labelled synthetic row examples.
   Choose `examples/pit/SYN-PIT-signals.csv` or the generated recovery/SYN-PIT-signals.csv.
   Select CSV/sheet, inspect explicit column mapping and decimal convention, validate,
   inspect original/normalized rows and quality findings, then click **Confirm import**.
   An invalid row blocks the batch; it is retained, never silently dropped. Correct and
   import a new source while preserving the previous attempt. Duplicate files are blocked.
4. In **Processing profile**, click **Fill SYNTHETIC pipeline**, inspect settings and
   exclusions, then **Save profile revision**. Click **Process selected raw**. Every
   impact is either selected or excluded with a reason; exclusions do not delete evidence.
5. Inspect individual impacts, raw/baseline overlays, unamplified/displayed velocity,
   repeat comparisons, time-equivalent estimated-depth plot and candidate wave-speed
   sensitivity. Select another impact in the viewer. Quality details flag clipping,
   duration, noise proxy, missing pre-trigger and filter boundaries. These are diagnostics,
   not project acceptance thresholds. Gray regions on exported reflectograms identify
   declared unobservable/filter-boundary intervals. The UI retains exact interval details.
6. Candidate JSON explicitly selects impact and sample ARRAY index, not original index
   or an automatically detected peak. Time-zero is also an array index. The example delay
   is 0.005 s; assumed 4000 m/s gives 10 m, with 3600/4400 m/s sensitivity. Those numbers
   describe a synthetic candidate, not an identified toe. Set `wave_speed` to null and
   `reflections` to [] to process without unsupported depth assumptions.
7. Save interpretation JSON with `notes`, `recommendations`, `limitations`,
   `length_assessment: "inconclusive"` and `evidence_keys` for relevant saved installation,
   concrete reconciliation and available test records. Submit, then record a local
   specialist check with name, role/qualification attribution and rationale. Local labels
   are not authenticated credentials or independent engineering method acceptance.
8. For import validation, processing or interpretation/review use **Generate report**,
   **Preview**, **Save As**. PDF, CSV/XLSX and meaningful PNG/SVG reflectograms are registered
   centrally; evidence ZIP is also available. Issued artifacts stay immutable. Reload a
   saved run to report its stored values, not unsaved editor changes.

The reproducible desktop command `.\.venv\Scripts\python.exe -m geopy_lepro --pit-test
output/p11b-demo` creates a synthetic project, reports and `SYN-PIT.ngfpack` for restore
through the start page. Existing user projects are not modified by that proof.

## Import and processing details
Only documented UTF-8 comma CSV and macro-free XLSX long tables: impact_id,
sample_index, time, value. Match each ID to saved per-impact metadata. Dot/comma
numerical interpretation is explicit (quote comma decimals in CSV). XLSX formulas,
macros and external links are not executed; formula/error cells cannot be raw samples.
CSV/XLSX templates are available in the PIT import tab; template ID is pit-signal-1.
Separate example rows are not a full measurement record and are not imported by default.

Time units s/ms/us; physical acceleration m/s2 or g; velocity m/s or mm/s. Known positive length/diameter are required by this initial setup scope; unknown
geometry is unavailable rather than assigned a value. Raw counts
or voltage require explicit documented scale/offset into a supported physical unit.
Positive up/down sensor polarity is explicit; normalized SI motion is positive down.
No resampling, inferred time zero, automatic averaging or hidden exclusion.

Baseline choices: none, mean or linear fit on explicit [start,stop) samples. Acceleration
uses trapezoidal integration with supplied initial velocity at record start; velocity
must declare integration not applicable. Optional Butterworth low/high/bandpass filter
uses explicit order/cutoffs and odd-padding length, with cutoffs below Nyquist. Display
amplification exp(alpha*max(relative time-start,0)) has an explicit cap and preserves
raw/unamplified signals. Filter ringing and drift may change interpretation; settings
are reversible through saved profile revisions. Edit/save a profile and rerun explicitly.

## Limits and review gate
ASTM's official catalogue lists D5882-16 withdrawn in 2025 with no replacement;
WK93548 is a reinstatement work item, not an adopted replacement. Record the exact
contractually adopted edition/procedure and project reference; the application does
not certify test compliance. Specialist and permitted field evidence are not supplied.

Absent toe remains inconclusive, never automatic failure. Estimated depth is a
wave-speed-dependent time conversion, not proof of pile extent, unique cross-section,
defect identity, axial capacity or acceptability. Known-geometry time coverage is
checked where wave speed is supplied; actual observability may be worse due to
attenuation, head effects or earlier reflections. Recommendations can be linked into
existing QA workflows manually; no remedial action or issue closure is selected here.

Software bounds: 32 MiB source, 20,000 samples total, 20 impacts, filter order 1..8,
maximum gain 1,000,000 and 120 s worker timeout. These are implementation limits,
not standard provisions. Different complete sample grids are compared visually;
repeat correlation requires coincident user-zero-aligned grids and never resamples.
Large PDF tables are explicitly excerpted; complete tables and lineage remain in
CSV/XLSX and immutable snapshots. Full manual high-DPI/clean Windows acceptance remains
unperformed. See the method dossier and Prompt 11B verification record.

Recognized optional CSV/XLSX metadata columns (time_unit, signal_unit, signal_type,
raw_unit, positive_direction, sensor_id and position) must agree with saved impact
metadata wherever present. Conflicts block the batch rather than being silently ignored.


## Correcting raw evidence or acquisition metadata
There is one complete raw batch per test. After a setup correction, resave/review the
setup and import the original file again against its new revision. After a source-file
correction, select the corrected file. Validation shows a `revision_target` including
the prior raw key/revision/hash. Exact source/basis duplicates remain blocked.
For a deliberate correction, add `"confirm_revision": true` to the import mapping
configuration JSON after inspecting that target, then click **Confirm import**. The
same raw record gains a new immutable revision; earlier evidence and issued reports
remain available, and dependent runs/reports become stale. Mapping edits require
validation again. Save the processing profile against current metadata and process
explicitly. There is no silent replacement, merging of partial files or row repair.
