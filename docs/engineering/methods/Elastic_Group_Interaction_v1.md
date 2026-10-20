# Elastic pile-group interaction — method specification v1

Declared before implementation, 19 October 2026. Method `elastic-group-interaction/1`.
EXPERIMENTAL. Independent engineering review PENDING, reviewer unnamed. No group
resistance, serviceability acceptance or structural cap certification is provided.

## Bounded scope

Immediate, small-displacement elastic response of 3–25 identical solid circular
vertical bored piles under static compressive vertical loading, connected by a
free-standing perfectly rigid cap. Non-collinear plan layouts only. Uniform diameter,
length, material EA and isolated head stiffness; homogeneous isotropic elastic ground
represented as a half-space. Pile heads share ground/cap level. Coordinates are design
coordinates in one explicit Cartesian metre reference; surveyed positions stay separate.
Rigid-cap rotations are kinematic vertical compatibility only, not lateral or bending
analysis. Exclude yielding, tension, nonlinear redistribution, unequal piles/stiffness,
layered elastic properties, finite bearing boundaries, lateral/battered piles, flexible
caps, cyclic loads, downdrag, raft contact, consolidation and other time effects.
Immediate response must never be labelled total long-term settlement.

## Primary references and adopted method

Poulos (1968), Analysis of the Settlement of Pile Groups, Géotechnique 18(4),449–471,
DOI 10.1680/geot.1968.18.4.449; author paper:
https://www.researchgate.net/profile/Harry-Poulos/publication/284518875_Analysis_of_the_Settlement_of_Pile_Groups/links/56724f4808aeb8b21c706d47/Analysis-of-the-Settlement-of-Pile-Groups.pdf

Poulos & Mattes (1971), Settlement and Load Distribution Analysis of Pile Groups,
Geomechanics Journal, pp18–28, sections3–4, equations5–9 and AppendixC:
https://geomechanics.org.au/wp-content/uploads/2026/01/G1_4.pdf

The implemented reduction uses supplied elastic pair-interaction factors and isolated
head flexibility. It does not reproduce the papers' continuum influence integrations
or digitize their charts. Factors require source, category, uncertainty, applicability,
evidence and exact geometry/ground basis. Their effect is an additional off-diagonal
soil-mediated displacement; independent t-z/q-z springs alone cannot provide it.
This is an approximate superposition method, not a mandatory standard provision.
No standard edition, coefficient, regional soil property or efficiency is adopted.

## Equations and conventions

SI: m, kN, kPa, kN m, radians. Right-handed x,y,z with z positive down.
Compression and head movement are positive down. Cap reference (xr,yr,zr);
X=x-xr, Y=y-yr. d=[w0,theta_x,theta_y]; A_i=[1,Y_i,-X_i].
Head movement w_i=w0+theta_x Y_i-theta_y X_i. Downward load V at (xl,yl)
gives b=[V,Mx+V(yl-yr),My-V(xl-xr)]. Supplied couples use right-hand signs.
Cap/pile dead weight is not added: applied actions must explicitly state their basis.

Isolated head stiffness k (kN/m) must already include pile elastic deformation
EA=Ep*pi*D²/4 and soil response; do not add PL/EA again. The input provenance
records this inclusion and the exact D,L,EA and ground/water basis. Optional stored
11A comparison is evidence, not a group interaction model. Nonlinear 11A curves
cannot be substituted silently for this linear working-range stiffness.

F_ii=1/k; F_ij=alpha_ij/k. alpha is symmetric, 0<=alpha<1 off diagonal,
alpha_ii=1. F must be positive definite. w=F P. Rigid-cap equilibrium AᵀP=b.
Solve F U=A, (AᵀU)d=b, P=Ud; compare to F0=I/k independent baseline.
No tension clipping or active-set redistribution: any negative pile action is an
unsupported solution, with signed values retained as diagnostic only. Each action
must lie inside the explicitly supplied common linear compression working range.
No universal group-efficiency or ultimate group/block formula is enabled. Individual
geotechnical resistance, block/group failure, structural pile/cap checks, serviceability
criteria and long-term settlement remain missing; overall assessment is incomplete.

## Numerical controls and predeclared tolerances

Dense, scaled-coordinate linear solves; no pile mesh or nonlinear load increments.
25 piles, 20 action cases, original plus four explicit sensitivity variants; worker
timeout120s. Numerical controls are explicit: absolute force and moment residual
tolerances, movement compatibility tolerance and condition-number ceiling (<=1e12).
Scaling uses maximum plan offset (m); no geometry is rounded. Reject rank-deficient
layouts, non-SPD matrices and ill-conditioning. One direct solution per case/model;
iterations=1, residuals retained. Numerical failure does not issue successful response.
Tension/out-of-range cases retain labelled diagnostics and fail the job. Compare full
and half actions for linear proportionality; pile permutation and coordinate translation
for representation invariance. Mesh refinement is inapplicable to this head-flexibility
model; the source of supplied factors/stiffness requires its own mesh-convergence evidence.

Declared verification tolerances before execution: independently derived four-pile
square k=10000kN/m,V=400kN,offdiagonal alpha=.2 -> P=100kN each,
w0=.016m,theta=0. Alpha=0 -> w0=.01m. Eccentric alpha=0,
X,Y=±1m,Mx=40,My=-80kN m -> P=100+10Y+20X kN;
w0=.01m,theta_x=.001rad,theta_y=-.002rad. Force/moment errors<=1e-7,
compatibility and analytic movements/rotations<=1e-10. Half stiffness doubles
movement. Supplied smaller alpha reduces concentric movement; spacing alone does
not generate a new alpha. Changed spacing requires a matching evidenced factor basis.

Independent published mechanics comparator: 1971 AppendixC six-pile rectangular
layout spacing5D; supplied alpha(.42,.35,.27,.25) for distances(5,7.07,10,11.2)D.
Normalize source force unit to one kN (no assertion about ton mass conversion),
V=300kN, isolated flexibility .012in/kN=.0003048m/kN. Published rounded corner
action57.4, middle35.2 in normalized kN; settlement1.66in=.042164m.
Predeclared tolerances .2kN and .0001m accommodate rounded printed coefficients.
The example is driven piles and final settlement: ONLY a matrix-mechanics comparator,
not independent physical validation of immediate bored-pile settlement. It is never
seeded as a real project or field validation. Full independently checked representative
bored-pile cases and external review remain outstanding.

The comparator's plan is normalized to D=1m,L=25m while retaining the printed
spacing/diameter ratios. Other artificial fixture material/ground metadata are not
claimed as a reconstruction of the published field conditions. Only supplied head
flexibility, alpha, actions and rigid-cap matrix mechanics are compared. This must
not be used as applicability evidence for those artificial metadata or for bored piles.

## Traceability and review

Immutable model, dependency and response snapshots; exact method/version/build,
ground/water and member UUID/design revisions, coordinate basis, alpha matrix, units,
provenance, solver settings, diagnostics and sensitivities. Upstream revisions stale
dependent runs and reports; recalculation is explicit. Validation package stores fixed
expected values, derivations and tolerances before actual runs; software passes do not
approve the method. Pending reviewer may remain unnamed. Local attribution is not an
authenticated signature; hashes establish file integrity only. No single-pile approval
is inherited. Formal reviewed use requires genuine scope/build-specific evidence and
authorized independent review in Validation & Reviews.
