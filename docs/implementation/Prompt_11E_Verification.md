# Prompt11E — offline foundation performance monitoring

20 October2026; GeoPy.lePRO0.11.5.dev1. Experimental monitoring arithmetic and
record management, not engineering/structural acceptance.11D's pending EC2 edition,
annex/project provisions, licensed copy and structural reviewer remain unchanged.

## Implemented scope

- Planned/installed/retired point/instrument metadata; existing persistent pile or
  project links and attributed external cap/structure identifiers; explicit units,
  sign/CRS/datum/benchmark, precision, calibration/evidence status, schedule and owner.
- Manual raw readings and separate monitoring CSV/XLSX wizard/templates. Explicit
  mapping and offset/decimal/unit/datum confirmation; original/normalized preview,
  validation, visible exclusions, cancellation and atomic commit. Original file,
  SHA256, template/mapping version and sheet/row/batch links are preserved, including
  a managed original-source attachment on each imported observation.
- Pure `monitoring-differences/1`: selected-baseline changes, exact-epoch compatible
  A-B differential movement, explicit elapsed-UTC interval rates and groundwater
  elevation/depth changes with original signs. Missing is not zero. Invalid/suspect/
  missing readings do not become movement results or bridge interval rates.
- Versioned project thresholds with direction/inclusive boundary, explicit units,
  selected baseline/time window, source/engineer/response and attributed local review.
  No universal limits. Per-point absent/no-eligible/provisional assessment is explicit.
- Distinct quality, overdue and exceedance events, idempotent reprocessing, response
  history and evidence-gated explicit closure. Acknowledgement and return below a
  limit never automatically close an event. Configuration/source revisions remain
  attached to historical assessments.
- Separate replacement/recalibration/reference series, explicit new schedule and
  baseline. Revision history, stale propagation and immutable processing snapshots.
  Generic draft writes cannot bypass the protected monitoring workflow.
- Native register/date-range/point/link/quality/event filters, entry/import, stored
  raw/change/rate/differential charts, baseline/threshold overlays, missing/quality
  indicators, source/history inspection and in-app response notifications.
- Opt-in evaluation timer while the workspace/application is open, with explicit
  processing configuration and interval. No sensor, external message, cloud or
  closed-app service is introduced.
- All setup/import/processing/evaluation/review/response activities use shared
  ActivityRecord/PDF/CSV/XLSX and meaningful PNG/SVG/register/Preview/Save As. The PDF
  is a human summary; full stored tables and evidence remain available. No export
  silently recalculates. Existing capacity/structural equations were not changed.

Schema2 already stores generic versioned records, dependencies, attachments and
activities; no destructive database migration is required. Existing project and
package formats are preserved.

## Numerical specification and independent evidence boundary

Equations, predeclared1e-12m and1e-12m/day tolerances, signs, scope and references
are in `docs/engineering/methods/Monitoring_Movements_v1.md`. Permitted hand-algebra
fixture: `examples/monitoring_benchmarks_v1.json`. Expected values were specified
independently of solver output:100→106mm over2days gives0.006m and0.003m/day;
20→22mm gives0.002m, A-B0.004m;106→109mm over1.5days gives0.002m/day;
groundwater elevation10→9.75m gives-0.25m.1ft equals304.8mm, not a survey foot.
These are synthetic numerical checks, not field validation or independent approval.
The complete desktop cycle additionally gives0.007m for the paired day7 readings.

The existing Validation & Reviews gate applies to the new method. Failed numerical
verification blocks execution; live preliminary use requires a current passing
version/build package and explicit acknowledgement. No named reviewer, signature,
accepted review or field-validation evidence has been invented or seeded. Genuine
requirements are listed in `docs/release/Validation_Framework_Assessment.md`.

## Actual checks

Commands use the repository `.venv\Scripts\python.exe` at its root. Local output
paths below are generated evidence, intentionally excluded from version control.

