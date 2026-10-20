# Initial bored-pile axial methods v1 - specification before implementation

18 October 2026. Named independent engineering reviewer: PENDING. The user will
provide reviewer/evidence. Codex is the implementation/arithmetic checker, not an
independent engineer. Production method allowlist remains empty. Only explicitly
synthetic projects may execute these preliminary numerical services. No formal
code profile is enabled and no calculation automatically approves a foundation.

## Sources and supported scope

R1: FHWA-NHI-18-024, GEC10 Drilled Shafts: Construction Procedures and Design
Methods (2018), section 10.3.5: equations 10-3/10-4 (areas), 10-7 (beta), 10-16
(alpha), 10-19 (clay base), 10-14 (sand SPT base); PDF pp.289-300, printed
10-9 through 10-20. https://www.fhwa.dot.gov/engineering/geotech/nhi18024.pdf
The official PDF was read locally after the browser reported its size limit.
R2: MoDOT Engineering Policy Guide 751.37.3.6/.7, equations 751.37.3.17,
751.37.3.19 and 751.37.3.21, checked 18 October 2026:
https://epg.modot.org/index.php/751.37_Drilled_Shafts
These are technical references, not adopted project standards. Agency-specific
coefficient tables and resistance factors are not adopted by this implementation.

Single straight, circular, constant-diameter, conventional bored piles; axial
compression only; horizontal contiguous soil layers, clay under short-term
undrained loading and sand under drained loading. Hydrostatic stress uses the
Prompt 5 method. No rock, unusual/cemented soils, permanent casing, slurry/post-
grouting effects, scour, groups, lateral/moment, uplift, downdrag, buckling,
structural resistance, seismic/cyclic degradation, drained clay or layered bearing
failure prediction. Unsupported conditions block a resistance result. Long-term
clay suitability and compatible mobilization of shaft/base resistance are unresolved.

## Geometry, forces and parameters

SI calculation units: m, m2, kPa, kN. Input length m/mm/ft, pressure Pa/kPa/MPa/psf/
tsf, force N/kN/lbf/kip where explicitly supported. 1 tsf=95.76051796067168 kPa;
1 lbf=0.0044482216152605 kN. No implicit units or datum. Depth positive downward;
head/toe elevations positive upward on the model datum; length=head-toe. Head must
be at/below recorded ground; toe below head and within the approved model.

Model and water must be locally approved/current. Select individual parameter
UUIDs from that model. Clay su has pressure units and a recorded source. Sand base
uses a parameter explicitly named N60, never raw N or (N1)60. No parameter is
inferred from a region, soil label or coefficient table. Coefficients require value,
source, assumptions, explicit min/max, diameter/depth applicability and parameter
bounds. Caps require units/source. Layer soil classification is an explicit
interpretation, not automatic recognition of borehole descriptions.

Actions have explicit permanent/variable/other components and compression-positive
convention including effective pile self-weight in the supplied permanent action.
No weight, buoyancy, favourable/unfavourable classification or combination factor
is supplied automatically. Record the load-reference/basis explanation. Negative
components, lateral or moment demand are unsupported. Material/source are recorded;
no stiffness or structural capacity is inferred.

## Shaft resistance: alpha-explicit-v1 and beta-explicit-v1

A_s=pi*D*h; clay q_s=min(alpha*su, supplied q_s_limit).
Sand q_s(z)=min(beta*sigma'_v(z), supplied q_s_limit).
R_s=sum(pi*D*integral(q_s dz)). Coefficients are constant only inside an explicitly
configured layer; they are not universal coefficients. No alpha/beta correlation
is implemented. Hydrostatic stresses are split at layer/water/exclusion boundaries.
Sand cap intersections are split analytically; endpoint averaging across a cap
intersection would overestimate resistance and is not used. Clay su is constant
inside the selected layer, with no interpolation of laboratory points.

Top and near-toe shaft exclusions, their source and construction assumptions are
mandatory explicit inputs (zero is allowed only as an explicit sourced assumption).
Excluded segments remain in the trace with zero contribution and the exclusion
reason. Permanent casing/support-fluid/post-grout configurations are unsupported;
construction condition must be explicitly confirmed as the supported conventional
uncased configuration. No construction certification is inferred.

## Base resistance

base-clay-nc-explicit-v1: q_b=min(Nc*su, supplied q_b_limit), R_b=q_b*pi*D^2/4.
Nc is explicitly supplied with bounds/source, not automatically 9. This is the
parameterized total-stress expression, not adoption of FHWA's entire coefficient
selection procedure. The engineer must justify Nc, strength basis and applicability.

base-sand-n60-fhwa2018-v1: q_b=0.60*N60 tsf, limited to 30 tsf. The 0.60 empirical
coefficient and source must be explicitly configured, not silently inserted.
Lower project caps may be explicitly supplied; larger caps and altered coefficients
are unsupported by this method version. N60 must be >0 and <=50; refusal or
incomplete penetration is never treated as 50. This is the clean-base drilled-shaft
correlation at a displacement of 5% of D, not a settlement calculation or allowable
load. Its calibration is not assumed valid for all Nigerian sites or installations.

For both base methods the initial scope requires a uniform interpreted bearing
zone from toe to 2D below toe, covered by the approved investigation/model depth.
At a layer boundary the soil immediately BELOW the toe governs. All layers in the
2D zone must have the same supported soil class and selected su/N60 value. Weak or
mixed bearing zones and extrapolation are unsupported; there is no hidden average
across a material change. Record the bearing-zone interpretation explicitly.

R_unfactored=R_s+R_b is an estimate; simultaneous mobilization is not verified.
It is not automatically characteristic or design resistance.

## Factor arithmetic and formal code gate

Optional synthetic-factor-arithmetic-v1 accepts INDEPENDENTLY supplied sourced
characteristic shaft/base resistances R_sk/R_bk; it never relabels the unfactored
estimate as characteristic. R_d_sandbox=R_sk/gamma_s + R_bk/gamma_b.
For each explicitly configured combination E_d_sandbox=gamma_G*G+gamma_Q*Q+
gamma_O*Other. All factors, component origins and configuration/version references
are supplied, positive, and recorded. Governing supported arithmetic is the largest
E_d/R_d; a numerical ratio <=1 is only a preliminary arithmetic comparison.
No partial factor is inferred from Eurocode, AASHTO or allowable-load safety factors.
An ASD/limit-state mixture or unknown framework is blocked.

Formal profiles require exact edition, generation, annex/application, clauses,
authorized reviewed factors and independent rule/benchmark acceptance in a
shipped allowlist. That allowlist is EMPTY, even if a user types 'approved'.
First- and second-generation Eurocode metadata cannot enable or mix rules. Supplied
basis/profile metadata is retained and missing evidence is reported. There is no
formal code-compliance pass in this release.

Serviceability: 'Settlement assessment not implemented'. Elastic shortening is
not calculated. Structural and other unsupported checks remain separate unresolved
assessments. Overall assessment is ALWAYS incomplete, including successful runs.

## Comparisons, revisions and independent acceptance

Diameter/toe-depth grids are bounded to 100 explicit candidates. Head level and
scenarios remain fixed; candidate length/toe are derived with recorded conventions.
Invalid candidates remain visible with diagnostics, never dropped. Comparison plots
show discrete successful calculated points without interpolation. Saved inputs,
source revisions, job states and final results are immutable snapshots; exports
never recalculate. Changed geometry/actions/basis/model/water mark dependencies
stale. Cancellation or worker failure commits diagnostics, never successful partial
resistance results. Production enablement requires a named independent reviewer,
representative site evidence and method/scope/benchmark acceptance.
