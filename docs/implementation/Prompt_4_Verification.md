# Prompt 4 - Data templates and traceable imports

Date: 17-18 October 2026, Africa/Lagos. Application: 0.4.0.dev1.
Template: geopy-import-1. Validator: record-validation-1.

## Entry gate

Read AGENTS.md, PRD, architecture, staged prompts and reporting amendment plus
existing storage/UI/report code. Before implementing imports:

` .\.venv\Scripts\python.exe -m pytest -q tests/integration/test_projects.py tests/ui/test_durable_shell.py `

Result: **25 passed in 37.31 s**. This verifies saving/reopening, UUID/revision
retention, original attachments, WAL-consistent backup/restore, locking, recovery,
backup retention and the real Qt storage journey. No initial storage blocker found.

## Implemented scope

Eight versioned datasets: boreholes; soil-description intervals; samples; raw SPT
increments/blows/equipment/refusal; laboratory results linked to samples; dated
reference-based groundwater observations; design pile geometry/coordinates/levels;
and separate surveyed pile observations linked to design piles.

CSV and bundled XLSX templates include definitions, requirements, units, version
and labelled synthetic examples. Data areas start empty. Examples require explicit
selection and never enter an actual project automatically. The wizard supports
file/dataset/sheet selection, mappings and reusable profiles, explicit units/date/
decimal/reference confirmation, original/normalized preview, validation, deliberate
correction/revision/exclusion, reconfirmation and transactional batch commit.

Original evidence is hashed/attached before parsing; activities preserve mapping,
units/references, physical source row/sheet, batch UUID, findings and excluded rows.
Every attempt is reportable, including failed/cancelled reads and interrupted work.
Import completion is distinct from validation. Confirmations read stored immutable
validation plus a checked project revision context. Imported records keep UUIDs and
revision history and appear in the proper module's Imported records tab.

PDF summaries and CSV/XLSX findings are generated from immutable snapshots, registered
with report IDs/hashes, previewable and exported through native Save As. Spreadsheet
cells are literal/formula-safe. Old artifacts remain unchanged. Full row findings
are in supplements; PDF summary dispositions are explicitly limited to 100 rows.
No calculation, SPT correction, soil correlation, survey comparison or foundation
method was implemented. All imported observations remain draft/unreviewed.

## Automated checks on development Windows 11 x64

All Python commands use the repository `.venv/Scripts/python.exe`.

| Check | Actual result |
| --- | --- |
| Entry storage integration/UI checks | 25 passed, 37.31 s |
| First complete stage suite | 87 passed, 113.06 s |
| Final full `-m pytest -q` | **90 passed, 90.69 s** |
| `-m ruff check .` | Passed |
| `-m ruff format --check .` | 60 files already formatted |
| `-m pip check` | No broken requirements |
| `-m compileall -q -x node_modules src tests tools` | Passed |
| `-m pip install --no-build-isolation --no-deps -e .` | Installed 0.4.0.dev1 |
| `tools/collect_third_party_notices.py` | Regenerated installed license manifest |

Pinned additions installed into the repository venv: openpyxl 3.1.5, et-xmlfile 2.0.0,
defusedxml 0.7.1, tzdata 2025.2. Initial sandboxed pip networking failed; approved
network installation succeeded. Bundled artifact-tool generated eight XLSX templates;
openpyxl is the app's offline runtime reader/exporter, not a Node dependency.

An initial broad compileall followed the authoring node_modules junction and failed
on read-only dependency paths. Corrected command explicitly excludes node_modules;
project compilation passed. The authoring junction is ignored and never shipped.

Tests cover all eight real activity-to-report workflows and all three formats,
original source hashes/row lineage, template metadata, profile persistence, UUIDs
and reopen/backup/restore, blank versus zero/not_tested/refusal, mixed units,
ambiguous dates/decimals/references, missing required columns and links, overlapping
intervals, duplicate resolution and explicit revision/exclusion, malformed files,
XLSX formula/macro/external-link rejection, formula-safe exports, cancellation,
transaction rollback, stale confirmation rejection, preserved exports on denied
writes, interrupted render cleanup and abandoned-attempt recovery. Real Qt tests
drive the wizard, module tables, all dataset commits, previews and export actions.
Native dialog return values are substituted; manual native-dialog operation is
not claimed. Fault-injected disk/interruption checks are not physical disk exhaustion.

## Observed source application behavior

