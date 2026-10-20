# GeoPy.lePRO repository instructions

Read `docs/product/GeoPy.lePRO_PRD.md`,
`docs/architecture/GeoPy.lePRO_Architecture.md`, and
`docs/implementation/GeoPy.lePRO_Codex_Build_Prompts.md` before implementing a
stage. Apply the standing instruction and mandatory activity-reporting amendment
with every prompt. Implement only the requested stage; leave unsupported features
explicitly unavailable. Use **GeoPy.lePRO** for displayed branding and
`geopy_lepro` for the Python import package.

## Architecture boundaries

- `src/geopy_lepro/domain` contains pure data, invariants, provenance, revisions,
  and status contracts. It must not import Qt, SQL/database libraries, filesystem
  APIs, application, infrastructure, or presentation modules.
- `src/geopy_lepro/engineering` owns numerical formulas and method implementations.
  It must run headlessly without importing Qt or report renderers and must not use
  SQL, filesystem APIs, infrastructure, or presentation modules. Numerical inputs
  and outputs are serializable data; do not pass widgets or database sessions.
- `src/geopy_lepro/application` orchestrates workflows through typed ports. It may
  depend on domain and engineering, but must not import concrete infrastructure,
  presentation, Qt, or a PDF renderer. Put external behavior behind interfaces.
- `src/geopy_lepro/infrastructure` implements application ports for storage,
  reports, workers, and platform behavior. Keep persistence and file operations
  here. A report adapter renders stored content; it does not implement formulas.
- `src/geopy_lepro/presentation` handles widgets and display state. Keep engineering
  formulas and SQL out of widgets, view models, table models, and plotting adapters.
  Use application interfaces. Workers must never modify widgets.
- `bootstrap.py` is the composition root. Guard executable entry points with
  `if __name__ == "__main__":`; call `multiprocessing.freeze_support()` before
  startup and keep module imports free of process, window, and filesystem side
  effects. Windows workers must be spawn-safe.

## Engineering and data rules

- No production geotechnical formulas are authorized in Prompts 1–2. Synthetic
  numerical diagnostics must say they are diagnostics, not engineering results.
- Before enabling a method, record equations, units, assumptions, applicability,
  source/version, predeclared tolerances, independently checked benchmarks, a named
  reviewer, and limitations. A test matching the implementation is not independent
  engineering validation.
- Never invent code factors or claim compliance from catalogue pages. Require
  the exact adopted edition, annex where applicable, clauses, authorized factor
  configuration, and independent validation. Do not redistribute standards text.
- Preserve raw inputs, source hashes, units, datum/reference metadata, provenance,
  revisions, method/configuration versions, warnings, and immutable snapshots.
  Distinguish execution, review, and freshness states. Missing evidence is not a
  pass; successful execution never automatically certifies a foundation.
- Expose unsupported conditions and missing checks. Label synthetic fixtures and
  preliminary/incomplete/stale outputs. Do not display unfinished actions as
  successful. Do not add advanced modules before their separate validation gate.
- Use reversible defaults. Do not choose an application distribution license or
  imply that third-party licenses authorize every future distribution model.

## Mandatory activity reporting

Use shared contracts in `application/reports` and renderer adapters in
`infrastructure/reporting`; domain and engineering must remain renderer-free.
With the first persisted user-facing activity, implement its immutable
ActivityRecord, provider, Generate report, preview, native Save As, and central
report-register integration in the same stage. Repeat for every implemented
module, including imports, validation, record entry, and review. Navigation and
individual keystrokes are not activities. Bootstrap diagnostics must be clearly
distinguished from project activities and engineering deliverables.

PDF is the common activity summary. Add meaningful CSV/XLSX tables and PNG/SVG
figures where supported. Preserve project/activity/entity IDs, input/result/basis
revisions, method/configuration versions, units, author, review/freshness state,
warnings, evidence references, timestamps, report IDs, and artifact hashes. Do not
allow output options to suppress required provenance or status. Render immutable
snapshots; never rerun a calculation silently during export. Preserve old issued
artifacts and register regeneration as a new revision.

Test at least one real activity-to-report workflow per implemented module, snapshot
consistency, required provenance, preview, cancellation, overwrite handling, denied
destinations, and interrupted saves. Failed/cancelled work may yield diagnostic
summaries, never fabricated engineering results. Prompt 10 qualifies and completes
an existing reporting system; it does not postpone reporting from earlier stages.

## Verification and completion

Use the repository virtual environment. From PowerShell at the repository root:

```powershell
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m geopy_lepro
```

Run focused checks while developing and the available full checks before claiming
completion. Follow README and `packaging/windows` instructions for the packaging
spike; the built artifact must exercise Qt, NumPy, and the selected PDF renderer.
Do not invent successful results when tooling is missing. A frozen executable on
the development host is not proof of a clean-machine deployment.

Record actual commands/outcomes and blockers. Separate automated checks, observed
desktop behavior, local frozen-build checks, and clean Windows checks that remain
unperformed. Update the limitations and architecture decisions with the change.
Finish with what changed, launch instructions, verified checks, blockers, and
readiness for the next requested prompt. Do not call this bootstrap production
ready or claim independent engineering validation.
