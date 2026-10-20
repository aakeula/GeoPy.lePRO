# As-built Cartesian reconciliation v1 — pre-implementation basis

Scope: explicitly matched points on the same pile, in compatible Cartesian projected
coordinates, horizontal/vertical datums and level reference. No geographic lat/long,
CRS transformation or implicit datum equivalence. Inputs retain original units;
m/mm/ft convert using exact definitions1mm=.001m and1ft=.3048m. Coordinates are
Easting, Northing and elevation positive upward. For survey M and selected design D:
dE=M.E-D.E; dN=M.N-D.N; radial=hypot(dE,dN); dZ=M.Z-D.Z. Original design, surveyed
and explicitly approved revised design points remain separate records.

Reference: elementary Euclidean Cartesian distance (Pythagorean identity), not a
construction-standard acceptance rule. No standard coefficient, universal positional
limit or compliance claim is used. Uncertainty is user-stated nonnegative linear
measurement uncertainty, not a statistically inferred confidence interval. If the sum
of stated design and survey uncertainties straddles a configured radial/absolute-level
limit, comparison is inconclusive; this is a conservative bounded screening convention,
not a probabilistic assessment. Exact equality meets the configured numerical limit
but may remain inconclusive with nonzero uncertainty. Missing/invalid evidence is not pass.

Inclination is available only from two explicitly identified shaft-centre measurements
at distinct elevations, same pile/reference system and a supplied measurement-method
source and suitability acknowledgement. ratio=horizontal centre separation/abs(dZ),
angle=atan(ratio) degrees, referred to vertical; elevations and horizontal units are m.
No inclination is inferred from head-only survey, no extrapolation of head eccentricity
along the shaft and no measurement-fit or uncertainty propagation beyond recording inputs.
This two-point chord is not proof of the complete shaft axis; no automatic inclination
acceptance unless an explicitly sourced profile limit is supplied. Unsupported profiles
and head/shaft mixtures are blocked.

All numerical reconciliation is SYNTHETIC ONLY pending named independent method reviewer
and representative field validation (not yet supplied). Evidence capture and review may
occur on live projects. Profile source/applicability/version/review are explicit; locally
approved profiles are not independent method acceptance. Eccentricity/Pe screening,
reinforcement, pile-group/cap redistribution and structural capacity are unavailable:
create a required external structural review and attach checked calculations instead.
No automatic remedy, working load or foundation certification.

Independent algebra benchmark ledger (declared before kernels), rel0:
- Design(E100,N200,Z10)m, measured(100.03,200.04,9.98)m gives dE+.03,dN+.04,
  radial.05,dZ-.02m. Alternative source(100030,200040,9980)mm gives same result.
- Design(0,0,0)ft, measured(3,4,1)ft gives radial1.524m, dZ.3048m.
- Shaft centres(0,0,10)m and(.03,.04,0)m give ratio.005,
  angle0.2864765102770745deg. Head-only and coincident levels give unavailable.
- Supplied synthetic radial limit.04m gives exceeds/review required, .06m gives
  within configured numerical criterion, never foundation acceptance. .05m with
  total uncertainty.001m gives inconclusive.
Predeclared absolute tolerances: Cartesian/radial/level1e-9m, ratio1e-12,
angle1e-10deg. Independent checker: automated algebra identities, not a named engineer.
Requirements, evidence status, local authority attribution, issue history and dossier
are workflow records, not numerical engineering validation.
