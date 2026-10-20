# Prompt11D structural sections — basis and implementation sequence

Prepared19 October2026 before implementation. Engineering review PENDING, reviewer
unnamed. Section resistance must precede cap enablement. A section result never
establishes member stability, durability, serviceability or foundation acceptance.

## Adopted provisions: unresolved, no silent selection

No structural standard edition, National Annex/project provisions, licensed-copy
location, authorized factors or adopted material/strain rules exist in this repository.
The user has been asked to supply them. No EC2, ACI, BS8110 or national factor profile
is adopted by this document. No coefficients from different editions may be combined.
Public examples below support numerical research only; they do not replace licensed
adopted provisions or authorize code-compliance claims. Code-specific resistance/cap
checks remain gated until their governing model and exact source are established.

Initial target scope: solid circular RC pile sections, static axial compression and
uniaxial bending, discrete longitudinal bars and declared concrete/steel laws.
Biaxial effects, prestress, seismic/cyclic, fatigue and fire excluded. Slenderness,
second-order effects, effective length, soil restraint, scour/exposed/weak lengths,
crack control, durability/cover and detailing must have explicit separate status.
Burial does not supply lateral restraint or effective length.

## Verified upstream handoff

11A supplies applied axial head load; its first rod-element force excludes the lumped
head shaft reaction and must not silently replace applied head load.11C distributes
vertical actions through axial pile forces and cap translation/rotation. Cap moments
are balanced by axial couples: they are not pile-section bending moments. Neither
method supplies member bending, a structural action classification, stability checks
or an adopted structural combination. Missing bending cannot receive a zero default.

Independent stored-result audit `output/p11d-prerequisite-actions.json`:8 group
force/moment balances and16 single-pile shaft+toe/applied-head balances passed their
predeclared11A/11C tolerances. No upstream calculation was rerun. The diagnostic is
software evidence only, not structural adequacy or independent engineering validation.

## Action preparation specification (independent of standard selection)

SI normalization: force kN, moment kN m, length m, stress kPa. Explicit unit maps,
original values/units retained. Compression positive. Local bending about x, z down,
moment positive with resultant force offset in positive y. Transfer M_new=M_old+
N*(y_old-y_new). Explicit same-eccentricity addition, when warranted, is M+=N*e_y.
An eccentricity ID already included in source moment cannot be added again; source
reference translation is separately recorded. Unsupported second-axis effects are
not projected away. Characteristic action components each require an explicit factor
and source; sum factored N/M componentwise. Already-factored actions prohibit another
action factor, including an apparent unity default. No adopted factors are supplied.
Missing classification, units, axes, moment or reference is incomplete, not zero.

Primary unit reference: NIST SP811(2008), appendixB and footnotes,
https://www.nist.gov/pml/special-publication-811/nist-guide-si-appendix-b-conversion-factors/nist-guide-si-appendix-b9
and https://pml.nist.gov/cuu/pdf/sp811.pdf . International inch=.0254m,
pound-force=4.4482216152605N; SI prefixes exact. Transform equations follow moment
equilibrium in the declared right-handed system, not empirical design provisions.

Predeclared action tests: synthetic components(N,M,factor)=(10kN,1kNm,2) and
(6kN,2kNm,3) give38kN and8kNm. Moving reference from y=.5m to0 gives27kNm.
A separate explicitly absent .1m eccentricity gives30.8kNm; the same ID already
included must block addition. These artificial factors2/3 are numerical fixtures,
not recommendations or code factors. Absolute tolerance1e-10kN/kNm/m; unit equality
relative1e-12. Invalid/ambiguous input and double factoring/eccentricity must fail.

## Authorized generic numerical method — specified before implementation

The user authorized this bounded numerical workflow on19 October2026. Intended
standards family: Eurocode2. Edition pending confirmation; National Annex/project
provisions not adopted; licensed-copy location not provided; independent structural
reviewer not appointed. Code-specific verification BLOCKED pending approved basis.
Explicit analysis inputs below are not verified Eurocode design values.

