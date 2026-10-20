# Concrete reconciliation v1 — specification before implementation

19 October 2026. Reviewer/independent engineering acceptance PENDING. Record entry
is available; numerical reconciliation is SYNTHETIC ONLY until acceptance. This is
quantity bookkeeping, not capacity, defect interpretation or construction acceptance.

Scope: constant circular bored piles, explicit diameter and common vertical datum,
positive-up levels. No coordinate transformation, overbreak inference, varying
diameter, void diagnosis or universal material acceptance limit is implemented.
Source: elementary cylinder geometry and conservation of recorded quantities;
no construction standard or standard acceptance coefficients are claimed.

After explicit m/mm/ft conversion, A=pi D²/4 m². Require toe < cut-off <= placement
top. Body volume=A(cut-off−toe); recorded above-cut-off volume=A(top−cut-off).
Selected full-placement theoretical volume=body+above-cut-off+explicit allowance;
cut-off-only volume=body+explicit allowance. Every allowance requires its source.
No allowance is assumed; enter a sourced zero where none is intended.

Ticket net available=delivered−rejected−returned−otherwise unplaced, all nonnegative
and converted explicitly from m3/L/ft3. Allocations are net placed amounts, never
gross amounts before deductions. Sum allocations <= net available. Unallocated
balance remains visible. Ticket and allocation identifiers are unique; a revision
replaces the current ledger entry while preserving its immutable original evidence.

Net placed Vp is the sum of allocations for the selected persistent pile UUID.
Difference=Vp−Vt; ratio=Vp/Vt; percent excess/deficit=100(Vp−Vt)/Vt. A negative
percentage means recorded deficit, never an automatic defect diagnosis. No match
between datum, allocation top/toe extents and selected geometry means no comparable
ratio/difference is issued. Numerical equality tolerance is 1e-8 m (software
reference matching only, not a construction tolerance). Full-placement and
cut-off-only ticket allocations must declare their actual respective extents.

Depth curves require explicit synchronized paired timestamps, cumulative placed m3
and concrete level observations, sources, common datum, chronological increasing
volume/level, zero volume at the toe and terminal volume/level consistent with the
selected ledger/extent. Measurements must lie within allocation placement times.
Only recorded points are plotted; no ticket-derived levels or inferred curve.
Missing/bad pairs leave total reconciliation available with diagnostics and no
depth-wise plot. Ticket totals alone can produce a labelled total-volume bar plot.

All raw inputs, geometry selection, design revision, units, timestamps, sources,
allowances, missing records, diagnostics and method version are immutable snapshots.
Edits mark dependencies stale and require explicit recalculation. Evidence review
uses local draft/submitted/checked/approved/superseded transitions; an approved
inspection is attributed human evidence review, never automatic pile acceptance.

Predeclared absolute tolerances, relative zero: volumes 1e-9 m3; ratios 1e-10;
percent 1e-8; lengths 1e-8 m. Independent arithmetic checker: Codex (automated),
not an independent engineer. Named human acceptance and representative records
remain required before live numerical enablement.
