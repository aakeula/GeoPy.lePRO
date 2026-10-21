# Geo.pylePRO launch presentation — 0.11.6.dev2

This change affects normal desktop startup only. The Python package, application
storage identity, project schema (2), main workspace title and engineering methods
remain GeoPy.lePRO / `geopy_lepro`. The user-approved startup artwork displays
**Geo.pylePRO**, with **by akeula** beneath PRO and the approved caption. No project
is opened, migrated or modified during startup. Startup diagnostics are local
software logs, not project activities or engineering deliverables.

## Launch and inspect

From the repository root in PowerShell:

```powershell
.\.venv\Scripts\python.exe -m geopy_lepro
```

The splash appears before reporting/numerical/storage imports. Actual stages are
Starting application, Loading reporting and numerical dependencies, Loading project
storage, and Preparing workspace. Completion is unknown: the native Qt progress
bar is indeterminate and never displays percentages. There is no minimum display
time or artificial delay. A fast start may show only a brief glimpse of some stages.
The splash closes after the main workspace has been shown and the event loop has
had an opportunity to process that show; it is not retained above the workspace.

For a repeatable capture and automatic close, explicitly opt into the splash proof:

```powershell
.\.venv\Scripts\python.exe -m geopy_lepro --startup-test output\my-launch-proof
$env:QT_SCALE_FACTOR = '2'
.\.venv\Scripts\python.exe -m geopy_lepro --startup-test output\my-launch-proof-200
Remove-Item Env:QT_SCALE_FACTOR
```

Use a new output directory. This creates only local proof files/settings, captures
the actual Qt widgets and main-window handover, records resource integrity and
event-loop heartbeats, then exits. Existing diagnostic flags bypass splash startup;
only this explicitly named proof intentionally displays it. Importing entry-point
modules remains free of Qt, numerical-library, window, filesystem and process
side effects. `freeze_support()` still precedes bootstrap dispatch.

## Design and implementation limits

The original `resources/images/Launch_Screen_v3.png` is unmodified:
SHA256 `7f9d0bf60837b82db9185b283a415570302322ef56a6c970babd507f5b7d8242`.
The on-disk filename begins with a capital L; the user-supplied lowercase path
resolves to this same file on Windows. `importlib.resources` reads the packaged
asset; there is no absolute development-machine asset path. Setuptools includes
PNG package data, and the Windows spec explicitly includes the image directory.

The initial implementation uses the complete bitmap for branding and illustration.
Title, attribution and caption therefore remain raster text, not selectable,
reflowing Qt typography. They are not duplicated. A solid midnight-navy status
panel covers the original baked-in loading bar AND message. Live Qt text and an
indeterminate teal bar occupy that panel. This panel is a visible difference from
the reference; its bar width/typography also differ. The image's decorative
engineering dimensions are artwork, not calculated project outputs.

The entire image is fitted without cropping or stretching, capped near 1120 × 630
logical pixels, centered in the screen's available geometry with 20-pixel margins.
Qt handles physical scaling. Small screens shrink the whole artwork: raster title,
caption and decorative dimensions consequently become smaller. Startup text is
native Qt with a minimum 9 logical pixels; this does not promise readable artwork
on arbitrarily small displays. Screen-size simulations do not replace manual
multi-monitor, accessibility or physical Windows DPI qualification.

Preparation imports and adapter composition run in one QThread. That thread never
creates widgets, opens projects, runs engineering calculations or modifies widgets.
Queued signals update stage text. Qt/PDF widget imports, theme application and
workspace construction stay on the GUI thread. Event-loop turns separate the
stage changes and handover; final widget construction is synchronous and bounded,
not a background GUI operation.

## Failure and recovery

Known preparation, resource and window-construction exceptions stop the loading
presentation and show an understandable error with Exit, details, and Open log
folder when available. Check installation/resources and local settings permissions
before retrying. Technical tracebacks go to the existing local application data
root under `logs/startup.log` (rotating at 1 MiB, three backups). Earlier versions
had diagnostic command logs but no normal-startup logger; this adds that logger
without changing the application-data identity. If logging itself is unavailable,
the error discloses it and details remain in the error dialog/stderr. Project files
have not been opened. Unrecoverable failure to initialize Qt itself cannot display
a Qt error dialog. No forced thread termination is used.

## Verification evidence

