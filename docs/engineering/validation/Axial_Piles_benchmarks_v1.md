# Axial pile benchmark ledger v1 - declared before kernels

18 October 2026. Independent engineering reviewer/acceptance: PENDING. These are
independently established arithmetic identities and reference comparisons, not
engineering validation by software tests. Named implementation/arithmetic checker:
Codex (automated agent). Live execution remains disabled.

Predeclared absolute tolerances: 1e-7 kN resistance; 1e-8 kPa stress/unit resistance;
1e-10 m geometry; 1e-10 dimensionless ratios; 1e-8 m2 area. Published rounded
worked-example comparisons have separate stated rounding tolerances.

B1 uniform synthetic clay: D=1 m, L=4 m, su=50 kPa, alpha=.5, Nc=9, zero explicitly
justified exclusions, caps inactive; bearing zone extends to6m within8m model.
R_s=100*pi=314.15926535897932384626433832795 kN;
R_b=112.5*pi=353.42917352885173932704738061894 kN;
R_total=212.5*pi=667.58843888783106317331171894689 kN.
Nc=9 here is a supplied synthetic coefficient, not a standard recommendation.

B2 uniform synthetic sand: D=1 m,L=4m,gamma_sat20,gamma_water10, water at ground,
beta=.25. Effective stress=10z kPa, q_s=2.5z, R_s=20*pi=
62.83185307179586476925286766559 kN. N60=20 in the uniform2D base zone;
q_b=12tsf=1149.12621552806016 kPa, base area=pi/4 m2. Base resistance=902.521619187598796514155150448068kN, independently calculated
with Decimal and literal pi before kernel implementation.
With shaft cap=5kPa: integral q_s dz=15 kPa*m, R_s=15*pi=
47.12388980384689857693965074919 kN (cap crossing at2m).

B3 mixed synthetic Prompt5 profile: layers0-2m clay,2-5m sand, gamma18/20 then19/21,
water at1m,gamma_water10. D=.5m,L=4m; alpha=.5,su50,beta=.25,N60=20.
Clay shaft=25*pi; sand mean effective stress39kPa gives9.75*pi;
shaft=34.75*pi=109.17034471224531503657685756896kN.
Base area=pi/16 m2, q_b=1149.12621552806016kPa, bearing zone4-5m.
R_base=225.630404796899699128538787612017kN; total=334.80074950914501416511564518098kN.
At toe2m, bearing material is sand immediately below the clay boundary.
At D=.75m,toe4m the2D zone extends to5.5m: no result, insufficient coverage.

B4 partial/excluded clay: D=1m, toe4m, top exclusion1m and toe exclusion.5m;
active length2.5m, q_s25kPa ->shaft62.5*pi=196.34954084936207740391521145497kN.
Excluded rows retain their lengths and reasons, not silently discarded.

B5 independent supplied characteristic values R_sk=300,R_bk=200kN, gamma_s1.5,
gamma_b2: sandbox R_d=300kN, separate from B1 estimate667.588438887831kN.
Case A G100,Q50,O20 with factors1.2,1.5,1 givesE_d215kN,ratio.716666666666667.
Case B G200,Q50,O0 yields315kN,ratio1.05 and governs. No formal code pass.
Settlement remains not implemented and overall assessment incomplete.

Published check: FHWA-NHI-18-024 Example10-3 printed10-20/PDF300 uses Nc9 and
su2571psf ->unit base23139psf. Its final453.6kip uses the ROUNDED23.1ksf value;
pre-rounded23139psf produces a slightly different total. Verify the published unit
value exactly, and final rounded total within1kip only with the rounding recorded.
Example10-1 printed10-14 has inconsistent Layer2 arithmetic (beta/unit resistance/
final units); it is NOT an authoritative expected total and is not silently copied.
No coefficient-correlation reconstruction or UU-to-CIUC conversion is implemented.

Counterexamples: unapproved/stale inputs, blank/negative units/actions, wrong
conventions, conflicting levels, insufficient shaft/base-zone coverage, mixed
bearing zones, unsupported soil/construction, N60>50/refusal, invalid coefficients,
unit caps, factor/ASD mixtures and missing characteristic derivation must not
produce a current successful formal design. Cancellation, process failure and
interrupted commit must preserve previous results and issue diagnostic activities.

Published pre-rounded unit base=1107.90131254599100176kPa and
R_base=2020.97477220835712224765550583587kN from a separate Decimal check.
Characteristic inputs are scoped to their supplied geometry; comparisons cannot
reuse them silently. Other candidates retain unfactored estimates and an explicit
unavailable factor-arithmetic status until separate characteristic values exist.
