# Prompt 2 — Desktop interface shell

Date: 17 October 2026, Africa/Lagos. Version: 0.2.0.dev1.

## Entry gate and scope

Read AGENTS.md, the PRD (including activity reporting), architecture and standing/
staged build instructions, plus the existing bootstrap, reporting implementation,
tests and Prompt 1 evidence. Prompt 1 was complete: baseline **31 tests passed**
again before implementation. The prior corrected frozen proof remains recorded
in Prompt_1_Verification.md. No blocking startup issue was found. The Windows
ICU build-path isolation remains intact; dependency pins were unchanged.

This stage implements the desktop shell and synthetic in-memory layouts only.
No engineering calculation, database query or numerical method was added to
presentation. Engineering/domain remain Qt-free and the production registry empty.

## Implemented interface

- Start screen: New Project, Open Project, Restore Backup, Recent Projects,
  application version and an enabled Open Synthetic Workspace action. Storage
  actions/history explicitly say Not implemented; no fictitious recent-file paths.
- Resizable main window with all eight PRD menus, toolbar, sidebar, breadcrumbs,
  cross-module record search, right dock inspector and bottom status bar. Panels
  can be resized; the inspector toggles through View/Alt+I and hides below 1200
  logical pixels. Input, overview and reporting areas scroll when space is limited.
- Overview; Project & Standards; Investigation; Ground Model; Foundation Design;
  Construction; Testing; As-Built & QA; Monitoring; Reports; Audit & Files.
- Overview record-count links and a labelled synthetic schematic/legend. Missing
  evidence and unassessed work remain explicit; no compliance or acceptance score.
- Reusable unit fields, decimal syntax messages, separate execution/review/
  freshness indicators, validation panels, internal evidence-reference dialogs,
  and consistent Generate report/Preview/Save As controls.
- Tables: frozen read-only ID, keyboard entry, sort/filter, selection, undo/redo,
  bounded multirow TSV paste preview with cancel and one undoable commit. No
  partial paste on malformed/out-of-bounds input; no engineering validation claim.
- Cached pages preserve edits, filter, selection and detail tab while navigating
  or returning to Start. Pages are constructed on first use. Close warns before
  discarding session edits. There is no restart persistence or project saving.
- Reports embeds the existing real diagnostic provider, cancellable background
  generation, searchable immutable register, Qt PDF preview and native Save As.
  Hidden filtered reports cannot remain exportable selections. All engineering
  report actions are visibly unavailable until an activity/provider exists.

No new persisted project activity exists. Navigation/temporary UI edits are not
recorded engineering activities. The mandatory reporting amendment remains in
force for Prompt 3 and each subsequent actual activity; no fake module reports,
approvals, attachments or successful calculations were introduced.

## Verification completed on development Windows 11 x64

Environment remains CPython 3.12.14, PySide6/Qt 6.10.2 and the Prompt 1 lock.

| Check | Result |
| --- | --- |
| Original baseline suite before changes | 31 passed in 13.86 s |
| Full updated `python -m pytest -q` | **42 passed in 14.09 s** |
| `python -m ruff check .` | Passed |
| `python -m ruff format --check .` | Passed |
| `python -m pip check` | No broken requirements |
| `python -m compileall -q src tests tools` | Passed |
| Source `--shell-test output/prompt2-verified-100` | Exit 0; status passed; 33 route captures plus 3 Start captures |
| Source `QT_SCALE_FACTOR=2 --shell-test output/prompt2-verified-200` | Exit 0; status passed; same sizes, device pixel ratio 2.0 |

Both capture runs confirmed actual requested logical sizes: **1440×900,
1280×720, 1000×650**. These are real Qt widget renders from separate application
processes. Device ratios were 1.0 and 2.0; no Windows display setting was changed.

Interface tests exercise real Qt mouse/key events, all sidebar routes,
breadcrumbs, Ctrl+K search, arrow navigation, Alt+5 routing, Alt+I collapse,
Tab focus, navigation-preserved edits/filter/selection/tab, decimal syntax,
paste preview cancellation/acceptance/undo, sorted-row mapping and immutable IDs,
scroll access at 1280×720, small-window inspector collapse, close cancellation/
discard, and an actual diagnostic activity-to-report/register workflow through
the Reports page. Existing report cancellation/export-failure/preview tests pass.
Native modal chooser results are substituted in automated tests, not physically
clicked through the Windows chooser.

Visual inspection covered Start, Overview, Project & Standards, Investigation,
Foundation Design and Reports at representative sizes/scales. Early captures
found compressed table content, an overlong evidence button and a narrow
inspector. Fixed with scrollable input/report bodies, a shorter labelled evidence
action, a minimum inspector width and automatic small-window collapse. Final
captures show readable controls, placeholders and state labels without overlapping
content. Scrolled-off content is accessible via the visible scrollbars. Screenshots
and JSON evidence are under the two `output/prompt2-verified-*` directories.

## Packaging

The Windows one-folder build was refreshed successfully for version 0.2.0.dev1.
The native executable then passed both checks with PATH restricted to Windows
System32 and Python/Qt environment paths cleared:

- `--shell-test output/prompt2-frozen-shell`: **exit 0**, all 11 routes at the
  three requested sizes (33 route captures plus 3 Start screenshots).
- `--self-test output/prompt2-frozen-diagnostic`: **exit 0**, the spawned
  NumPy/SciPy probe, ReportLab PDF/immutable register/export, Qt PDF preview and
  Widgets event loop all succeeded. This preserves Prompt 1's deployment path.

These are development-host checks, not clean-machine qualification. Build
warnings about optional scipy.special._cdflib remain limited to unexercised APIs;
the original packaging caution still applies. The executable is
`dist/GeoPy.lePRO/GeoPy.lePRO.exe`; keep its full directory together.

## Remaining limits / Prompt 3

Project New/Open/Recent/Save, SQLite, migrations, real attachments, persisted
revisions, draft autosave, backups and recovery remain **not implemented**.
Session state is intentionally not written across restarts. No imported records,
engineering validation/calculation, reviewed standards profile, acceptance result
or engineering report is implemented. Synthetic values are editable layout text,
not a validated data-entry engine. Unit fields do not perform conversion.

Qt scale-factor rendering and automated focus tests do not constitute a physical
100–200% Windows mixed-monitor transition test or assistive-technology audit.
Those, clean Windows without Python/internet, native-dialog manual checks,
installer/signing and release qualification remain unperformed.

**Ready for Prompt 3; no blocking startup or interface-check failure remains.**
The implemented shell is ready to receive Prompt 3's storage/revision/recovery
services. That stage must integrate persisted activities and reporting providers
without replacing the honest unavailable states with fake successes.