Method ID `circular-explicit-strain-section/1`. Solid circular section, discrete
non-overlapping circular longitudinal bars, static monotonic compression and uniaxial
bending only. Plane sections and perfect bond; no tension stiffening, concrete tension,
confinement, buckling, fracture localization or post-peak softening. Steel bars are
concentrated axial areas at their centroids; their own bending stiffness is omitted.
The concrete occupying each full circular bar hole is removed, including its second
moment. This is an explicitly declared fiber idealization, not a detailing model.

Every material requires source, category (measured/assumed/correlated/calibrated),
uncertainty, modulus E in kPa, stress plateau f in kPa, and positive limiting strain.
Concrete: sigma=max(0,min(E*epsilon,f)); steel: sigma=clip(E*epsilon,-f,f).
Each limit must exceed or equal its supplied yield strain f/E. No hidden coefficients,
factors, strain limits or material values. Compression and epsilon positive; y in m
from circle centre, positive Mx gives compression at positive y. kappa in1/m.

For each circular concrete region, split the y-range at epsilon=0 and epsilon=f/E.
Within a segment sigma=a+b*y. Integrate exactly using circular segment area A,
first moment Q and second moment I, then N=a*A+b*Q, M=a*Q+b*I. With local ordinate
u relative to circle centre and radius r, primitives are:
A=u*sqrt(r²-u²)+r²*asin(u/r);
Q=-(2/3)*(r²-u²)^(3/2);
I=(r^4/4)*(asin(u/r)-(u/r)*(1-2*(u/r)²)*sqrt(1-(u/r)²)).
Translate local moments to the section centre. Subtract concrete bar circles; add
As*sigma_s and y*As*sigma_s. No spatial mesh is used: test independent high-order
quadrature and refine strain-boundary sampling instead of claiming mesh convergence.

Admissible strain planes are the convex polygon in (epsilon0,kappa*r) constrained
by epsilon0 +/- kappa*r <= concrete limiting strain and every bar's absolute strain
<= steel limiting strain. At least two distinct bar y-levels and reinforcement mirror
symmetry about the y-axis are required; unsymmetric x reinforcement could induce an
unsupported second-axis moment and is rejected. Enumerate
pairwise half-plane intersections and order vertices. Sample every boundary edge
with an explicitly supplied subdivision count; map to N,M. **The image of this strain
boundary is a response locus, not a certified resistance envelope or an inclusion
test.** In particular plastic plateaus can make it non-injective. Keep tension
branches visible for diagnostic context; supported action demands remain N>=0.

Action matching minimizes squared normalized N/M residuals using constrained SLSQP
with exact strain-domain inequalities and multiple declared seeds. Explicit input
settings: maximum iterations, optimizer tolerance, N/M equilibrium tolerances and
boundary subdivisions. Preserve residuals, iteration totals and strain constraints.
After constrained minimization, use a Powell hybrid equilibrium-root refinement
with the same explicit optimizer tolerance and maximum function-evaluation count
equal to the declared maximum iterations. The refined point is retained only when
its residual decreases and its strains satisfy the original domain. An unconstrained
root outside that domain never supplies an admissible result. Preserve separate
optimizer success, evaluation count and residuals (iteration counts for SLSQP).
Only a residual within both predeclared tolerances and admissible strains is a
numerically matched action. Failure returns unresolved diagnostics, never pass/fail
structural acceptance. State numerical optimizer success separately from matching.
Explicit recalculation is required after source/model/build changes.

Numerical guards (not design limits): radius .01–10m,2–100 bars, strain limit<=.1,
edge subdivisions4–200, maximum iterations10–1000, optimizer tolerance<=1e-6 and
explicit equilibrium tolerances<=.1kN/.1kNm. No material/geometry/numerical settings
are supplied by the blank setup. Concrete action profiles use31 display stations;
these stations do not perform the integration or certify a material failure mode.