| Check | Actual outcome / evidence |
|---|---|
| Focused unit/integration/UI monitoring run |28passed in51.41s; `output/11e-monitoring-final.log` |
| Additional valid XLSX import |1passed in6.58s; `output/11e-xlsx-final.log`; zero/missing/cm units, template and original-source evidence links |
| Existing structural/import regression isolation |4passed in48.19s; `output/11e-regression-isolation.log` |
| Full qualification suite |400passed in829.62s (13m49s); `python -m pytest -o faulthandler_timeout=120`; `output/11e-final-full.log` |
| Repeated application initialization regression |20 UI tests passed in92.13s, including construction, storage, group, import and monitoring; `output/11e-ui-qualified.log` |
| Missing-reading unit validation |14 unit cases passed in0.20s after the final guard; `output/11e-unit-qualified.log` |
| Ruff |Passed: `python -m ruff check .` |
| Dependencies/compilation |`python -m pip check` passed; `python -m compileall -q src tests` passed |
| Source desktop cycle |Passed; `python -m geopy_lepro --monitoring-test output/p11e-final-source`; eight readings, manual+import,0.007m comparison, acknowledgement not closure, all five formats, Qt PDF preview, Save As action/cancel, restart/backup/restore |
| Windows one-folder build |Passed: `python -m PyInstaller packaging/windows/geopy_lepro.spec --noconfirm --distpath dist/p11e --workpath build/p11e`; final log `output/11e-release-build.log` |
| Exact source/frozen match |180modules matched; `python tools/verify_frozen_source.py dist/p11e/GeoPy.lePRO/GeoPy.lePRO.exe src/geopy_lepro output/p11e-release-source-match.json` |
| Frozen desktop cycle |Passed: `GeoPy.lePRO.exe --monitoring-test output/p11e-release-check`; frozentrue, eight readings,0.007m differential, all five formats,11-page PDF/Qt preview, manual/import, response, restart and backup/restore |
| Deployment self-test |Passed; frozen `--self-test output/p11e-release-self`; Qt event loop/PDF plus spawned NumPy/SciPy diagnostic |
| Independent export readers |Passed via `tools/audit_release_exports.py`: pypdf/Poppler, stdlibCSV, OOXML and openpyxl;654 matching table cells,721 XML cells, no spreadsheet formulas; `output/p11e-release-audit` |
| Render inspection |Final sampled report pages1,6,11 and stored plots inspected; no clipping observed. Full/raw tables remain in CSV/XLSX. Native chooser was automated in tests/proof; physical operator/high-DPI/assistive/Excel-desktop qualification remains unperformed |
| Diff/security review |Final staged inventory and sensitive-pattern scan recorded with the Git upload; confidential data, evidence originals, caches and generated artifacts excluded |

Two development full runs were interrupted at the import UI sequence; the first
also showed a structural test failure. They are not counted as passes. The isolated
four structural/import regression cases then passed. A120second traceback located
the repeatable stall in `create_application` replacing Qt's global Fusion style
during active wizard work. Application initialization is now idempotent: initial
appearance is unchanged, later lookups preserve the live QStyle. A new regression
checks style identity and the previously stalled20-test UI sequence passes. No
engineering equation was changed. The final full qualification below supersedes
those interrupted runs; the first structural failure's cause is not claimed proven.

Executable SHA256:
`1c190533c45a40e10003f89177128b2d8df034742fe31f0d97c5ced93ce12e46`.
This identifies an unsigned development-host build, not clean-machine deployment.

## Remaining limits and next stage

User instructions: `docs/user/Monitoring_Workflow.md`. Launch source with
`.\.venv\Scripts\python.exe -m geopy_lepro` or the locally frozen
`dist/p11e/GeoPy.lePRO/GeoPy.lePRO.exe`.

No interpolation, automated event closure, survey adjustment, inferred structural
behaviour, instrument uncertainty propagation, sensor/vendor adapters or remote
notifications. Schedules are bounded to2000slots per point/run and figure export to
four quantity/unit/sign groups; large registers lack pagination. Setup, review and
response use explicit JSON editors. Location metadata is descriptive. Pending
calibration/reference stability is disclosed rather than assumed resolved.

Clean Windows without Python/internet, physical manual/high-DPI/accessibility and
Excel checks, representative permitted field data, independent reviewer acceptance,
signing, current-stage installer qualification and distribution licensing remain
outstanding. Monitoring does not remove11D's structural-standard gate. Implementation
can be a basis for Prompt11F after the recorded software checks pass; it is not
production engineering authorization and no11F capability is implemented here.