See the final verification record below for actual results. All generated test
projects, screenshots, logs, wheels and Windows artifacts are ignored under output,
build and dist. Confidential data, signing keys and private review evidence are
not part of this change. Existing engineering/review/production release gates are
unchanged; a splash or a successful software check grants no engineering approval.

### Final checks

Verified on the Windows 11 development host on 21 October 2026:

| Check | Actual outcome / ignored evidence |
|---|---|
| `.\.venv\Scripts\python.exe -m pytest -o faulthandler_timeout=120` | **437 passed**, 877.32 s; `output/splash-final-full-tests.log` |
| Focused splash + packaging tests | **34 passed**, 7.07 s; `output/splash-focused-final.log` |
| Splash tests with `QT_SCALE_FACTOR=2` | **11 passed**, 3.05 s; `output/splash-scale200-tests.log` |
| `.\.venv\Scripts\python.exe -m ruff check .` | Passed; `output/splash-ruff-final.log` |
| `python -m compileall -q src tests`; `python -m pip check` | Passed; no broken requirements |
| Ordinary source and frozen launch, without proof flags | Existing main window visible/responding; graceful close, exit 0; `output/splash-normal-startup.json` |
| Source/frozen Qt captures | 1440×900, 1280×720, 800×600 and 640×360 logical bounds, DPR 1/2; no image cropping; live status controls contained |
| Final frozen splash/handover | Passed at DPR 1/2; `output/splash-frozen-final-100` and `output/splash-frozen-final-200` |
| Initialization failure | Worker/window failures stop indicator; real error dialog and log inspected in `output/splash-failure-rendered`; early resource/logging failures exit noninteractively in opt-in proof tests |
| Wheel asset | Actual wheel includes the exact original PNG; `output/splash-wheel.log` |
| Fresh Windows freeze | Passed; `output/splash-freeze-final.log`; **184 modules match source** in `output/splash-frozen-source-match-final.json` |
| Frozen existing diagnostic | Qt, spawned NumPy/SciPy diagnostic and ReportLab/PDF preview passed; `output/splash-frozen-final-diagnostic/self-test.json` |
| Frozen storage workflow | Create/save/reopen, immutable attachment, backup/restore and PDF preview passed; `output/splash-frozen-final-storage/storage-test.json` |
| Isolated per-user installer | Installed artwork hash matched, startup/handover passed, missing installed artwork produced failed JSON/exit 1 without interaction, exact artwork restored, test copy uninstalled; `output/splash-installed-check.json` and `output/splash-installed-fault.json` |
| Source review | Tracked and untracked source scan: no credential-pattern findings; only this task's 19 paths selected for commit |

The ordinary launches took approximately 14.57 s (source) and 3.98 s (frozen) on
this shared development host. Capture proofs also do screenshot work and are not
startup performance benchmarks. Their largest final frozen heartbeat gaps were
0.672 s (DPR 1) and 0.313 s (DPR 2), including synchronous final widget construction.
The fast injected-service test hands over immediately when ready; production
startup schedules only zero-delay callbacks, never a minimum splash duration.

I visually inspected the actual Qt captures against the original, including the
small/DPR-2 rendering and the error dialog. Branding/attribution/caption spacing,
navy/teal palette and foundation illustration are preserved. The opaque status
panel, native progress appearance and stage typography visibly differ as described
above. Bitmap fine print is small at reduced logical sizes. No physical monitor
change, manual screen-reader qualification or clean Windows VM test was performed.
The installer and application remain unsigned development artifacts, not a release
or engineering validation.

Development findings were resolved before final verification: four initial
pre-show layout assertions failed because Qt deferred the resize event; the status
layout is now set explicitly before display. An earlier full run was stopped when
the final error path/tests changed, then restarted as the 437-test run above.
An installer harness initially inspected `$LASTEXITCODE` after a GUI launch even
though the application proof had passed; the corrected harness waits on the actual
process and reads its exit code. The PyInstaller optional
`scipy.special._cdflib` hook warning remains; exercised numerical APIs passed.

Two unrelated documents appeared during the work:
`docs/audits/Capability_Audit_2026-10-21.md` and
`docs/roadmap/Prioritized_Improvement_Plan.md`. They are preserved, excluded from
this commit and from the final local splash package. Environments, caches, logs,
generated artifacts and synthetic test projects remain ignored. No force-push,
repository visibility change, tag or published release is part of this task.
