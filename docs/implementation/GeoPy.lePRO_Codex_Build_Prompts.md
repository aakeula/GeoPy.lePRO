# GeoPy.lePRO — Step-by-step build prompts

Copy the PRD and Architecture into the intended repository under docs/product and docs/architecture. Use the standing instruction with Prompt 1, then proceed sequentially. Each stage must leave runnable software. These documents are specifications, not an implemented application.

## Standing instruction

```text
Build GeoPy.lePRO from the PRD and Architecture in this repository. Read existing code and repository instructions first. Use an offline Windows desktop architecture: PySide6/Qt Widgets, pure Python engineering kernels, application services and local SQLite. Keep formulas and SQL out of UI files. Preserve units, provenance, raw inputs, revisions and immutable result snapshots. Never invent code factors, claim compliance from catalogue pages or enable unvalidated methods as approved design tools. Keep unsupported capabilities visible. Label synthetic data. Complete only the requested stage with meaningful tests, a runnable result and updated documentation. Report changes, run/check instructions, remaining limitations and the next stage. Use documented reversible defaults unless missing information actually blocks the stage.
```

## Prompt 1 — Bootstrap and deployment proof

```text
Implement stage 1A. Create the src layout, pyproject.toml, tested dependency lockfile, README and AGENTS.md with architectural boundaries and engineering validation rules. Confirm compatible Python/PySide6/numerical dependency versions from official documentation and the actual environment. Create a minimal desktop window and spawn-safe Windows entry point. Prove pure calculation code can run without Qt. Perform an early Windows packaging spike including Qt, NumPy and the proposed PDF renderer. Document actual results; do not claim unperformed clean-machine tests. No production geotechnical formulas yet.
```

## Prompt 2 — Interface shell

```text
Implement the full resizable desktop shell described in the PRD: start screen, sidebar routes, toolbar, breadcrumbs, collapsible inspector and status bar. Add reusable quantity fields, validation panels, evidence links, status badges and editable tables. Show a clearly labelled synthetic project to demonstrate layouts. Unfinished functions must say Not implemented and must not fake success. Support keyboard navigation, 1280x720 layout, DPI scaling and persistent page/filter state. Inspect screenshots at multiple sizes and test core navigation.
```

## Prompt 3 — Storage, revisions and recovery

```text
Implement project create/open/close, manifest, SQLite schema/migrations, repositories, single-writer control, immutable attachments and local settings. Add UUIDs, datum metadata, provenance and independent execution/review/freshness states. Implement staged file writes with recovery journal, draft autosave and visible save failures. Add consistent backups and safe ngfpack export/restore with checksums and archive path validation. Test interruption, migration rollback/recovery, second instances and unavailable destinations. Never back up a live WAL project by copying only its main database file.
```

## Prompt 4 — Data imports

```text
Implement CSV/XLSX templates and import wizard for boreholes, samples, SPT, laboratory results, groundwater and pile coordinates. Support sheet/column mapping, explicit units and datum, preview, duplicate resolution and row-level validation errors. Preserve source bytes and row lineage. Imports must commit transactionally with no silent row dropping. Distinguish blank, zero, refusal and not-tested values. Do not execute macros/external links; protect spreadsheet exports from formula injection. Test malformed, duplicate and mixed-unit datasets through the real UI workflow.
```

## Prompt 5 — Investigation and ground model

```text
Implement geoprobe_py SPT corrections and total/effective stress profiles as pure kernels with independent benchmark values and explicit assumptions. Distinguish energy percentages/fractions; preserve refusal and correction evidence. Require configured overburden method/range/cap. Add groundwater scenarios, layer editing, parameter provenance and approval workflow. Correlations remain preliminary estimates unless supported by verified sources and applicability metadata. Plot boreholes/stress/SPT with units. Editing upstream inputs must mark dependent results stale. Record validation evidence and unsupported conditions.
```

## Prompt 6 — Bounded pile design

```text
Implement release-1 circular bored-pile axial compression design. Document each method's equations, units, assumptions, applicability and independent benchmark before enabling it. Add segment shaft/base resistance, explicit coefficients/limits and clear unfactored/characteristic/design resistance breakdowns. Enable a code factor profile only when adopted edition/annex/clause references and reviewed factors are supplied; otherwise block formal code verification. Make unsupported downdrag/group/lateral/rock and missing SLS checks explicit. Add immutable jobs, cancellation/progress, depth-capacity plots and calculation traces. Test dimensions, layer boundaries, governing combinations and numerical failures.
```

