# Concrete quantity benchmark ledger — before kernel implementation

19 October 2026; named independent engineering reviewer PENDING. Decimal identities
established before implementation with literal pi
3.1415926535897932384626433832795028841971694 (42-digit arithmetic).

D=1m, toe=0m, cut-off=9m, placement top=10m, explicitly sourced allowance=.2m3.
Body=7.06858347057703478654094761237888148944363m3;
above-cut-off=.785398163397448309615660845819875721049292m3;
theoretical full extent=8.05398163397448309615660845819875721049292m3.
Delivered10, rejected1, returned.5, otherwise-unplaced.5 => available8m3;
allocated8 => difference −.05398163397448309615660845819875721049292m3;
ratio=.993297522091834692822829006164726673431142;
percentage=−.670247790816530717717099383527332656885828%.

Split allocation identity: 8m3 available, allocations5+3=8; each pile sees only its
own5 or3. Revision5+2 leaves1 unallocated; it does not accumulate previous revisions.
Equivalent D1000mm, levels0/9000/10000mm and8000L must match SI values. 1ft3 is
.028316846592m3, derived from exact foot=.3048m.

Changing placement top to9 with full-extent ticket0–10 must issue an extent mismatch
and no comparison ratio. No synchronized pairs means depth curve unavailable.
Pairs0m/0m3 and10m/8m3 at explicit times within placement support two recorded curve
points. Nonmonotone/missing/timezone-free pairs cannot support a curve.

Predeclared absolute tolerances:1e-9m3,1e-10 ratio,1e-8 percent and metres, rel=0.
These are software arithmetic checks, not engineering acceptance or defect criteria.
