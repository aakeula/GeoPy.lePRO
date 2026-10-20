# Experimental PIT pulse-echo processing, version 1

Technical basis established before implementation, 19 October 2026. Named qualified
PIT specialist/reviewer: PENDING. Permitted real field data: NOT PROVIDED. Numerical
verification does not establish interpretation accuracy. Synthetic-project execution
only until independent specialist validation/acceptance. Processing, interpretation
and contractual/project acceptance are separate records; no acceptance decision engine.

## Supported configuration and contractual basis
One accessible, uncapped, solid circular cast-in-place concrete pile; axial low-strain
hammer impact and one head motion channel per impact. Multiple separately positioned
impacts are retained and compared, never silently averaged. No hammer-force/mobility
analysis, high-strain capacity, CSL, inverse area reconstruction, structural or group
analysis. Embedded/capped piles, hollow sections, multi-sensor wave separation and
inclined/raked piles are outside this initial implementation.

Official status checked 19 October 2026:
https://store.astm.org/d5882-16.html lists ASTM D5882-16 withdrawn in 2025, no replacement.
https://www.astm.org/membership-participation/technical-committees/workitems/workitem-wk93548
is a reinstatement work item, not an adopted replacement. Store the exact contractual
procedure, edition, adopting project reference and withdrawal acknowledgement; no
catalogue-based compliance claim or redistributed standard text. A synthetic procedure
is identified as such. Verify status again when a project basis is adopted.

Primary physical-method references (limitations, not software acceptance rules):
https://www.pile.com/download/Low%20Strain%20Dynamic%20Testing.pdf
https://www.pile.com/resources/faqs/faq-can-certain-pile-lengths-determined-pit/
Primary numerical definitions: SciPy 1.16.3 installed APIs cumulative_trapezoid,
signal.butter and signal.sosfiltfilt; reference documentation
https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.sosfiltfilt.html
and corresponding butter/cumulative_trapezoid pages (official stable docs retrieved
as 1.18.0). Version-specific 1.16.3 documentation URLs were unavailable; actual
installed 1.16.3 signatures/docstrings were inspected and numerical behavior tested.

## Instrument and input requirements
Versioned CSV/XLSX long-table export with impact ID, sample index, time, value and
measurement position. Each impact explicitly declares acceleration or velocity,
time unit s/ms/us, signal unit m/s2, g, m/s or mm/s, uniform sample interval seconds,
linear scale and offset (physical_value=raw*scale+offset), explicit up/down polarity, full-scale raw bounds,
calibration evidence, expected minimum duration and documented sampling tolerances.
Conventional g=9.80665 m/s2 is unit conversion, not an inferred calibration. mV/count
inputs require documented physical scaling into an explicit supported output unit.
No proprietary binaries, screenshots or formula cells treated as measured signals.

Test metadata records pile UUID and installation revision, date/time with offset,
concrete age, head condition, sensor/instrument, calibration references, geometry,
wave-speed evidence and source-file hashes/sheet/row lineage. Unsupported/missing
metadata is incomplete. Raw evidence and every individual impact remain immutable.

## Reproducible pipeline
No resampling, interpolation, automatic exclusion or averaging. Reject missing,
nonfinite, duplicate/index-disordered or nonuniform records. User-defined quality
thresholds label clipping (at instrument bounds), duration, noise proxy and repeat
correlation; these are project settings, never standard acceptance thresholds.
Exclusions require impact ID and reason. Quality findings are retained, including
missing/insufficient pre-trigger data and filter edge regions.

For each selected impact choose explicit time-zero sample index. Relative time is
t_i-t_zero. Subtract none, mean, or fitted linear baseline using an explicit sample
window [start,stop); retain fitted coefficients. Acceleration integration is cumulative
trapezoidal integration with explicitly supplied initial velocity v0 at record start:
v_i=v0+sum((a_j+a_(j-1)) dt_j/2). Velocity input is not integrated. No end-drift removal
unless an explicit revised baseline is selected.

Filter is none, or Butterworth lowpass/highpass/bandpass with explicit order, cutoff
Hz, odd-padding length and sampling rate, forward/backward SOS filtering. Effective
zero-phase amplitude response is |H| squared; boundary transients can remain and the
padding-length region at either end is flagged as uncertain. Do not interpret edge
ringing as a reflector. Nyquist validity and record length are checked before filtering.

Optional displayed amplification is exp(alpha*max(t_relative,0)), with alpha in 1/s,
explicit nonnegative start time and explicit gain cap. Preserve unamplified velocity
and actual gain. Baseline/filter/integration precede amplification. The raw series is
never changed. Repeat alignment uses only user-selected time-zero indices; numerical
correlation compares coincident original sample grids, no automatic lag adjustment.

## Interpretation
User-marked candidate reflection sample, associated time-zero index, nominal wave
speed c (m/s), explicit lower/upper c and timing uncertainty determine estimated depth
d=c*(t_reflection-t_zero)/2. Bounds use c_low/c_high and timing uncertainty, never
precision beyond evidence. Require a causal marker after zero; candidates in declared unobservable or filter
edge intervals retain an explicit warning and cannot be treated as reliable reflectors. Candidate identity
is unknown: never automatically toe, defect type, unique cross-section or capacity.
Absent toe identification means length inconclusive, not failed. Specialists record
unobservable intervals/reasons, notes and recommendations, plus links to construction,
concrete reconciliation and available test evidence. Local review attribution is not
authenticated professional approval; no remediation choice or QA issue auto-closure.

## Predeclared numerical verification and specialist plan
Unit conversion relative tolerance 1e-12. Trapezoid is exact for constant/linear
acceleration: v0=0.2, a=2+3t gives v=0.2+2t+1.5t^2, abs tolerance 1e-12 m/s.
Constant/linear baseline removal abs 1e-10 in SI. c=4000 m/s, delay=0.005 s gives
candidate 10 m; c bounds 3600/4400 give 9/11 m absent time uncertainty, abs 1e-10 m.
A 100 Hz sine passed twice through order-2 100 Hz lowpass at 10 kHz sampling has
central amplitude ~0.5 (abs tolerance 0.01), independent of API-generated expected
samples. Preserve/flag padding edges; no claim that they are artefact free.
Known synthetic pulses at specified samples, different unit representations, time-zero
changes, nonuniform/clipped/truncated/noisy data, explicit exclusion, reproducibility,
cancellation and stale revision/report consistency form software verification.

Specialist gate requires licensed/adopted procedure review, calibration traceability,
permitted independently interpreted field records across supported conditions,
blind comparison with predeclared arrival/depth uncertainty criteria and signed
limitation/failure disposition. Calibration/training records must be separated from
independent validation. No default wave speed, toe assumption or acceptance threshold.
