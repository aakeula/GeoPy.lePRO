# Investigation benchmark ledger v1

Declared before implementation, 18 October 2026. Named engineering reviewer:
PENDING USER EVIDENCE. These references/hand arithmetic establish expected software
values; successful tests do not establish independent engineering acceptance.

Tolerances predeclared: N/N60 and dimensionless products abs 1e-9; stress abs
1e-8 kPa; depth/unit conversion abs 1e-10 m. Structural rejection/state checks exact.

B1 (published independent example): R2 section 4.3.1, p.33: N=30, measured ER=80%
gives N60=40 for explicitly unity CB/CR/CS. A test drive of 5/14/16 blows over
three 0.15 m increments is a synthetic decomposition of the published N, not a
published field record. E=0.8 fraction must give identical output.

B2 (independent hand arithmetic, synthetic factors, not standards): N=30,
ER=75%, CB=1.1, CR=0.8, CS=1.2: CE=1.25, combined=1.32, N60=39.6.
No lookup of coefficients is permitted.

B3 (independent algebra, synthetic bounded CN config): N60=40, Pa=100 kPa,
effective stress=25 kPa, sand: sqrt(4)=2; explicitly selected cap 1.7 -> CN=1.7,
N1_60=68. At effective stress=100 kPa, CN=1 and N1_60=40. At 400 kPa, CN=.5
and N1_60=20. Bounds [10,400] and cap are demonstration choices only.

B4 (published independent stress example): R3 Example 2-1/Figure 2-7, p.2-21,
110 pcf constant total unit weight, groundwater at 10 ft, gamma_water=62.4 pcf:
at 10 ft total/effective=1100 psf, pore=0; at 20 ft total=2200 psf, pore=624 psf,
effective=1576 psf. Exact international conversion definitions foot=.3048 m,
pound-force=4.4482216152605 N produce 1 psf=.04788025898033584 kPa and
1 pcf=.1570874638462462 kN/m3. Expected SI at 20 ft: total=105.33656975673885,
pore=29.877281603729564, effective=75.45928815300928 kPa.

B5 (independent piecewise hand balance, synthetic): layer 0-2 m gamma=18/20,
layer 2-5 m gamma=19/21 kN/m3; water at 1 m, gamma_water=10.
At z=0: (0,0,0); 1 m: (18,0,18); 2 m: (38,10,28); 5 m: (101,40,61) kPa
in order total,pore,effective. Water at ground -> z=5: (103,50,53).
Water below the profile at 10 m -> z=5: (93,0,93).

Counterexamples: refusal/partial drive produces no N/N60; missing correction
factors yields incomplete N60; mismatched units/references, missing gamma, gaps,
overlaps, unreviewed layers, perched/artesian conditions and stale approved inputs
must not be rendered as current successful calculations. No numeric tolerance
can turn missing evidence into a pass. Independent named review of scope,
equations, inputs and benchmark selection remains an unfulfilled release gate.
