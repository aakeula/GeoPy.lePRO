# Construction records and concrete reconciliation — Prompt 7

Launch `.\.venv\Scripts\python.exe -m geopy_lepro`, open a project and choose
**Construction → Construction workspace**. Live record entry is available.
Numerical reconciliation remains **synthetic only**, pending named independent
acceptance. No installation, concrete strength, founding decision or pile is
automatically accepted. Local typed review names are unverified attribution.

## Record one installed pile

1. Select an existing saved pile-design record and enter its explicit revision.
   Choose **installation**, then production/trial/test/replacement. A replacement
   requires the other existing pile UUID and reason. Construction retains the
   canonical pile UUID and selected design snapshot. Editing an installation does
   not edit that design. A historical selected revision is visibly flagged.
2. Enter boring depths (actual length units), dates, shift, contractor, rig,
   personnel, offset-bearing ISO start/end timestamps, encountered strata,
   casing/fluid applicability and observations, base inspection/cleaning,
   cage/check/cover details, tremie, placement times/interruptions and founding
   instructions. Actual geometry, levels, coordinates and references are separate
   fields. No coordinate transformation/deviation analysis is performed here.
3. Use **Attach original evidence…**, or enter existing attachment UUIDs separated
   by commas. Originals are immutable objects with SHA-256 hashes. Save the draft.
   Missing/contradictory observations remain visible and generate traceable issues.
   A correction requires its reason and preserves every preceding revision and
   evidence link. The planned/actual table shows raw values with units and datum.
4. Add reusable contractor/rig/personnel and requirement references on **Metadata**.
   Apply saved metadata explicitly to blank fields. Register project-specific
   requirements references before reviewing evidence; no universal strength or
   construction acceptance threshold is supplied.

## Record tickets and reconcile

1. Create a **ticket** with unique ticket ID, supplier, mix/batch references,
   delivery/discharge/placement timestamps, explicit m3/L/ft3 unit and delivered,
   rejected, returned and otherwise-unplaced quantities. Enter sourced zeroes for
   no deduction; a blank is not a zero. Attach the original ticket.
2. Add one or more allocation rows. Each needs a unique allocation ID, existing
   installed pile UUID, **net** placed quantity/unit, allocation reason, placement
   start/end and its actual top/toe levels, length unit and datum. Allocation totals
   cannot exceed net delivered quantity. Split a ticket across piles using distinct
   rows. Deductions are applied once; do not allocate gross quantities. Unallocated
   net balances remain visible. Correct a ticket by loading/revising its existing
   record, not by adding it again. Previous ticket IDs remain reserved in its history.
3. Select the saved installation. Enter explicit reconciliation configuration in
   the labelled JSON editor, then run. For the synthetic demonstration:

```json
{
  "selection": "actual",
  "extent": "full_placement",
  "allowance_m3": 0.2,
  "allowance_source": "SYN fixture only; no recommended allowance",
  "assumptions": "SYN constant circular diameter, common datum, full placement",
  "tickets_complete": true,
  "synchronized": false,
  "measurements": []
}
```

Use `selection: planned` only with explicitly entered `cutoff_level` and
`placement_top_level` in the selected design's unit/datum. Actual selection always
uses saved observations; JSON cannot replace its diameter/toe/reference values.
Use `extent: cutoff_to_toe` only when allocated quantities document that extent.
Above-cut-off volume remains visible but is excluded from a cut-off-only theoretical
comparison. Every placement allowance, including zero, needs its source. Matching
allocation/geometry reference extents are required for ratios and differences.

4. Inspect the reconciliation table and stored details. Net placed minus theoretical
   is the volume difference; percentage is **100 × (net placed − theoretical) /
   theoretical**. Negative means recorded deficit, not a diagnosed defect. Missing
   evidence/ticket declarations keep the comparison provisional. Mismatched extents
   produce diagnostics without a comparable ratio/difference.
5. Ticket totals support only total-volume plots. A consumption curve requires
   `synchronized: true` and at least two original paired `measurements` with `time`,
   `level`, `unit`, `datum`, `cumulative_m3`, `source` and `measurement_reference`.
   Pairs must be chronological/monotone, inside placement times and span toe/zero
   volume to selected top/net placed volume. Only the recorded points are plotted.

## Evidence, issues, review and reports

Create inspection/sample/strength-certificate/photo/site-instruction records against
the saved installation. Record dates, specimen IDs, reported results/units, original
attachments and the configured project requirements reference. Evidence is missing
or pending until explicit local review; checked evidence is reviewed, approved
evidence is accepted as a human attribution, never automatic pile acceptance.

Search the register for an issue, assign its responsible person, attach supporting
evidence, enter disposition/reviewer comments and save a correction reason. Closure
requires submitted → checked → approved; the checker must differ from the submitter.
Incomplete/contradictory records cannot bypass the review sequence. Old issues never
silently close when a field changes. Geometry/construction changes flag associated
design comparisons for review, preserving design inputs and all previous results.

Choose an activity from the timeline, then **Generate report / figure → Preview →
Save As**. PDF installation/inspection/activity summaries and CSV/XLSX tables are
available; PNG/SVG require a comparable stored reconciliation. Find all registered
artifacts in **Reports**. Exports retain IDs, source hashes, revisions, units,
assumptions and warnings; they never recalculate. Old issued artifacts stay immutable.
When source records change, explicitly rerun rather than treating a stale result as
current. Reopen and backup/restore preserve construction records and ticket evidence.

## Clearly labelled synthetic demonstration

In a new synthetic project, use **Prepare clearly labelled SYNTHETIC installation
fixture**, then save it. If no design exists, this creates a clearly labelled draft
geometry fixture, not an approved resistance design. Use **Fill SYNTHETIC ticket /
reconciliation configuration**, attach an original synthetic ticket and save.
Reconcile the installation. For D1m, toe0, cut-off9, placement top10 and sourced
allowance0.2m3, theoretical volume is8.053981633974483m3. Delivered10 minus rejected1,
returned0.5 and unplaced0.5 gives8m3 placed: difference−0.053981633974483m3,
ratio0.993297522091835 and−0.670247790816531%.

Automated real-widget demonstration, using a fresh output directory:

```powershell
.\.venv\Scripts\python.exe -m geopy_lepro --construction-test output/construction-demo-new
```

It checks record/ticket/evidence entry, all five output formats and actual previews,
paired readings, stale revisions, reopening and backup restoration. The native Save
As chooser is substituted in automation; manual dialog use remains unqualified.
Static-test interpretation, PIT, automatic strength/installation acceptance and
engineering defect diagnosis are unavailable. See the method dossier and benchmark
ledger for scope, tolerance definitions and outstanding engineering review.
