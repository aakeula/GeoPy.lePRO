# Offline foundation monitoring / Prompt11E

GeoPy.lePRO0.11.5.dev1. Experimental scalar arithmetic and a traceable monitoring
register, not foundation acceptance. Monitoring is independent of the pending11D
EC2 edition, annex/project provisions, licensed copy and structural reviewer.

## Launch and complete a synthetic cycle

1. From the repository root run `.\.venv\Scripts\python.exe -m geopy_lepro`.
   Create a new project explicitly marked synthetic; open **Monitoring → Offline
   monitoring workspace**. Use an empty monitoring register for the demonstration.
2. Click **Create labelled SYNTHETIC monitoring cycle**. This deliberately persists
   two installed example points, six readings, two selected baselines, one draft
   illustrative threshold and one processing configuration. It refuses live projects.
   No fictional review or approval is seeded. Inspect the register and each JSON
   snapshot. Reference stability and calibration remain explicitly unverified/pending.
3. Under **Movement / rates / comparisons**, select `SYN processing1` and process
   at `2026-10-05T12:00:00Z`. Inspect pointA: day2 change0.006m, rate0.003m/day;
   day3.5 interval1.5days, rate0.002m/day. Exact-epoch A-B at day2 is0.004m.
   The SYN0.005m limit is illustrative, draft and provisional. Overdue scheduled
   observations are separate events. An absent threshold says **not configured**.
4. Under **Manual readings / evidence**, select SYN-A, enter
   `2026-10-07T00:00:00Z`, reading112, unitmm, an explicit SYN source and observer,
   qualitygood, and save. The visible series and datum come from the selected point.
   Zero is a number; a blank reading needs qualitymissing and is never changed to zero.
5. Download the blank CSV or XLSX template from the module or import wizard.
   CSV contains version/field metadata and a blank data header. XLSX has blank
   Data, Definitions and clearly labelled SYNTHETIC examples sheets. Nothing from
   the example sheet is imported automatically. External files can be mapped.
6. To complete a matched observation, import one SYN-B row using the exact existing
   series ID from its point record, timestamp `2026-10-07T00:00:00Z`, reading25,
   unitmm, explicit observer/source, qualitygood and reference_datum`SYN benchmark`.
   The permitted `examples/monitoring_observations_SYNTHETIC.csv` contains this row
   for the seeded SYN-series-B. It is an example, not the blank template or field data.
   Choose sheet → map fields → confirm known UTC offsets, dot decimals, units and
   datums → preview original/normalized values → resolve all issues → confirm.
   Exclusions use JSON `{ "source row number": "explicit reason" }` and remain in
   the report. Invalid rows cannot be silently dropped. Importing twice detects
   existing epochs. Original bytes/hash, sheet/row, mapping, template and batch survive.
7. Process the same configuration at `2026-10-07T12:00:00Z`. A-B is0.007m.
   The selected point's raw/change/rate plots retain units and signs. Differential
   comparisons require exactly matching UTC timestamps and baseline epochs. Different
   acquisition times produce diagnostics; interpolation is unavailable.
8. Under **Response / instrument history**, select an event. Record a JSON response
   containing reason, disposition, author and managed attachment UUIDs; choose
   acknowledge, investigate, disposition or close. Acknowledgement never closes an
   event. Closure requires the configured responsible person/threshold engineer,
   an investigation/disposition and attached evidence. Names remain local attribution.
   Later readings below a limit never automatically close historical events.
9. Select the processing run in the register. **Generate report → Preview → Save As**
   provides PDF, CSV/XLSX, PNG/SVG; the central Reports register links all artifacts.
   Setup, validation/import completion, event response and review also have summaries.
   Reports use stored snapshots and never recalculate. Old issued files remain intact.
10. Close/reopen, then create and restore an ngfpack backup. Check observations,
    import attachments, old runs, event responses and reports. The automated source/
    frozen journey is `python -m geopy_lepro --monitoring-test output/p11e-check`.

## Explicit setup and change control

