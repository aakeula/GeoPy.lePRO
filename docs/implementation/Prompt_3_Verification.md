# Prompt 3 - Storage, revisions and recovery

Date: 17 October 2026 (Africa/Lagos). Application version retained: 0.2.0.dev1.

## Resumption and scope

Resumed an existing unfinished Prompt 3 implementation. Read repository instructions,
PRD, architecture, standing prompts and reporting amendment. Prompt 2 documentation
was the last completed record; storage code and tests were already present. This
stage enables local draft project workflows, not engineering calculations or imports.

Implemented: create/open/close/recent, project manifest, SQLite schema versions 1/2,
transactional migration and pre-migration backup, one persistence worker and OS
writer lease, UUID records and immutable revisions, raw attachment hashes and
staged recovery journals, local settings, debounced draft autosave with visible
failure, consistent backup, configurable automatic retention and verified ngfpack
exchange/restore to a new directory. Draft basis retains reference/datum metadata.
Execution, review and freshness remain independent; draft saving is not approval.

Persisted storage activities have immutable snapshots, shared PDF generation,
preview, native Save As and a central register. Historical PDF bytes remain intact;
regeneration creates another report revision. CSV register export now retains IDs,
revisions, method/configuration/software versions, units, evidence references,
status, warnings and snapshot hashes, and escapes spreadsheet formula prefixes.
Added a consistency assertion for those columns. Fixed the storage proof screenshot
to composite transparent Qt PDF rendering on white before saving the PNG.

## Automated verification on the development Windows host

All commands used `.\.venv\Scripts\python.exe` from the repository root.

| Command | Actual result |
| --- | --- |
| `-m pytest -q` before resumed changes | 67 passed in 58.06 s |
| `-m pytest -q` after changes | 67 passed in 49.80 s |
| `-m ruff check .` | Passed |
| `-m ruff format --check .` | 48 files already formatted |
| `-m pip check` | No broken requirements |
| `-m compileall -q src tests tools` | Passed |
| `-m geopy_lepro --storage-test output/prompt3-resumed-source` | Exit 0, passed |
| `-m geopy_lepro --storage-test output/prompt3-final-source` | Exit 0, passed |
| `-m geopy_lepro --self-test output/prompt3-source-diagnostic` | Exit 0 |
| `tools/collect_third_party_notices.py` | Exit 0; license manifest regenerated |

Integration tests cover stale writes, transaction rollback, second writers in a
separate process, actual process death at three attachment phases, recovery and
lease release, pre-migration backup and rollback, WAL-consistent backup/restore,
malicious archive paths/Windows aliases, tampering, future schema rejection,
cancelled/denied package writes, automatic retention and immutable report snapshots.
UI tests cover create/edit/autosave/reopen/recent, unsaved-close cancellation,
visible stale/disk failures retaining edits, attachments, backup/restore, report
preview/export/cancellation and backup configuration through real Qt widgets.
Native modal dialog results are substituted in tests, not manually clicked.

The first storage evidence run into the pre-existing `output/prompt3-source`
directory failed with WinError 5 replacing `project.ngfpack`; JSON records the
failure and no success was claimed. A fresh destination passed. The cause of
that original destination denial is not established. Automated existing-file
preservation tests passed.

## Observed rendered desktop/report behavior

Storage proof captured Project, Investigation, Audit and Reports at 1440x900,
1280x720 and 1000x650. Inspected the 1280x720 project form: readable labels,
scrolling and draft/unvalidated status. These are actual Qt renders, not physical
monitor/DPI qualification. Rendered both pages of `project-activity.pdf` with
`pdftoppm -scale-to 1400 -png` and inspected both page images: readable metadata,
snapshot hash, stored draft payload, units, warnings and provenance; no clipping.
The proof reopened quantity 624.25 and preserved UUIDs/attachment bytes after restore.

## Qualification limits

No clean-machine Windows, physical mixed-monitor DPI, assistive technology,
manual native chooser, actual disk exhaustion, installer/signing or independent
engineering validation was performed. Fault-injected failures are distinguished
from actual disk-full tests. Live projects are local-only; known sync-directory
names are guarded, not every possible sync client or mapped drive. Same-disk
backups are recovery convenience. Automatic backups require the app/project open.
Package limits: 10,000 content files, 512 MiB/file, 2 GiB expanded content.
No imported engineering entities, formulas, formal review/approval, XLSX or figures
are enabled. Local attribution and audit records are not authenticated/tamper-proof.

See the packaging results below before relying on the refreshed executable.

## Frozen build results

`-m PyInstaller --noconfirm packaging/windows/geopy_lepro.spec` completed
successfully; a second build confirmed the current source was included. Optional
`scipy.special._cdflib` hidden-import warning remains as in earlier proofs.
With PATH restricted to Windows System32 and PYTHONPATH/QT_PLUGIN_PATH cleared,
the frozen `--storage-test output/prompt3-frozen-storage` returned exit 0:
duplicate writer and stale update refused, two-page PDF preview passed, snapshot
restore passed and reopened draft value was 624.25. The executable and supporting
folder are `dist/GeoPy.lePRO/`. This is still a development-host result.

A repeated source `--storage-test output/prompt3-final-source` also returned exit 0
when replacing its existing package; the initial destination denial did not
reproduce. Existing destination bytes are published only after staged validation.

The frozen `--self-test output/prompt3-frozen-diagnostic` also returned exit 0,
status passed: spawned NumPy/SciPy probe, Qt 6.10.2 event loop, ReportLab PDF,
immutable register/export and three-page PDF preview succeeded under the same
restricted environment. No clean-machine deployment claim follows from this.

## Launch and next stage

From the repository root: `.\.venv\Scripts\python.exe -m geopy_lepro`.
Alternatively launch `dist/GeoPy.lePRO/GeoPy.lePRO.exe`, keeping its entire folder.
Choose New Project for durable drafts, or Open Synthetic Workspace for the temporary
demo. No blocking automated-check failure remains. Ready for requested Prompt 4
(transactional CSV/XLSX imports), subject to the qualification limits above.
