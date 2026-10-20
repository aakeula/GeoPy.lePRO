> Current development stage: **0.11.5.dev1**, Prompt11E offline monitoring.
> Open **Monitoring > Offline monitoring workspace**. See the
> [complete monitoring cycle](docs/user/Monitoring_Workflow.md),
> [method and benchmarks](docs/engineering/methods/Monitoring_Movements_v1.md)
> and [verification record](docs/implementation/Prompt_11E_Verification.md).
> Manual/CSV/XLSX observations, exact-epoch differences, rates, versioned thresholds,
> response history and stored reports remain EXPERIMENTAL. No sensors, closed-app
> monitoring, remote messaging or automatic engineering acceptance.
> Independent review/field evidence and clean Windows qualification remain pending.

> Previous development stage: **0.11.4.dev1**, Prompt11D's authorized generic circular
> section-analysis workflow. Open **Foundation Design > Experimental RC sections**.
> See the [workflow](docs/user/Structural_Section_Workflow.md),
> [method specification](docs/engineering/methods/Structural_Sections_v1.md),
> [genuine review/basis checklist](docs/engineering/Structural_Review_Enablement_Checklist.md)
> and [verification record](docs/implementation/Prompt_11D_Verification.md).
> Explicit material laws and N-M response loci are EXPERIMENTAL numerical inputs/outputs,
> not verified Eurocode design values or structural pass/fail. EC2 edition/Annex,
> licensed provisions and independent structural reviewer remain pending. Caps,
> code-specific checks, detailing compliance and production approval remain disabled.
> The earlier release notes below describe their respective historical stages.

> Prompt 10: unsigned **0.10.0.dev1 SYNTHETIC demonstration**. See
> [release guide](docs/release/User_Guide.md), [acceptance matrix](docs/release/Acceptance_Matrix.md)
> and [validation register](docs/release/Engineering_Validation_Register.md).
> Independent engineering review, clean Windows deployment, full performance qualification,
> signing and distribution licensing remain open.

# GeoPy.lePRO

Offline Windows desktop workspace. **Prompts 1–9 are implemented within their documented
scope**: durable projects/imports, investigation, bounded pile design, construction,
static testing and as-built QA/QC, with shared immutable activity reports.
Version: **0.9.0.dev1**. Python package: `geopy_lepro`.

Numerical engineering execution remains **synthetic-only**, pending named independent
review and representative validation evidence. Records/reviews do not automatically
certify a foundation. Clean-machine deployment and release qualification remain open.

## Launch

From PowerShell in this repository, with the prepared environment:

```powershell
.\.venv\Scripts\python.exe -m geopy_lepro
```

After a successful packaging build, launch `dist\GeoPy.lePRO\GeoPy.lePRO.exe`.
Keep its entire folder together. End users of that bundle do not install Python.

Use **New Project** to create a local `.ngfproj` directory, **Open Project** or
recent history to reopen one, and **Restore Backup** for a verified `.ngfpack`.
**Open Synthetic Workspace** remains a temporary layout demonstration.

Project metadata, draft basis and module draft forms now persist with UUIDs,
optimistic revisions and immutable activity snapshots. Draft autosave is optional;
Ctrl+S saves drafts and visible failures retain pending edits. These records are
unvalidated drafts, never imported investigation records or engineering results.
Audit & Files preserves original attachment bytes and checks their SHA-256 hashes.
Project settings expose automatic-backup interval, folder and retention; manual
backups are preserved. Keep live projects on local storage outside sync folders.

The workspace includes every requested module, sidebar navigation, toolbar,
breadcrumbs, search, resizable panels, a collapsible inspector and status bar.
Input/Validation/Results/Evidence/History tabs distinguish synthetic inputs from
unimplemented operations. Edits, filters, selections and tabs survive navigation and returning to Start.
Saved project draft values survive restart; temporary-demo edits and display state do not.
Closing a modified session asks before discarding it. Real project drafts persist; the temporary demo does not.

Reusable controls include explicit unit fields, decimal syntax feedback,
separate execution/review/freshness indicators, evidence-reference details and
tables with a frozen ID column, filtering, sorting, undo/redo and TSV paste preview.
Table edits are unvalidated synthetic text; unit conversion and engineering
validation are unavailable. Scroll content at smaller sizes; the inspector
automatically hides below 1200 logical pixels and can be toggled from View.