The versioned setup editor currently uses JSON. Register selection loads the exact
key/revision. New point forms contain blank metadata, not assumed engineering values.
Required point fields cover ID, project/pile or declared cap/structure link and source,
location description, CRS, datum, reference benchmark and stability evidence status,
instrument, quantity/sign, units, precision, installation/planned status, series,
schedule, responsible person, purpose and calibration status. Pile UUIDs must exist;
cap/structure links are attributed external identifiers (no cap design registry yet).
Locations are descriptive metadata; coordinate transformations/network adjustment
are unavailable. Precision is recorded, not a computed confidence interval.

Supported quantities/signs: settlementpositive_down; level/groundwater_level
positive_up; groundwater_depthpositive_down; scalarpositive_increasing with an
explicit scalar_quantity and exact unit. Lengths accept m/mm/cm/ft (international
foot); scalars have no implicit conversions. Groundwater depth and elevation cannot
be mixed. A falling groundwater elevation is a negative change.

A baseline selects an existing good observation_key, version, source and
stability_assumption. Revisions need a new version and revision_reason. A changed
reading/baseline/point/threshold makes dependent outputs stale. A correction keeps
the original reading/import evidence. If a timestamp itself was wrong, explicitly
mark the old record invalid with a reason and create a new observation; do not erase it.

Threshold JSON specifies version, metric(reading/change/rate/differential),
unit(m, m/day or exact scalar unit), point_keys, baseline_keys(except raw reading),
value, direction(greater/less/absolute_greater), inclusive(true/false), level(alert/action),
time_window(instant/selected_baseline/consecutive_good_interval/exact_epoch), source,
responsible_engineer, response and attachment_ids. New versions reset local review.
Submit → a different named checker → responsible engineer approval with attached
review evidence. This operational attribution is not independent method acceptance
or an authenticated signature. Unreviewed thresholds remain visibly provisional.

Processing configuration specifies version, purpose, baseline_keys, threshold_keys,
comparisons`[{"a":"point key","b":"point key"}]`, automatic and interval_minutes>=1.
Automatic evaluation is opt-in, runs on opening the workspace and a one-minute
application timer once the configured interval is due. The workspace must be open;
closed-app/background-service monitoring, sensors, email and cloud are unavailable.
Stale configurations require explicit revision/reselection; failed prerequisites
produce an in-app error instead of a successful assessment.

Replacement, recalibration or reference change is a recorded event: point_key,
expected revision, event_type, effective_at, reason, changes and attachment_ids.
It creates a new series. Explicitly supply a new schedule starting at/after the event
or `"schedule": null`; select a new baseline and revise processing/threshold basis.
Events must follow the old series' stored readings. Historical curves/reports and
readings stay in their separate series; they are never silently joined.

## Review and limits

Synthetic processing exercises numerical behaviour only. Live preliminary processing
uses the existing Validation & Reviews gate: exact current method/build package,
independently established expected values and a passing verification run, plus an
explicit preliminary-use acknowledgement. Failed verification blocks execution.
Formal reviewed use additionally requires genuine independent evidence and an
authorized scope-bound review; no such acceptance is supplied by this implementation.

Import limits:32MiB source,20000rows; XLSX expansion128MiB/2000members,100columns.
Macros, formulas/errors and external links are not executed; invalid/formula rows
require visible resolution/exclusion. Schedule evaluation is bounded to2000slots
per point/run; use an explicit later schedule revision for a longer time horizon.
Figure export supports up to four quantity/unit/sign groups; tables retain all data.
Generic registers are currently loaded in memory; large-project pagination,
field-calibrated uncertainty, arbitrary time windows, interpolation, survey adjustment,
instrument vendor formats, automated return-to-normal closure, remote notifications
and engineering/structural diagnosis remain unavailable. Reports are summaries;
full immutable evidence and literal CSV/XLSX supplement bounded PDF cells/tables.

Store confidential originals inside managed project evidence or ignored private
directories, outside source control. File hashes establish integrity, not authenticity.
