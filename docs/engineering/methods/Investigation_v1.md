# Investigation methods v1 - specification before implementation

Date: 18 October 2026. Scope: recorded SPT correction and 1D self-weight stress.
Engineering reviewer: NOT SUPPLIED. Independent engineering acceptance: PENDING.
Named implementation/arithmetic checker: Codex (automated software agent; not an
independent engineering reviewer). Production method allowlist remains empty.
The GUI permits synthetic verification only until the missing review gate is met.

## References and distinction from standards

R1: FHWA GEC 7, Soil Nail Walls, FHWA-IF-03-017 (March 2003), section 3.4.2,
equations 3.1-3.3, printed p.28 (PDF p.59):
https://rosap.ntl.bts.gov/view/dot/50250/dot_50250_DS1.pdf
R2: FHWA GEC 6, Shallow Foundations, section 4.3.1, equation 4-1 and example,
printed p.33 (PDF p.39): https://highways.dot.gov/media/3156
R3: FHWA NHI-06-088, Soils and Foundations Volume I (December 2006), chapter 2,
sections 2.2-2.3 and Figure 2-7/Example 2-1, printed pp.2-19 to 2-21:
https://www.fhwa.dot.gov/engineering/geotech/pubs/nhi06088.pdf
R4: FHWA-NHI-16-072, Geotechnical Site Characterization (2017), equation 11.28,
hydrostatic limitation: https://www.fhwa.dot.gov/engineering/geotech/pubs/nhi16072.pdf

These are technical manuals, not an adopted project test standard. No standards
text or factor lookup tables are redistributed. A configured 3 x 150 mm SPT drive
is an explicitly selected supported data convention, not a claim of compliance
with an unspecified ASTM/ISO edition. Other drive conventions are unavailable.

## spt-explicit-v1

Inputs are three consecutively numbered increments with common borehole/test/depth,
measured status, actual penetration 0.15 m each, and nonnegative whole blow counts.
First increment is seating. Raw N = blows[2] + blows[3] (blows/0.30 m). Refusal,
not-tested, missing, duplicate or partial increments never yield invented N/N60.
The raw increments, equipment and refusal notes are copied into the output snapshot.

Energy ratio E is explicitly percent (E/100) or fraction. C_E = E_fraction / 0.60.
N60 = N * C_E * C_B * C_R * C_S (R1, equation 3.1; R2, equation 4-1).
All three other factors must be explicitly supplied, positive and dimensionless,
with individual sources and assumptions, even when unity. No automatic factor
selection based on equipment is implemented. Energy must have a recorded source.
Intermediate energy fraction/factors/products are output. Missing data returns
incomplete, not a successful calculation. No dilatancy, liquefaction, strength,
capacity or soil-property inference is performed.

## spt-cn-sand-sqrt-v1 (empirical normalization, optional)

For explicitly confirmed sand only: CN_raw = sqrt(Pa / sigma_effective),
CN = min(CN_raw, user_explicit_cap); N1_60 = CN * N60.
This is the sand exponent 0.5 form of R1 equation 3.3. Pa and effective stress
must be explicit and in the same supported pressure units (kPa, Pa, MPa or psf).
The user must supply positive stress applicability min/max, source, assumptions
and cap; out-of-range/zero/negative stress blocks normalization. No cap or stress
range is attributed to a standard. The synthetic cap 1.7 and 10-400 kPa bounds
used in verification are demonstration configuration, not adopted design factors.
If normalization is incomplete, preserve independently valid N60 and label the
requested normalized output incomplete. This is not a soil-property correlation.

## stress-hydrostatic-1d-v1

Depth z is positive down from an explicit ground elevation/reference datum.
A reviewed/locally approved model revision supplies contiguous nonoverlapping
horizontal layers from z=0 and positive gamma_moist/gamma_sat values, plus their
parameter provenance. gamma values are total unit weights, never submerged weights.
Coordinates/elevations share an explicitly confirmed vertical datum. Groundwater
observations retain dates and measurement references; a design scenario is a
separately reviewed interpretation, never automatically the latest observation.

At requested depth, split layers at each boundary and water depth zw:
sigma_v = sum(gamma_moist * h_above + gamma_sat * h_below).
u = gamma_water * max(0, z - zw). sigma_effective = sigma_v - u (R3/R4).
Water unit weight is explicit, positive and sourced, not an implicit 9.81 default.
Results are kPa when gamma is kN/m3 and depth m. A water table exactly on a layer
boundary is included once; stress is continuous. Requested depths include the
surface, layer boundaries and water table within the profile. Do not extrapolate
below the model. Above-water suction/capillarity, perched/artesian or multiple
heads, nonhydrostatic/seepage, external loads and layered aquifer solutions are
unavailable. Negative or above-ground water depths are unsupported here. Missing
properties, gaps/overlaps and incompatible references return incomplete diagnostics.

## Preconditions and review/freshness

Ground-model local review states: draft -> submitted -> checked -> approved ->
superseded. A new edit to a reviewed revision supersedes it and creates a draft.
Typed attribution records local responsibility, not authenticated identity or
independent method validation. Calculation output always remains draft; it never
inherits model approval. Dependency revision edits mark stored results/reports
stale transitively. Export never recalculates. Explicit recalculation creates a
new immutable run, preserving all previous snapshots and artifacts.

## Empirical soil-property correlations

No correlation is enabled. Candidate registry entries identify their references,
soil/input definitions and missing verified validity range/reviewer. Numeric
implementation, applicability verification and independent benchmark review are
required before enabling an estimate. Location/region is never an input factor.