## Prompt 7 — Construction records

```text
Implement per-pile installation records including actual strata/founding decisions, casing/support fluid, base/cage checks, tremie activity, concrete tickets and material tests. Link everything by persistent pile UUID. Reconcile theoretical and net placed concrete with rejected/returned quantities and missing-ticket flags. Depth-wise consumption requires synchronized volume and level measurements; ticket totals alone cannot produce it. Add evidence timelines, inspection issues and installation-sheet export. Test partial and contradictory records without automatic defect diagnosis.
```

## Prompt 8 — Static pile testing

```text
Implement static-test readings, separate gauge channels, calibration metadata, stage/hold validation and load-settlement/time plots. Keep procedure, interpretation and acceptance separate. Implement only independently sourced and benchmarked criteria. Davisson, Chin-Kondner, De Beer and diameter criteria are separate methods with applicability controls. Preserve selected branches/windows and regression diagnostics; label extrapolation. Return criterion-not-reached/inconclusive for insufficient evidence. Test unload/reload branches, gauge disagreement, missing holds, no intersections and unstable fits. Compare with stored design predictions without overwriting them. Keep PIT disabled for now.
```

## Prompt 9 — As-built QA and reviews

```text
Implement survey reconciliation with coordinate/datum/reference-level validation, uncertainty and project-specific tolerance profiles. Compute dx/dy/radial deviation; never infer shaft inclination from head-only coordinates. Add issue assignment, disposition, evidence and authorized local closure. Pe is only screening unless a validated structural method is implemented. Combine construction/testing/survey evidence into a per-pile completeness view. Missing data remains incomplete, never pass. Generate a draft close-out dossier. Typed local approval is not a verified digital signature.
```

## Prompt 10 — Reports and Windows release qualification

```text
Implement previewable PDFs and CSV/XLSX exports using stored snapshots and shared figure specifications. Include units, methods, standard editions, revisions, assumptions, warnings, unsupported checks, review/freshness states and report IDs. Visually inspect PDFs for clipping/legibility. Complete Windows installer, third-party notices and version metadata; uninstall must preserve projects. Test on clean Windows without Python/internet. Exercise recovery, backups, cancellation, disk-full, Unicode paths and DPI scaling. Produce an acceptance matrix against every PRD criterion with actual evidence and outstanding failures. Do not call the release production-ready without independent engineering validation.
```

## Prompt 11 — Advanced modules, individually

```text
Choose one advanced capability: CPT/CPTu, t-z/q-z, groups/consolidation, structural P-M, driven piles, PIT or monitoring. Start with method specification, supported conditions, data contract, UI journey and independent validation plan. Implement and validate that capability before enabling reviewed calculations. Preserve migrations and historical results. Do not attempt several advanced solvers in one stage. PIT must preserve raw/processed signals and uncertainty, without automatic defect diagnoses or unique geometry claims from ambiguous reflectograms.
```

Start with the standing instruction plus Prompt 1. Review the runnable result and checks before continuing.

## Mandatory amendment for every build stage — activity reports

Apply this instruction alongside the standing instruction and each staged prompt. The product branding is GeoPy.lePRO and its Python import package is geopy_lepro; the dot in the display name does not define Python package nesting.

```text
Read PRD section 18 and the Architecture activity-reporting amendment. Build the shared activity/report contracts and a working PDF/Save As path with the first persisted user-facing activity. For every subsequent implemented module/activity, add a report provider, Generate report action, preview, native Save As and central report-register integration in the same stage. Provide PDF summaries for all completed activities and meaningful CSV/XLSX/PNG/SVG supplements as specified. Include import validation, data-recording and review activities, not just numerical calculations. Store reports against immutable activity/result revisions with hashes and required provenance/warnings/status. Preserve old issued artifacts; never silently rerun calculations during export. Test at least one real activity-to-report workflow for every implemented module, plus cancellation and save failures. Do not defer all reports to Prompt 10; that stage qualifies and completes an already functioning reporting system. Advanced-module reports become available with the corresponding validated feature.
```