Saved project drafts expose Generate report, Preview and native Save As.
Reports lists immutable project activity PDFs and exports the activity register
as CSV with provenance and status. Live engineering calculation outputs remain unavailable; implemented synthetic activity reports are described below. **Reports** retains the working software
diagnostic workflow: generate in a cancellable worker, filter the immutable report
register, preview PDF, native Save As, Open saved file and Show save folder.
In the temporary workspace only this diagnostic provider exists; it does not export synthetic engineering
tables or claim a completed engineering activity. Diagnostic artifacts remain
under Windows local application data. PDFs retain provenance/hashes/status and
export never reruns a calculation. Project storage activities use the shared snapshot-report pipeline.

Keyboard: **Alt+N** navigation, arrow keys choose modules; **Alt+1â€¦9** first nine
modules; **Ctrl+K** record search; **Ctrl+R** Reports; **Alt+I** inspector;
**Ctrl+Home** Start; **F1** help. Tables support F2, Ctrl+Z, Ctrl+Y and Ctrl+V
paste preview. Fields and buttons have labels/accessibility names and native Tab focus.

## Recreate the development environment

Use Windows 11 x64 and CPython 3.12 x64. The exact interpreter and test evidence
are recorded in `docs/implementation/Prompt_1_Verification.md`.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --no-cache-dir -r requirements.lock
.\.venv\Scripts\python.exe -m pip install --no-build-isolation --no-deps -e .
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m ruff check .
```

`requirements.lock` pins the complete tested Windows development environment;
`pyproject.toml` owns direct runtime/development dependencies. Future dependencies
are added and locked when their features are implemented, rather than installed
as unused packages. The application license remains undecided; see third-party
notices before distribution.

## Deployment proof

```powershell
.\.venv\Scripts\python.exe -m geopy_lepro --self-test output\source-proof
.\.venv\Scripts\python.exe tools\collect_third_party_notices.py
.\.venv\Scripts\python.exe -m PyInstaller --noconfirm packaging\windows\geopy_lepro.spec
$proof = Start-Process -FilePath '.\dist\GeoPy.lePRO\GeoPy.lePRO.exe' -ArgumentList '--self-test', 'output/frozen-proof' -WindowStyle Hidden -Wait -PassThru
$proof.ExitCode
Get-Content output\frozen-proof\self-test.json
```

The self-test writes JSON evidence, a draft PDF, a register/immutable manifest,
a PDF rendering and a window screenshot. It exercises Windows spawn, NumPy,
SciPy, Qt Widgets, Qt PDF preview and ReportLab including bundled fonts.
The return code and JSON determine success; merely producing an executable does
not establish deployment success. See `packaging/windows/README.md` and the
verification record for actual outcomes and unperformed clean-machine checks.

Prompt 1 verification completed with 31 passing tests and successful source and
frozen development-host proofs. A host PATH/ICU DLL collision was found and fixed
in the spec. See [the verification record](docs/implementation/Prompt_1_Verification.md)
for commands, hashes, the initial failure and the clean Windows checks still pending.

## Interface verification

```powershell
.\.venv\Scripts\python.exe -m geopy_lepro --shell-test output\prompt2-layout
$env:QT_SCALE_FACTOR = '2'
.\.venv\Scripts\python.exe -m geopy_lepro --shell-test output\prompt2-layout-200
Remove-Item Env:QT_SCALE_FACTOR
```

The shell check captures Start plus all 11 routes at 1440Ã—900, 1280Ã—720 and
1000Ã—650 logical pixels, and records actual dimensions/device pixel ratios in
JSON. `QT_SCALE_FACTOR=2` simulates 200% Qt scaling; it is not a physical mixed-DPI
monitor or Windows display-settings certification. See
[Prompt 2 verification](docs/implementation/Prompt_2_Verification.md) for actual
test, visual inspection and packaged-run outcomes.

## Layout and next stage

`src/geopy_lepro` separates pure domain/engineering code, application contracts,
infrastructure adapters, desktop presentation and the composition root. Tests
enforce these boundaries. `docs` contains the specifications, decisions and
limitations; `document` retains the original supplied specifications.

Read `AGENTS.md` and the standing instruction/reporting amendment before each
stage. Prompt 3 adds project storage, revisions and recovery; see
[its verification record](docs/implementation/Prompt_3_Verification.md).
Prompt 4 adds traceable CSV/XLSX imports; see
[the import guide](docs/user_guide/imports.md) and
[Prompt 4 verification](docs/implementation/Prompt_4_Verification.md).
Prompt 5 is next: separately validated investigation methods and ground modelling. All unimplemented
features must remain explicit; no engineering method may be enabled without its
independent validation dossier. Windows installer, signing and clean-machine
release qualification remain later work.

## Storage verification

```powershell
.\.venv\Scripts\python.exe -m geopy_lepro --storage-test output/prompt3-storage-proof
```

This development-host proof creates a synthetic project, saves/reopens drafts,
checks duplicate writers and stale updates, preserves an attachment, generates and
previews a project activity PDF, and restores a consistent SQLite backup. Use a
fresh output directory for each evidence run. It is not clean-machine qualification.

## Import recorded data

Open/create a project, then **File â†’ Import recorded data** (Ctrl+Shift+I), or use
**Imported records â†’ Import / correct records** in Investigation, Foundation
Design or As-Built & QA. Templates and field definitions are accessible from those
same module panels and from step 2 of the import wizard. CSV templates contain a
versioned definitions/example preamble and a blank data area. XLSX templates have
blank **Data**, **Definitions**, and separately labelled **Synthetic examples**
sheets. No examples enter a project automatically.

Eight supported datasets: boreholes, soil-description intervals, samples, raw SPT
increments/equipment/refusal, laboratory results linked to samples, dated
groundwater observations, design piles and separate surveyed pile observations.
Imports preserve original bytes/hashes, mapping, units/references, source rows and
batch IDs. Invalid rows block confirmation unless explicitly excluded with a
reason. Corrections require explicit revision and retain old evidence. Reports
supports PDF summaries plus literal CSV/XLSX findings with preview and Save As.

```powershell
.\.venv\Scripts\python.exe -m geopy_lepro --import-test output/prompt4-import-proof
```

Use a fresh output directory. This automated development-host proof drives the
actual XLSX wizard, generates/previews all formats, reopens the records and restores
a backup. See the guide for a manual synthetic CSV demonstration. No SPT correction,
soil correlation, coordinate transformation or foundation calculation is enabled.

## Prompt 5

Investigation and ground-model workflows are available in their module tabs.
Calculation execution remains **SYNTHETIC ONLY** pending the named independent
reviewer and engineering acceptance evidence. See the
[interface walkthrough](docs/user/Investigation_Workflow.md),
[method dossier](docs/engineering/methods/Investigation_v1.md),
[benchmark ledger](docs/engineering/validation/Investigation_benchmarks_v1.md), and
[verification record](docs/implementation/Prompt_5_Verification.md).

```powershell
.\.venv\Scripts\python.exe -m geopy_lepro --investigation-test output/prompt5-proof-new
```

Includes explicit-factor SPT/N60, bounded sand overburden normalization, approved
layer/scenario self-weight stresses, evidence-linked parameters and local review,
immutable stale-aware runs, borehole logs, and registered PDF/CSV/XLSX/PNG/SVG
artifacts. No empirical soil-property or foundation solver is enabled.

## Prompt 6

The Foundation Design workspace now supports synthetic single bored-pile axial
compression: explicit alpha/beta shaft methods, bounded clay/N60 base methods,
layer contributions, separate supplied characteristic/factor arithmetic, comparison
grids, cancellable spawned jobs, immutable stale-aware results and five report
formats. Live methods and formal code verification remain gated. Settlement and
structural assessments remain unavailable; overall assessment is incomplete.

See [the interface walkthrough](docs/user/Pile_Design_Workflow.md),
[method specification](docs/engineering/methods/Axial_Piles_v1.md),
[benchmark ledger](docs/engineering/validation/Axial_Piles_benchmarks_v1.md) and
[verification record](docs/implementation/Prompt_6_Verification.md).

```powershell
.\.venv\Scripts\python.exe -m geopy_lepro --pile-test output/pile-demo-new
```

## Prompt 7

Construction now provides persistent pile/design-revision links, separate actual
observations, installation drafts, ticket deductions and split allocations,
inspection/material evidence, local issue review and stale-aware reconciliation.
PDF/CSV/XLSX and supported PNG/SVG plots share the central report register.
Live record entry is available; numerical reconciliation remains synthetic only
pending independent acceptance. No automatic construction acceptance is implemented.

Follow the [construction walkthrough](docs/user/Construction_Workflow.md) and
[verification record](docs/implementation/Prompt_7_Verification.md).

```powershell
.\.venv\Scripts\python.exe -m geopy_lepro --construction-test output/construction-demo-new
```


## Prompt 8 static compression tests

**Testing → Static-test workspace** now supports setup/calibration evidence, immutable
CSV/XLSX/manual readings, explicit processing decisions, native interactive plots,
Davisson/Chin-Kondner/De Beer/diameter criteria, local review and immutable reports in
PDF/CSV/XLSX/PNG/SVG. Numerical execution remains synthetic-only pending named engineering
acceptance. See [complete walkthrough](docs/user/Static_Test_Workflow.md) and
[verification](docs/implementation/Prompt_8_Verification.md). Templates are available in
the raw-readings tab and import wizard. Run a fresh synthetic desktop proof with
`.\.venv\Scripts\python.exe -m geopy_lepro --static-test output/p8-demo`.
No PIT, dynamic, uplift/lateral/bidirectional analysis or automatic foundation certification.


## Prompt 9 as-built QA/QC

**As-Built & QA → As-built QA/QC workspace** provides survey templates/manual entry,
explicit point matching/reference validation, Cartesian deviations, versioned project
tolerances, per-pile evidence/readiness, issue assignment/review/closure/reopening,
replacement links and draft close-out dossiers. External test reports remain attributed
evidence, with no claim that an unimplemented engine verified them. All activities
support PDF/CSV/XLSX and meaningful PNG/SVG plans through central Reports.
See [workflow](docs/user/As_Built_QA_Workflow.md), [method/benchmark basis](docs/engineering/methods/As_Built_v1.md)
and [actual verification](docs/implementation/Prompt_9_Verification.md).
Run `.\.venv\Scripts\python.exe -m geopy_lepro --quality-test output/p9-demo`
in a fresh output directory. Numerical use remains synthetic-only; no Pe/structural,
group/cap redistribution, PIT/dynamic interpretation or automatic certification.


Prompt 11A adds a separate **Foundation Design → Experimental load-settlement**
workspace, restricted to synthetic projects pending engineering acceptance. See
[the workflow guide](docs/user/Nonlinear_Axial_Workflow.md) and method dossier.
Run `.\.venv\Scripts\python.exe -m geopy_lepro --settlement-test output/p11a-demo`
for a synthetic project and restorable demonstration backup.


Prompt 11B adds **Testing → Experimental low-strain PIT**, with documented CSV/XLSX
imports, explicit processing profiles and specialist-review records. See
[the PIT guide](docs/user/PIT_Workflow.md). Run
`.\.venv\Scripts\python.exe -m geopy_lepro --pit-test output/p11b-demo`
for a labelled synthetic project, reports and restorable backup. Specialist/field
validation is pending; no live interpretation or acceptance is enabled.

## Validation & Reviews (0.11.2.dev1)

Open a project and use the **Validation & Reviews** menu. See [workflow guide](docs/user/Validation_and_Reviews.md) and [method/evidence assessment](docs/release/Validation_Framework_Assessment.md). Independent software, engineering-validation and review statuses are recorded per package/version/build. No genuine reviewer or approval is seeded. Run the synthetic native proof with `.\.venv\Scripts\python.exe -m geopy_lepro --validation-test output/validation-proof`.
# Prompt11C experimental group response (0.11.3.dev1)

Foundation Design now has an **Experimental pile groups** tab. It solves immediate
elastic response of identical vertical circular bored piles with a rigid free-standing
cap, supplied pair interaction coefficients, isolated head stiffness, static vertical
force/moments and load-point eccentricity. Independent baseline, explicit sensitivity,
signed tension diagnostics, immutable evidence/revisions, reports and Validation &
Reviews integration are included. No ultimate group/block resistance, structural cap
checks or long-term settlement is enabled; overall assessment remains incomplete.

Launch `.\.venv\Scripts\python.exe -m geopy_lepro`. In a labelled synthetic project,
choose **Create SYNTHETIC demonstration**, **Record SYN numerical benchmarks**, **Save
setup revision**, then **Run and compare baseline**. See
[Pile Group Workflow](docs/user/Pile_Group_Workflow.md) for explicit inputs, model limits,
reports, review requirements and the complete interface journey. Numerical verification
does not constitute independent engineering validation. Genuine review remains pending.

Source proof: `.\.venv\Scripts\python.exe -m geopy_lepro --group-test output/p11c-source-new`.
Use the separate complete `dist/p11c/GeoPy.lePRO` directory for the experimental frozen
build; earlier installers do not contain this stage. Development-host proof is not clean
Windows deployment qualification. See `docs/implementation/Prompt_11C_Verification.md`.