Commands `-m geopy_lepro --import-test output/prompt4-source`,
`--import-test output/prompt4-final-source`, and
`--import-test output/prompt4-release-source` returned **exit 0 / passed**.
The proof drove the actual wizard with a bundled XLSX synthetic example, explicitly
confirmed units/references and example consent, committed the record, generated/
previewed/registered/exported PDF/CSV/XLSX, reopened the project and restored the
backup with the same record UUID and all artifacts.

Inspected wizard validation/confirmation screenshots and the source report's three
Poppler-rendered pages. Provenance, source hash, mapping, counts, warnings/status,
units, IDs and evidence are legible without clipping. Added a selected-row
field-by-field original/normalized view so users can inspect values beyond an
elided JSON cell. Source evidence directories retain the screenshots and JSON.

Artifact-tool rendered Data, Definitions and Synthetic examples for all eight
workbooks. Inspected their contact sheets: clear headers, required/optional/type
columns, units, empty Data areas and labelled examples. Generated resources are
bundled; workbook reading was exercised through the actual wizard. Physical Excel
application interaction was not performed.

## Issues found and resolved

- Existing attachment activities use sha256, whereas imports use source_sha256.
  The new evidence-reference adapter initially assumed both. Guarded the import
  field so ordinary attachment/recovery journeys retain their existing behavior.
- A report-filled package exposed Windows MAX_PATH during restore in a long test
  path. Shortened temporary restore directory names and artifact filename
  components. Full identifiers remain in manifests and reports. Restore test passed.
- Artifact-tool workbooks can omit worksheet dimension metadata. Replaced assumed
  max_row/max_column availability with guarded streaming limits; valid templates
  now parse while row/column guards remain enforced.
- Tabular exports avoid placing a large canonical snapshot into one Excel cell;
  metadata/mapping and individual source/normalized fields are separate rows.

## Local frozen build

The first refreshed PyInstaller directory build completed successfully and its
`--import-test output/prompt4-frozen-import` returned **exit 0 / passed** under PATH
restricted to Windows System32 with PYTHONPATH/QT_PLUGIN_PATH cleared. Packaged XLSX
template import, all three exports, PDF preview, reopen and backup/restore passed.
A final notice/resource refresh and repeated frozen checks are recorded below.

## Remaining limits and next stage

See docs/user_guide/imports.md and engineering/limitations.md for bounded formats,
units, cell/row/file limits and workflow instructions. Large-dataset performance,
physical DPI/mixed-monitor/accessibility, manual Windows destination dialogs,
actual disk exhaustion, installer/signing and clean Windows without Python/internet
remain unperformed. This is not production-ready or independently engineering
validated. Prompt 5 must introduce any SPT/stress/correlation capability only after
its method specification, independent benchmarks, tolerances and named review gate.

## Final qualification record (18 October)

The final `-m PyInstaller --noconfirm packaging/windows/geopy_lepro.spec` completed
successfully after refreshing notices and restricting resource collection to the
eight XLSX files. Inspected the resulting template inventory and license manifest;
openpyxl, et_xmlfile, defusedxml and tzdata are included. Existing optional
scipy.special._cdflib hidden-import warning remains; exercised numerical APIs passed.

With PATH set to Windows System32 and PYTHONPATH/QT_PLUGIN_PATH cleared:

- `Start-Process ... --import-test output/prompt4-final-frozen-import`:
  **exit 0**, passed, three-page PDF preview, PDF/CSV/XLSX register/export,
  reopened record and backup restore passed.
- `Start-Process ... --self-test output/prompt4-final-frozen-diagnostic`:
  **exit 0**, passed, spawned NumPy/SciPy probe, Qt 6.10.2 event loop,
  ReportLab PDF/register/export and Qt PDF preview passed.

Source ordinary `-m geopy_lepro` was launched as a bounded smoke test and remained
running without console errors; automated source/frozen wizard renders provide the
observed GUI evidence. An earlier Start-Process WaitForInputIdle probe did not work
for the console Python launcher; it is not counted as desktop-behavior validation.
Smoke-test processes were stopped afterward. No clean-machine or manual dialog
claim is made. Final Ruff/format and pip dependency checks passed.

Launch from PowerShell: `.\.venv\Scripts\python.exe -m geopy_lepro`, or
`dist/GeoPy.lePRO/GeoPy.lePRO.exe` with its entire directory. Follow the import guide
for the synthetic manual journey. No blocking automated failure remains. Ready for
Prompt 5's separately specified and independently benchmarked investigation methods;
no production engineering method is enabled by this stage.
