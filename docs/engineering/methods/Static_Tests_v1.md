# Top-down static compression v1 — specification before implementation

19 October 2026. Named independent reviewer and engineering acceptance PENDING.
Only clearly synthetic projects may run processing/interpretation/checks. Live setup,
raw entry and imports are records, not enabled engineering interpretation. Local
review names are unverified attribution. No working load or foundation certification.

## Scope and sources

Conventional single-pile top-down static axial compression. Uplift, lateral,
bidirectional, dynamic and PIT are unavailable. Procedure/edition, loading schedule,
calibration, interpretation configuration and project requirements are separate.
No ASTM/EN procedure or acceptance limits are inferred from a catalogue.

R1: FHWA-HRT-04-107 (August2006), printed pp37–44, figures51,56–58:
https://www.fhwa.dot.gov/publications/research/infrastructure/geotechnical/04107/04107.pdf
Read official PDF and rendered figure51. It documents a metric Davisson offset,
log-log DeBeer yield intersection and reciprocal-slope Chin construction. Its FRP
case study does not validate these methods for every bored pile. Free-column
elastic shortening ignores shaft load shedding. Chin's asymptote may overestimate
resistance and needs constant time increments. These limits require explicit
applicability acknowledgement; a high fit alone proves no reliability.

R2: FHWA GEC8 (April2007), Design and Construction of Continuous Flight Auger Piles, figure6.1:
https://www.fhwa.dot.gov/engineering/geotech/pubs/gec8/gec8.pdf
The customary Davisson offset is0.15inch+D/120. It is a separate profile from R1's
4mm+D/120:0.15inch is exactly3.81mm, not4mm. No silent equivalence is used.
References are method descriptions, not adopted code factors or procedure compliance.

## Processing definitions

Raw timestamp/stage/event/branch/load source and each gauge are immutable. Explicit
unit factors normalize N/kN/kip to kN, m/mm/in to mm; compression/down sign conventions
are supplied. Offset-bearing ISO timestamps are mandatory. Gauge corrections are
separate sourced zero adjustments and per-reading reference decisions, never edits
to original measurements. Every reading/channel exclusion has an attributed reason.

Representative movement is explicitly single-channel or arithmetic mean of selected
corrected gauges. Missing-channel policy is explicitly all-required or available
mean with a supplied minimum channel count. Gauge spread=max−min, compared only with
a configured sourced threshold. No universal disagreement threshold is supplied.
Missing calibration/coverage, unresolved reference changes and interrupted records
remain findings. Raw individual channels remain available when a mean cannot be issued.

Schedule targets/tolerances, minimum hold seconds and expected stage/event order
are project-supplied. Observed hold coverage is last minus first timestamp in the
stage, not proof that unobserved intervals meet the procedure. No extrapolated hold
duration or invented stage is inserted. Duplicate/time-reversed readings are retained
and flagged. Explicit branches are checked against load direction; no sorting masks
unloading/reloading. Interpretation uses explicit row-ID windows from one strictly
increasing compression branch, not an automatically chosen upper envelope.

Residual movement is the last observed unloading/recovery reading at recorded zero
load; if absent it is unavailable. Creep windows explicitly select two same-stage
hold readings: rate=(s2−s1)/(t2−t1) in mm/min; logarithmic movement=(s2−s1)/log10(t2/t1)
in mm per log cycle, with t1,t2>0 seconds after that stage's first observation.
Neither measure is an automatic acceptance criterion.

## Interpretation equations and restrictions

All four methods have independent IDs/versions and explicit source/applicability notes.
No criterion reached means no capacity, never substitution of maximum applied load.

Davisson: sd(Q)=QL/(AE)+offset+D/120, lengths in m, A in m2, E in kPa, Q in kN;
report movement in mm. Require explicit diameter, axial length, area, E and sources;
no inferred material stiffness or load-transfer multiplier. Profile is either
`fhwa2006_metric` (offset .004m) or `fhwa_gec8_customary` (.15in=.00381m).
Intersections are linear interpolation only between successive selected observed
points of s−sd with a below-to-above crossing. Multiple crossings are inconclusive;
already-above first point is insufficient; no crossing is criterion-not-reached.
No beyond-test Davisson extrapolation. Output is an offset limit, not ultimate load.

Chin-Kondner: y=s/Q=a+b*s by OLS on explicit positive movement/load points; asymptotic
load=1/b. Require positive a,b, sufficient distinct points, increasing load/movement,
constant selected time increments within an explicitly supplied tolerance and
documented applicability. Output is **extrapolated**, never an observed failure.
Store residuals, SSE, R2, slope/intercept, window span, maximum observed load,
extrapolation ratio and leave-one-out sensitivity. Minimum R2, numerical slope/span
tolerances and acceptable sensitivity bounds are explicit analysis settings, not
standard acceptance limits. Invalid/unsteady windows yield inconclusive, not a number.

DeBeer: fit two user-selected disjoint windows on x=log10(Q),y=log10(s). Lines
y=a1+b1*x and y=a2+b2*x intersect at x=(a2−a1)/(b1−b2), Q=10**x. Require positive
points, increasing response, b2>b1, and an intersection within the observed bracket
between the two windows. Parallel/unstable/nonphysical fits yield inconclusive.
Store both fits/residuals and leave-one-out sensitivity. It is a fitted yield
interpretation, not a measured ultimate capacity; no automatic breakpoint selection.

Diameter criterion: s*=explicit project fraction*diameter, with source and unit
conventions. First unique observed bracket crossing is interpolated; not reached
remains not reached. No universal diameter fraction is assumed. This is a configured
movement criterion, independent of Davisson and not automatically ultimate resistance.

## Comparisons, configured checks and revisions

Compare only an explicitly selected immutable design job, showing geometry/scenario/
revision and incompatibilities. Prompt6 has no settlement solver, so no settlement
prediction is invented; unfactored resistance and observed maximum load are labelled
different quantities, not an acceptance ratio. Tests cannot overwrite design history.
An explicitly locally approved/current finding can initiate a draft design revision
with its test reference, preserving the prior prediction.

Configured checks may compare observed settlement at a specified load/branch,
observed residual movement and creep rate against explicitly sourced project limits.
No available observation means incomplete. Checks within limits never approve a pile.
Execution completeness, interpretation outcome and engineering acceptance are separate.
Changed setup/readings/settings/requirements stale dependent results and reports.
Results are immutable snapshots; exports never reprocess them. Cancellation/failure
issues only diagnostics without a partial successful interpretation.

Predeclared absolute tolerances (rel0): load1e-7kN, movement1e-8mm, time1e-6s,
regression coefficients1e-10, dimensionless diagnostics1e-9. Independent arithmetic
checker: Codex (automated), not a named independent engineer. Representative field
validation and authorized method/procedure applicability remain outstanding.
