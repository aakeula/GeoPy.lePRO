# Experimental axial load transfer, version 1

Specification established before implementation, 19 October 2026. Engineering reviewer: PENDING. Independent engineering acceptance: PENDING. Synthetic verification only; no serviceability approval.

## Scope and sources
Single circular bored pile, uniform elastic axial stiffness, monotonic compression, stationary ground and explicit bounded piecewise-linear shaft t-z and toe q-z curves. SI: m, kN, kPa. Ground and groundwater revisions must be approved/current. Groundwater is a provenance/scenario link; it does not generate curve parameters. Excluded: groups, cyclic/unloading, consolidation, downdrag, lateral response, time effects, rock sockets, cracking, body forces and construction simulation. Applied loads are incremental head loads; initial self-weight equilibrium is outside this model.

Primary methodological reference: FHWA NHI-10-016 (2010), Appendix D, https://www.fhwa.dot.gov/engineering/geotech/foundations/nhi10016/nhi10016.pdf ; FHWA NHI-18-024 (2018), Appendix C, https://www.fhwa.dot.gov/engineering/geotech/nhi18024.pdf . These describe load-transfer analysis, not mandatory empirical curve coefficients. No standard factors or empirical curves are supplied.

## Equations and conventions
Depth z and displacement w positive down; compression N positive. A=pi D^2/4, perimeter p=pi D. N=-EA dw/dz; dN/dz=-p t(w,z); N(0)=P; N(L)=A q(w(L)). Curves start at (0,0), have increasing movement and nondecreasing nonnegative resistance. Their final resistance is an explicit plateau. No softening or tensile response. All curve points, E, provenance category (measured/assumed/correlated/calibrated), source, uncertainty and applicability must be supplied. User curves are not independently approved correlations.

Linear axial rod elements have stiffness EA/h. Mesh includes all layer boundaries. Half of each element shaft surface is assigned to each endpoint, retaining both layer contributions at interfaces. Residual r=K w+shaft(w)+toe(w_L)-P e_0. Newton uses consistent spring tangents, tridiagonal linear solution and residual-reducing backtracking. Previous converged load step initializes the next. Force absolute/relative tolerances, movement tolerance, maximum iterations and mesh size are explicit inputs. Convergence requires both residual and last increment criteria. Singular tangents, resistance exhaustion and iteration exhaustion are failures; partial steps are diagnostic only.

## Predeclared verification
Before evaluating software: toe-only linear spring gives w_head=P/k_toe+PL/(EA), toe=P/k_toe. Linear shaft with free toe gives w_head=P/(EA lambda tanh(lambda L)), lambda=sqrt(p k_t/(EA)). Toe-only displacement tolerance 1e-10 m; linear shaft fine-mesh relative tolerance 0.2%; force equilibrium 1e-6 kN plus 1e-9 P; element compatibility 1e-10 m; step sensitivity 1e-7 m; mesh sensitivity 0.2% for the documented smooth example. Resistance must not exceed supplied plateaus by more than 1e-8 kPa. These verify numerics, not soil-model truth.

Published mechanics comparator: Ensoft TZPILE 2021 manual, section 5.2, https://www.ensoftinc.com/products/tzpile/doc/tzpile-users-manual.pdf . Its hand check uses L=40 m, D=1 m, EA=12320000 kN, two 20 m fully mobilized segments (1.075 and 1.625 kPa), toe movement 15 mm and toe force 90 kN; rounded program response is 259.6 kN and 15.600 mm. Predeclared comparison tolerances: 0.2 kN and 0.01 mm. The text elsewhere says 92 kN: this discrepancy must be disclosed. This steel-pipe example checks equilibrium/elastic mechanics only, not bored-pile applicability. Any synthetic ramp extending those plateau values is an assumed test curve, not a published curve reproduction. Full externally checked bored-pile response and named review remain outstanding.

## Revisions and release gate
Immutable input/output snapshots retain method version, all numerical settings, curve provenance, dependencies and diagnostics. Changes require explicit recalculation. Calibration must copy the original model and disclose changed parameters, static-test revision and non-uniqueness; calibration observations are not independent validation. No automatic engineering approval. Remain experimental until independent evidence and reviewer acceptance are recorded.


## Version 1 numerical implementation details
Line search tries a full Newton step followed by at most 29 halvings (factor 0.5).
Negative trial movement below -1e-12 m is rejected; smaller round-off values are
clipped to zero. These are numerical safeguards, not empirical soil coefficients.
Convergence also requires global equilibrium within the same force tolerance.
Boundary coordinates are retained exactly in the mesh; independent spring
contributions coexist at layer interfaces. Internal force is constant within each
rod element and jumps at lumped reaction nodes. Plots represent those jumps.
Zero-capacity shaft contributions have undefined mobilization ratio and are omitted
from that ratio plot, while their zero forces/stresses remain in the tables.

The synthetic benchmark ramps have no physical calibration. The published plateau
mechanics comparator uses an explicitly assumed ramp to plateau at 1 mm and a
linear toe spring passing through 90 kN at 15 mm. Only plateau equilibrium and elastic
shortening are compared with the cited hand-check response. It does not reproduce
all published curves or constitute independent bored-pile validation.
