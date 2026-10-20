# Monitoring movements / method `monitoring-differences/1`

Specification declared before implementation, 20 October 2026. Experimental
arithmetic processing, not a standard-based acceptance method. No named independent
reviewer, field validation or approved universal thresholds are supplied.

Scope: offline manual/CSV/XLSX scalar observations; settlement (positive down),
level/groundwater elevation (positive up), groundwater depth (positive down), or an
explicitly named scalar with positive-increasing convention. Length units m/mm/cm/ft
are converted to m (international foot = 0.3048 m). Scalars accept only the exact
configured unit. No reference transformations, temperature compensation, survey
network adjustment, interpolation, structural inference or sensor connections.

For a compatible series: delta = x(t) - x(baseline). A falling elevation is a
negative change; it is never silently relabelled positive settlement. Interval rate
= [x(t2)-x(t1)] / [(UTC(t2)-UTC(t1))/86400], reported in canonical units/day.
No smoothing or missing-value substitution. Differential movement A-B = deltaA -
deltaB, only for equal quantity/sign/canonical units/CRS/datum/reference benchmark
and baseline epoch. Compared observations must have exactly equal UTC timestamps.
Different acquisition times produce an unaligned diagnostic, not an interpolated
result. Rate is the average over the displayed interval, not instantaneous velocity.

References: BIPM SI Brochure, 9th edition, units of length/time and unit conversion
(https://www.bipm.org/en/publications/si-brochure); RFC3339 timestamps with explicit
offset (https://www.rfc-editor.org/rfc/rfc3339). Neither reference supplies
settlement acceptance limits. Date-only/naive times and ambiguous decimals are
rejected. Leap seconds are unavailable; schedule calculations use elapsed UTC time.
NIST's international foot definition is0.3048m exactly
(https://www.nist.gov/pml/us-surveyfoot); legacy US survey feet are unsupported.
Conversion and subtraction use decimal representations of explicit numeric inputs
before returning serializable floats, so exact decimal threshold boundaries do not
depend on cancellation of binary floating-point readings. No engineering tolerance
or instrument precision is silently added to a threshold comparison.

Numerical prerequisites: installed point, explicit units/references/precision,
nonmissing good baseline/reading in the same instrument series; explicit interval;
matching source revisions. Benchmark stability requires attributed evidence and
remains an assumption disclosed with the result, never inferred from a label.
Replacement/recalibration/reference events start a new series and need a new
baseline. Old series remain preserved. Baseline selections and thresholds are
versioned. Missing/invalid/suspect observations remain visible, without movement.

Thresholds: user-specified change/rate/differential/reading, quantity/unit,
point(s), direction greater/less/absolute-greater, inclusive/exclusive boundary,
baseline, exact comparison or previous-good interval, source, responsible engineer,
review and response. Unreviewed evaluations are provisional. No thresholds means
not configured; no exceedance is never structural adequacy. Events have stable
identities bound to source and configuration revisions. Reprocessing is recorded
without repeating events. Acknowledgement is not closure. Closure requires a
recorded investigation/disposition, evidence and locally attributed responsible
engineer decision. No automatic closure, even after readings return below limits.

Independent arithmetic benchmark plan (predeclared tolerance 1e-12 m and 1e-12 m/day):
baseline A=100 mm, day 0; A=106 mm at day 2 => +0.006 m, +0.003 m/day.
B baseline=20 mm at the same epoch; B=22 mm at day 2 => +0.002 m;
A-B=+0.004 m. A=109 mm at day 3.5 => interval 1.5 d, +0.002 m/day.
Groundwater elevation 10.000 m to 9.750 m => -0.250 m. One international
foot to 304.8 mm => zero change. Expected values are hand algebra, not solver output;
synthetic verification is not field validation. Boundary 0.006 m is an exceedance
only with inclusive >= (or <= as configured), not exclusive >.

Engineering review still needs exact version/build/scope, independent expected
results and verified runs, instrument/reference applicability, permitted field
evidence, reviewer qualifications/conflicts, findings, restrictions and authorized
acceptance recorded in Validation & Reviews. Structural EC2 edition/annex/licensed
basis and reviewer from11D remain pending, independently of this module.