Predeclared independent analytical fixtures (no tested solver used for expectations):
radius .5m; four .02m-diameter bars at (+/-.3,0),(0,+/-.3)m;
Ec=20,000,000kPa, fc=20,000kPa, eps_c_limit=.002;
Es=200,000,000kPa, fy=200,000kPa, eps_s_limit=.01.
These artificial values are SYNTHETIC, not recommended design inputs.
At uniform epsilon=.0005: N=10,000*(pi*.5²-4*pi*.01²)
+100,000*(4*pi*.01²)=7967.078969503715kN; M=0.
At uniform epsilon=.002: N=20,000*(pi*.5²-4*pi*.01²)
+200,000*(4*pi*.01²)=15934.15793900743kN; M=0.
At epsilon0=0,kappa=.001/m: the compressed semicircle gives
N=Ec*kappa*(2*r³/3-Ab*.3-4*.01³/3)=1664.755044407846kN;
M=Ec*kappa*pi*r^4/8 - Ec*kappa*(Ab*.3²+4*pi*.01^4/8)
+Es*kappa*(2*Ab*.3²)=501.6177848394169kNm.
Steel axial forces cancel in this half-compression example. The two bars centred on
y=0 remove positive semicircle first moments 2*(2*.01³/3). The last expression
removes positive-half concrete holes and adds both off-axis steel bars;
bar-circle intrinsic steel inertia intentionally absent. Expected constants must be
checked against these closed forms, not regenerated from the kernel. Absolute
tolerances N1e-7kN, M1e-7kNm; relative1e-10. Geometry area tolerance1e-12m².
Action equilibrium examples use N1e-4kN/M1e-5kNm. Boundary strain tolerance1e-10.
Sampling n versus2n must preserve vertices and uniform-compression endpoints; it
does not establish a code envelope. Quadrature comparison tolerance1e-5 relative
with integration boundaries explicitly split at law transitions.

These are independently derived analytical software benchmarks. They are not a
published circular RC ultimate resistance example, field calibration, independent
engineering review or validation of supplied material laws. Published example
matching and representative externally checked engineering evidence remain pending.

## Background references — no adopted code profile

Plane sections: strain epsilon(y)=epsilon0+kappa*y. With explicitly documented
material laws and strain-domain limits, N=integral(sigma_c dA)+sum(As*sigma_s),
M=integral(y*sigma_c dA)+sum(y*As*sigma_s), accounting for concrete displaced by
reinforcement. Geometry, integration, constitutive laws, strain limits, reduction factors
and interaction-domain assessment must be specified and independently benchmarked
before enabling the resistance method. Do not use an arbitrary N/Ncap+M/Mcap ratio.
Do not infer an EC2/ACI resistance from an unconstrained generic strain-plane sweep.

Verified primary research examples (not adopted provisions):
- ACI E702.2, Reynolds/Kramer(2007), interaction diagrams, ACI318-05 teaching example:
  https://www.concrete.org/portals/0/files/pdf/e702.2_interaction_diagram_for_concrete_columns_2007-02-20.pdf
  Rectangular geometry and that edition's factors do not validate a circular/other-edition method.
- StructurePoint, circular spiral column interaction example under ACI318-19, original
  hand-calculation publication:
  https://structurepoint.org/publication/html/Interaction-Diagram-Circular-Spiral-Reinforced-Concrete-Column-ACI-318-19/Circular_Column/01._Design_Data/01._Design_Data.htm
- European Commission JRC89037, Eurocode2 background/applications worked examples(2014),
  https://publications.jrc.ec.europa.eu/repository/handle/JRC89037 . Educational source,
  not substitution for the project's licensed edition/annex/clauses.

The generic analytical fixtures above do not validate any code-specific resistance
profile. Its independent circular benchmark values/tolerances, convergence studies
and exact adopted material/strain rules remain to be recorded for that separate method.
No benchmark expected value may come from the section implementation being tested.
Public/synthetic fixtures cannot be promoted into field validation or an independent
review. Concrete structural strength and geotechnical resistance remain separate.

## Cap gate

No cap arrangement or normative strut/node/bearing/anchorage/shear/punching model has
yet been adopted. Select a bounded arrangement only after the section method is
implemented and verified and licensed governing provisions are supplied. Preserve
cap reference transfer, group load-path compatibility and every governing check.
Missing member, cap, durability/serviceability/detailing checks leave overall assessment
incomplete; conceptual views must never be represented as fabrication drawings.
