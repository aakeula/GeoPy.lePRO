# GeoPy.lePRO — Product Requirements Document

Version: 1.0 planning baseline  
Date: 17 October 2026  
Target: standalone Windows desktop application  
Status: proposed implementation specification; engineering methods require independent validation before production use.

## 1. Product purpose

Provide one offline workspace connecting ground investigation, foundation selection, pile design, construction records, pile testing, as-built reconciliation and performance monitoring for Nigerian engineering projects. Every engineering conclusion must be traceable to its source data, method, project design basis and review history.

The product is an engineering decision-support and record-management application. It generates calculations and draft acceptance documents; accountable engineers review and authorize engineering decisions. A successful calculation, integrity test or tolerance check must never automatically certify a foundation.

## 2. Product decisions and assumptions

These are recommended defaults, not user-confirmed preferences:

- Name: GeoPy.lePRO; internal Python package: `geopy_lepro`.
- Windows 11 x64 is the initial supported production platform. Other operating systems and architectures are outside release 1.
- PySide6 with Qt Widgets provides the desktop interface. Python provides engineering and application services. No web server, browser, cloud account or installed Python is required on the user's machine.
- SQLite provides local project storage. One writable application session per project is supported. Project exchange uses explicit snapshots rather than simultaneous shared editing.
- English interface; SI engineering units internally; user-selectable display units only where tested. Dates are unambiguous; timestamps retain UTC and display project timezone, default Africa/Lagos.
- Release 1 focuses on conventional bored circular reinforced-concrete piles under axial compression, supported by investigation, installation records, static testing and as-built reconciliation. Other foundation types have explicit later milestones.
- Internet access is optional and never required for opening, calculating, saving or exporting a supported project.

## 3. Users and responsibilities

| Persona | Tasks | Interface emphasis |
|---|---|---|
| Investigation engineer/geologist | Import and validate logs, laboratory results and groundwater; interpret strata | Data grids, borehole logs, provenance, parameter comparison |
| Geotechnical designer | Approve ground model, select methods, design and interpret tests | Transparent assumptions, sensitivity plots, calculation detail |
| Structural designer | Supply actions, assess pile/cap effects and structural resistance | Load cases, coordinate alignment, eccentricity and demand summaries |
| Site engineer/QA officer | Enter installation records, evidence and inspections | Fast forms, bulk import, missing-evidence lists |
| Testing engineer | Validate instruments and readings, interpret SLT/PIT | Raw data, signal controls, curve selection, interpretation notes |
| Checker/project lead | Review revisions, resolve issues, authorize deliverables | Differences, approval queues, evidence links |
| Records administrator | Back up, archive and export | Project health, recovery, portable packages |

Local roles organize workflow but do not provide strong identity authentication or tamper-proof signatures. A typed name is an attributed local acknowledgement. Regulated digital signing, shared organizational identity and enforced separation of duties require a later security design.

## 4. Scope and release boundaries

### Release 1: complete, bounded engineering workflow

- Project setup and standards/design-basis register.
- CSV/XLSX import with mapping and validation; manual entry; immutable source attachments.
- Boreholes, SPT corrections, groundwater scenarios, laboratory records and approved layer parameters.
- Single bored-pile axial geotechnical resistance and transparent ULS/SLS summaries for explicitly supported, validated methods.
- Installation and concrete records.
- Static compression test plots and a bounded set of independently validated interpretation methods.
- Pile-head position reconciliation, evidence checklist and nonconformance management.
- PDF reports, CSV/XLSX exports, backup and project exchange.
- Integration tests, calculation benchmarks and packaged Windows testing.

### Later releases, with visible unsupported status until implemented

- CPT/CPTu interpretation and advanced ground-model sections.
- Nonlinear t-z/q-z simulation; consolidation and group settlement.
- Driven piles, uplift, lateral response, rock sockets, ground improvement and detailed shallow-foundation design.
- PIT signal processing and specialist interpretation; dynamic load testing and CSL import/integration.
- Validated reinforced-concrete P-M interaction and pile-cap/group redistribution.
- Long-term monitoring, optional external-system integration and organizational authentication.

Never present an unfinished solver as a working engineering feature. Demo datasets and prototype outputs must be conspicuously identified.

## 5. Nigerian project and standards configuration

Do not implement a universal Nigerian factor table. Each project records state, approving authority, client requirements, contractual specifications, responsible engineers and exact adopted standard editions. Regional soil descriptions are context, not automatic design parameters.

The register supports BS 5930; relevant BS 1377 and BS EN ISO 17892 test parts; BS EN ISO 14688; BS EN ISO 22475 and 22476 parts; adopted Eurocode 7 generation and applicable parts; BS 8004; structural design standards; pile execution standards; ICE piling specifications; and specified testing methods including ASTM D1143/D1143M or BS EN ISO 22477-1.

Record for each reference: designation, edition, amendment, title, application, contractual adoption, adopted National Annex where applicable, clause references, verification date, reviewer and licensed-copy location. Do not redistribute copyrighted standards within the app. Method implementations contain references and authorized configuration, not copied standard texts.

First- and second-generation Eurocode 7 implementations must be separate rule sets. DA1/DA2 must not be combined with a later-generation factor framework. An adopted UK National Annex is an explicit project decision, not a Nigerian default. ASTM D5882-16 withdrawal/reinstatement status must be checked when establishing the testing basis; historic contractual use must be labelled.

Standard profiles have states: draft, reviewed, retired. Editing a profile creates a new version. Existing calculations retain the old version. Missing required factors or unverified rules block the affected formal calculation; exploratory work, where allowed, is marked preliminary.

## 6. Navigation and application shell

### Start screen

Actions: New project, Open project, Open recent, Restore backup and Open sample project. Show version, recent-project location and missing/unavailable paths. Never open a writable sample as if it were a live job.

### Main workspace

- Top menu: File, Edit, View, Project, Calculate, Reports, Tools, Help.
- Top toolbar: Save status, Import, Validate, Run, Compare revisions, Export; actions depend on selection and permissions.
- Left navigation: Overview; Project & Standards; Investigation; Ground Model; Foundation Design; Construction; Testing; As-Built & QA; Monitoring; Reports; Audit & Files.
- Centre: entity list or table plus detail tabs. Main tabs are Inputs, Validation, Results, Evidence and History where applicable.
- Right inspector: selected entity, units, source, assumptions, confidence, review status and linked records; collapsible on small screens.
- Bottom status bar: project path, save state, validation counts, job progress and local/offline status.

Navigation preserves filters, selection and unsaved form state. Warn before discarding edits. Selecting a pile anywhere can open its complete record. Breadcrumbs show project > stage > entity. Search supports pile ID, borehole ID, sample ID, test ID and document name.

### Project overview

Show stage readiness, incomplete records, stale results, open nonconformances, overdue monitoring and pending reviews. Each count opens its filtered records. A plan view shows boreholes and piles with a visible legend. Avoid one generic green project-compliance score.

### Layout and visual language

Target 1440×900; usable at 1280×720 and 100–200% Windows scaling. Resizable panels; no fixed-position forms. Light theme first; dark theme later only after plot/export contrast verification. Use restrained navy/teal accents, readable typography and consistent spacing. Reserve red for blocking issues and amber for cautions. Add words/icons so colour is never the only signal.

Use native keyboard focus, labels, accessible names and standard shortcuts. Tables support keyboard entry, multi-row paste with preview, sort/filter, frozen ID column, column units and undo for reversible draft edits. Decimal and date parsing is explicit; ambiguous imports require resolution.

## 7. Detailed functional requirements

### F-01 Project setup and design basis

Wizard: identity/location → units and survey reference → design basis/standards → team/workflow → storage → confirmation. Required: project name/code, state/site, authority or 'not yet established', project stage, coordinate reference and vertical datum or explicit unresolved status. Absolute survey comparisons are blocked until references are compatible. Record load conventions, groundwater scenarios, durability exposure, serviceability limits and acceptance requirements.

Output: versioned project basis and readiness checklist. A new project may be saved incomplete, but dependent calculations cannot silently use missing inputs.

### F-02 Import and data collection

Wizard: choose files → choose sheet/data type → map columns → set units/datum → preview → validate → resolve duplicates → commit. Imports are transactional; invalid rows are downloadable with row number and reason. No silent row dropping. Distinguish zero, blank, not tested, refusal and below detection. Preserve source bytes and hash; imported rows link to original sheet/row and import batch.

Initial formats: CSV and XLSX with documented templates. PDFs/images are reference attachments, not automatically authoritative structured data. Scanned-document extraction is outside initial scope. Detect spreadsheet formulas/external links; do not execute macros. Export text safely to prevent spreadsheet formula injection.

### F-03 Investigation and ground model

Capture borehole coordinates, ground level/datum, dates, method, logger, samples and recovery, lithology intervals, SPT increments and equipment details, laboratory properties and groundwater observations over time. Support field-record uncertainty and sample-quality notes.

For SPT, explicitly distinguish energy ratio as fraction or percent. Compute N60 only when required corrections are provided or explicitly approved assumptions exist. Overburden methods record reference pressure, cap, validity and source. Refusal is not converted into an invented N-value. Effective stress calculations use approved unit weights and groundwater/pore-pressure scenarios; simple hydrostatic assumptions must be visible.

Correlations return estimated values with source, range, warning and confidence. Preserve measured, derived, representative, characteristic and design values as distinct records. An engineer approves the layer model; editing source data makes dependent interpretations/results stale. Cross-sections distinguish observed contacts from interpolations. Include investigation gaps and alternative ground scenarios.

Outputs: aligned borehole panels, soil sections, N/N60 profiles, stress and groundwater plots, lab tables and parameter provenance.

### F-04 Foundation design

Inputs: approved ground scenario; pile type/geometry; head/toe levels; material and stiffness; actions and combinations; method configuration; construction assumptions; limits. Release 1 explicitly supports circular bored piles and axial compression. Shallow/raft/ground-improvement options can be recorded qualitatively until their solvers exist.

Compute segment shaft and base resistance with selected, documented alpha/beta/bearing methods and applicability checks. Do not hide installation effects, caps or parameter assumptions. Separate unfactored estimates, characteristic resistance, design resistance, applied actions and SLS response. Factor location, correlation/model factors and supported combinations are explicit. Never mix allowable-load factors and limit-state factors unknowingly.

Diameter/depth comparisons use real supported ranges and display governing checks. SLS acceptance requires an implemented appropriate method or explicit unresolved status. Pile elastic shortening alone is not total settlement. Warn or block unsupported conditions such as downdrag, group action, lateral loading, rock sockets or unsuitable ground models rather than silently omitting them.

Later t-z/q-z implementation requires boundary conditions, equilibrium checks, mesh/convergence studies, solver tolerances, calibration provenance and failure handling. Structural checks and group analysis remain separate validated capabilities.

Outputs: depth-resistance envelopes, resistance breakdown, action/resistance checks, settlement curves where supported, governing-case table and calculation trace.

### F-05 Construction control

Every pile has a persistent UUID and a unique project display ID. Record planned and actual geometry, date/shift, rig, operator/contractor, encountered strata, founding decision, casing/support fluid, base cleaning, cage/cover, tremie activity, delays, concrete samples, cube results and inspections. Driven-pile records are a later method-specific form.

Concrete tickets retain delivery, discharge, rejection and return quantities. Compare net placed volume with theoretical volume; show assumptions and missing tickets. Depth-wise consumption requires synchronized concrete volume and concrete-level/depth observations. Ticket totals alone produce only total-volume comparisons. Contradictions raise issues, not automatic defect diagnoses.

Outputs: pile installation sheet, actual/design comparison, concrete reconciliation and unresolved inspection list.

### F-06 Static testing

Capture pile/test type, age, geometry, instrument calibration, reaction system, reference datum, load measurement, gauge channels, load stages, hold times, readings and environmental/site notes. Retain individual gauge readings and identify exclusions with reasons. Check time ordering, gauge disagreement, missing holds and unloading/reloading sequence.

Plot load-settlement, settlement-time by stage, residual movement and creep measures with explicit definitions. Davisson, Chin-Kondner, De Beer and diameter-based methods are separate interpreters; implement only after documented applicability and independent benchmark validation. Preserve chosen branch/regression window, residuals, units and sensitivity. Return 'criterion not reached' or 'inconclusive' where appropriate. Extrapolated capacity is labelled and never substituted silently for observed failure.

Testing procedure, interpretation and project acceptance are distinct records. Test evidence may trigger a new design revision; it cannot overwrite the original design. Acceptance rules record project-specific loading, movement and evidence requirements.

### F-07 Integrity testing — later validated release

Instrument adapters are versioned; support documented exported formats before proprietary binary formats. Preserve raw acceleration/velocity, calibration, sample rate, impact repeats, head condition and concrete age. Record processing steps: baseline correction, integration if needed, filtering, gain, wave speed and time zero. Show raw/processed overlays and reversible controls.

Flag potential impedance changes with uncertainty. Toe depth requires a defensible reflection and assumed/estimated wave speed. No toe reflection is an inconclusive length assessment, not automatic failure. Do not claim unique defect type or quantitative area reconstruction from a simple reflection ratio. Qualitative interpretations and specialist review remain explicit.

### F-08 As-built and nonconformance

Import design and surveyed coordinates with units, datum, cut-off/reference level and survey uncertainty. Display dx, dy and radial deviation. Inclination requires appropriate shaft measurements; one head coordinate is insufficient. Tolerance sets vary by pile type and project specification; no universal 75 mm/1:75 pass rule.

Distinguish tolerance exceedance from engineering acceptability. Initial Pe demand is labelled a screening check; final structural/group acceptance requires implemented analysis or attached checked calculations. Track issue → assigned reviewer → proposed disposition → evidence → authorized closure. Replacement piles and redesign link to affected pile/cap records.

### F-09 Monitoring

Record instruments, baseline, survey reference, observation time, readings, uncertainty, instrument changes and environmental context. Plot movement and differential settlement. Compare against engineer-defined alert/action thresholds; missing data is not a pass. Store response instructions and acknowledgement history. Initial release may store/import observations before advanced analysis is available.

### F-10 Reports and close-out

Report builder selects approved revisions, sections, figures and attachments. Preview before export. PDFs are primary issue deliverables; CSV/XLSX provide machine-readable tables. Editable DOCX is optional later scope.

Every engineering report includes project, standard editions, data/model/method versions, units, assumptions, warnings, unsupported checks, review status, author/checker attribution, revision, generation time and report ID/hash. Draft/preliminary/stale outputs carry a visible label. Signed external certificates remain attachments; app-generated documents are drafts until the defined review completes.

No clipped legends or unreadable tables. Repeated table headings, numbered figures, consistent scales and optional grayscale-friendly plots. Export figures as high-resolution PNG and SVG where supported. Include a data dictionary with bulk exports.

## 8. Data model and required user input

All persistent entities have UUID, project UUID, revision, creation/update timestamps and provenance. Engineering records additionally have status, source references, method/version where relevant and supersession links.

| Entity | Required or conditionally required information |
|---|---|
| Project/Basis | Identity, location, stage, authority status, standards, units, reference systems, responsibilities |
| Person/Organization | Display name, role; registration details only when needed for issue documents; contact fields optional |
| Borehole/Sample | ID, position/reference status, depth, dates, method, description, sample/test links |
| SPT | Depth, penetration increments, blow counts, refusal flags, energy and correction evidence |
| Groundwater | Instrument/observation type, depth/elevation reference, date/time, stabilization notes |
| Laboratory test | Sample, method/edition, values/units, quality flags, lab/certificate reference |
| Ground model/Parameter | Intervals, values, uncertainty, derivation, scenario and reviewer |
| Pile/Cap | Design ID, geometry, levels, material, group/cap link, design/actual coordinates |
| Action/Design run | Cases, combinations, input snapshot, basis version, solver/method version, outputs/status |
| Installation/Concrete | Pile, time, operation, observations, quantities, measurements and supporting tickets |
| Test/Instrument | Pile, method, calibrations, raw readings, interpretation and acceptance records |
| Survey/Monitoring | Datum, observation/reference points, readings, date, precision and threshold version |
| Issue/Review/Report | Scope, decision, reasons, evidence, attribution, revision and issue status |

Do not collect national identity numbers, payment data or unnecessary personal information. No telemetry by default. Optional crash sharing must be previewable and explicitly initiated, with paths, project names and attachments redacted by default. Project data stays local unless the user explicitly exports it.

## 9. Storage, saving and recovery

### Working project layout

```text
MyProject.ngfproj/                  # local directory selected through Open Project
  manifest.json                    # format/schema/app compatibility metadata
  project.sqlite                   # relational records and durable job/run state
  objects/sha256/<prefix>/<hash>    # immutable raw attachments and large datasets
  derived/<run_uuid>/              # immutable result arrays and figure data
  reports/<report_uuid>/           # issued report and manifest
  cache/                          # disposable thumbnails/plot cache
  recovery/                       # draft recovery and incomplete-operation journal
```

Users normally manage this directory through the app. Directory project format is intentional: do not pretend it is a single database file. `.ngfpack` is a separately exported ZIP-based exchange snapshot with manifest and checksums; never edit the archive in place.

- SQLite with foreign keys, transactions, migrations and WAL on supported local disks; a dedicated persistence worker serializes writes.
- Use application single-writer locking; same-project second instances offer read-only access or refusal. Read-only access must not run migrations or modify caches inside the project.
- Detect known network/cloud-sync paths where practical and warn; document undetectable cases. Do not support live project editing on SMB/network drives or actively synchronized folders. SQLite WAL requires same-host coordination.
- Raw inputs are immutable; corrections are versioned. Save database transactions immediately after validated actions. Autosave draft forms after a short debounce; show 'Draft saved', 'Saving' and 'Save failed'. Drafts do not become approved records through autosave.
- Filesystem/database consistency uses staged writes, content hashes and a recoverable operation journal; a SQLite transaction alone cannot make external file writes atomic.
- Backups use SQLite's backup API plus a consistent referenced-object manifest under a coordinated snapshot operation. Never copy only a live `.sqlite` file and ignore WAL state.
- Backup before migrations, on explicit request and at configurable intervals. Default retain 10 recent automatic backups; user backups are never automatically deleted. Default backup location is disclosed and preferably outside the active project directory. A same-disk backup is recovery convenience, not disaster recovery.
- Atomic export: stage, validate checksums and rename on success. Interrupted exports leave no apparently valid final package. Validate extraction paths, archive size and checksums before restore. Open restored projects as a new copy unless explicit replacement is authorized.
- App settings/logs under `%LOCALAPPDATA%\GeoPy.lePRO`; user projects in a chosen folder, suggested `%USERPROFILE%\Documents\GeoPy.lePRO Projects`. No project writes under the installation directory.
- App-level encryption is outside release 1. Disclose that local files are readable by accounts with filesystem access; recommend organization-managed Windows storage controls. Audit records are traceable but not tamper-proof.

## 10. Architecture and UI integration

Use a modular monolith with strict dependency boundaries. Domain models and calculation functions import neither Qt nor database code. Application use cases orchestrate validation, persistence, calculation jobs and revision propagation. Infrastructure implements storage, imports, exports and reporting behind interfaces. Qt view models/controllers expose application DTOs to widgets.

Normal flow: widget → view model → application command/query → domain/engineering service → repository/job interface → result DTO → model signal → view. Workers never mutate widgets. No formulas or SQL in UI files.

Heavy calculations run in a bounded process pool with immutable input snapshots, cancellation checks, timeouts and durable run status. Configure Windows spawn/frozen-executable support. File imports may use a thread worker; all UI updates return through Qt signals. Jobs produce staged outputs and commit only after success; cancellation/worker failure cannot create an approved partial result.

Dependency graph tracks data → ground model → design → test comparison → acceptance → report. Changing an upstream approved revision marks affected downstream results stale, preserving their historical validity context. Reports are never overwritten silently.

See the companion architecture document for source folders and ownership.

## 11. Engineering result contract

Every calculation returns: run ID; supported scope; input snapshot/hash; input/model/basis revisions; method ID/version; software/dependency versions; units; assumptions; warnings; equation references; intermediate values; outputs; convergence/quality indicators; execution status and review status.

Execution states: queued, running, succeeded, failed, cancelled. Review states: draft, submitted, checked, approved, superseded. Freshness states: current, stale. These are independent dimensions. A successful run may be unreviewed or stale. An approved historical run can remain approved for its recorded revision while being stale relative to current inputs.

Acceptance outcomes include meets configured criteria, exceeds criteria, incomplete and inconclusive. Missing evidence must never map to green/pass.

## 12. System requirements and performance targets

Proposed minimum to validate: Windows 11 x64, 4 CPU cores, 8 GB RAM, 3 GB application space plus project storage, 1280×720 display. Recommended: 16 GB RAM, SSD, 1920×1080 display. No admin rights for normal use; installer preferably supports per-user installation.

Initial benchmark dataset: 100 boreholes, 20,000 investigation/test rows, 2,000 piles, 50 static tests and 1 GB of attachments. Large attachment bytes are not eagerly loaded into memory.

Targets on documented reference hardware: cold startup ≤10 s; ordinary navigation ≤300 ms excluding loading; paginated 20,000-row table first view ≤2 s; ordinary single-pile axial run ≤2 s; visible progress for jobs exceeding 1 s; cancellation acknowledgement ≤2 s for supported jobs. These are acceptance targets, not measured claims. Publish dataset/hardware and test results before release.

Gracefully handle disk full, denied access, disconnected backup destinations, malformed input, long/Unicode paths, worker failure and unexpected shutdown. Preserve raw data and previous valid results. User error messages state what failed, what was preserved and the next action; technical traces go to local rotating logs.

## 13. Packaging, security and maintenance

Bundle the Python runtime, Qt libraries, numerical dependencies, migrations, templates and fonts. Start with a PyInstaller one-folder build wrapped in a Windows installer; a standalone application does not require one physical executable. Build and test on Windows. Installer creates shortcuts and optional project associations; uninstall preserves user projects by default.

Pin dependencies in a lockfile after compatibility testing. Review Qt and other dependency licensing; include third-party notices and required distribution material. Prepare code signing and installer signing for public distribution; never claim signing without actual certificates/signatures. No auto-update in initial release: user-initiated, verified installer upgrades with pre-migration backups. Newer incompatible projects open with a clear compatibility message, not destructive downgrade attempts.

Treat imported files as untrusted; no arbitrary code/pickle loading or Python plugins from projects. Permit only allowlisted data formats and known method IDs. Do not execute embedded templates/scripts. Do not store secrets in logs. Offline role labels are not a substitute for OS access controls.

## 14. Validation and acceptance criteria

| ID | Acceptance condition |
|---|---|
| AC-01 | Clean Windows VM without Python and without internet installs, opens, calculates, saves and exports a sample project |
| AC-02 | Failed import commits no partial batch; all rejected rows have reasons and source references |
| AC-03 | Known SPT and effective-stress benchmarks match independently checked values within predeclared tolerances |
| AC-04 | Each enabled resistance/factor combination matches an independent worked benchmark; unsupported conditions are visible |
| AC-05 | Static-test methods handle no-intersection, incomplete stages, unloading branches and unstable regression without invented capacity |
| AC-06 | Editing approved groundwater/soil data marks dependent design and report views stale |
| AC-07 | Backup during normal operation restores records and objects consistently; archive path traversal is rejected |
| AC-08 | Forced shutdown during import/calculation/save preserves previous committed state and flags interrupted work |
| AC-09 | All engineering exports show units, revisions, assumptions, review status and source/method references |
| AC-10 | Missing testing or survey evidence produces incomplete/inconclusive status, never automatic acceptance |
| AC-11 | Core navigation works by keyboard at 1280×720 and 200% scaling with usable scrolling/layout |
| AC-12 | Cancellation, disk-full and worker failures leave no successful partial result |
| AC-13 | Numerical kernels run headlessly without Qt; UI tests use application interfaces rather than duplicate formula logic |
| AC-14 | Each released method has named engineering reviewer, scope, benchmark evidence and limitations in its validation dossier |

Test layers: unit/dimensional checks; independent engineering benchmarks; property/invariant checks; repository/migration integration; UI workflow tests; report render inspection; packaging/restore/crash tests. Set numerical tolerances by quantity and method before evaluating results. Synthetic fixtures alone cannot validate a design method for production engineering.

## 15. Delivery gates

1. Architecture and interface shell: navigation, project lifecycle, settings and accessible reusable components.
2. Durable data: migrations, imports, revisions, provenance, backups and recovery.
3. Investigation: validated SPT/stress engine, approved ground models and plotted logs.
4. Bounded design: validated bored-pile axial engine and transparent calculation/report flow.
5. Construction and testing: installation evidence and independently verified static-test methods.
6. QA and close-out: survey reconciliation, issue workflow and draft completion dossier.
7. Release qualification: benchmark dossier, report inspection, packaged clean-machine tests and recovery drills.
8. Advanced capabilities: separate validation gates for each later solver/test processor.

Each gate delivers runnable software, tests, sample data and an updated limitations register. Do not implement every numerical method in one generation step.

## 16. Decisions to confirm before production release

- Initial business audience, distribution/licensing model, branding and report identity.
- Exact supported pile types and design/test methods for first production release.
- Licensed standards/editions, adopted annexes and authorized factor profiles.
- Independent engineering validators and representative Nigerian project datasets with permission to use them.
- Local review attribution versus organizational authentication/digital signing needs.
- Installer distribution, code-signing ownership, support process and retention policies.

These do not block building the shell, schema and import workflow; they do block unsupported claims of engineering compliance or release readiness.

## 17. Reference register

Public catalogues/documentation inform architecture and standards awareness; they do not replace licensed engineering clauses. Recheck status at implementation and at each project's design-basis approval.

- Qt for Python: https://doc.qt.io/qtforpython-6/
- Qt deployment: https://doc.qt.io/qtforpython-6/deployment/index.html
- PyInstaller operating modes: https://pyinstaller.org/en/stable/operating-mode.html
- SQLite WAL restrictions and backup considerations: https://sqlite.org/wal.html
- BS 5930 listing: https://knowledge.bsigroup.com/products/code-of-practice-for-ground-investigations
- BS 8004 listing: https://landingpage.bsigroup.com/LandingPage/Undated?UPI=000000000000159525
- Eurocode 7 listing: https://landingpage.bsigroup.com/LandingPage/Undated?UPI=000000000030272167
- ASTM static compression testing: https://store.astm.org/d1143_d1143m-20.html (catalogue links to later editions; select contractual edition explicitly)
- ASTM D5882 reinstatement work item: https://www.astm.org/membership-participation/technical-committees/workitems/workitem-wk93548
- COREN-hosted National Building Code presentation: https://coren.gov.ng/wp-content/uploads/simple-file-list/National-Building-Code-ARCON-Presentation.pdf
- LASBCA regulations: https://lasbca.lagosstate.gov.ng/wp-content/uploads/2021/07/REVISED-LABSCA-REGULATION-2019.pdf


## 18. Activity-level reports and downloadable outputs — mandatory requirement

This requirement applies to every module and every completed user-facing activity, including import/validation, calculations, interpretation, recording, review and reconciliation. A bulk transaction counts as one activity; individual keystrokes and navigation do not. Activities without numerical results still provide an activity summary, validation findings and evidence references. Cancelled/failed activities provide a diagnostic summary clearly distinguished from an engineering result. Reports must not imply that unsupported functionality has been implemented.

### Common user journey

1. On completion, show a result summary with Generate report, Preview and Save As actions. Save As is the desktop equivalent of Download; it opens the native Windows destination chooser.
2. Let the user choose activity scope, available format, included tables/plots/evidence and draft or reviewed revision. Explain unavailable formats. A global Reports page also lists reports by module, activity, entity, date, revision and status.
3. Generate in a background job with progress/cancellation. Preview PDF and table outputs before saving. Use a stable report ID; save generated artifacts in the project report register, then export a copy to the user-selected destination.
4. Confirm successful saving with Open file and Show in folder. A cancelled destination dialog creates no external file. Handle existing filenames, denied access, insufficient disk space and interrupted export without corrupting prior reports.
5. After upstream edits, identify reports whose source results are stale. Keep issued reports immutable; regeneration creates a new revision. Draft/incomplete/inconclusive results remain reportable with visible limitations and status.

### Minimum output formats by module

| Module/activity | Required report/output | Appropriate formats |
|---|---|---|
| Project and standards | Project basis, adopted references, readiness and activity history | PDF; XLSX/CSV for registers |
| Investigation/import | Import validation, borehole logs, laboratory/SPT/stress summaries | PDF; XLSX/CSV tables; PNG/SVG plots |
| Ground modelling | Layer/parameter schedule, groundwater scenarios, sections and approval summary | PDF; XLSX/CSV tables; PNG/SVG sections |
| Foundation design | Calculation trace, assumptions, resistance/factor breakdown, governing checks and supported settlement results | PDF; XLSX/CSV result tables; PNG/SVG figures |
| Construction | Installation activity sheet, inspection history, concrete reconciliation and missing records | PDF; XLSX/CSV registers; PNG/SVG consumption plots where supported |
| Static testing | Raw-reading register, load/time/settlement plots, interpretation and acceptance-basis summary | PDF; XLSX/CSV readings/results; PNG/SVG plots |
| Integrity testing, once implemented | Processing settings, raw/processed reflectograms, uncertainty and reviewed interpretation | PDF; CSV/XLSX signal/results tables; PNG/SVG plots |
| As-built and QA/QC | Survey deviations, configured tolerances, evidence completeness and issue/disposition records | PDF; XLSX/CSV schedules; PNG/SVG plan plots |
| Monitoring | Observation/activity summary, movement plots and threshold events | PDF; XLSX/CSV readings; PNG/SVG plots |
| Review/close-out | Review decision, changes, unresolved items and draft completion dossier | PDF; XLSX/CSV action/evidence registers; ZIP evidence bundle when requested |

PDF is the universal human-readable activity report. Structured formats supplement it where data exist. CSV exports use separate named files for multiple tables; XLSX may use named sheets. A ZIP evidence bundle includes a manifest and permitted attachments; it is not the same as a full project backup. DOCX remains optional later scope. Export only meaningful supported representations; do not manufacture plots for activities with no plot data.

Every report identifies GeoPy.lePRO, project, module/activity ID, entity IDs, input/result/basis revisions, method/configuration versions, units, author attribution, review/freshness state, warnings, evidence references and generation time. Exported figures have captions, units and revision identifiers. Default filenames follow ProjectCode_Module_Entity_Activity_Revision_Date with Windows-invalid characters removed. User-selected output options do not allow removal of mandatory provenance or warning/status labels.

No result export requires internet, a cloud account or additional payment service. Exported XLSX/CSV is a readable data deliverable, not an alternative authoritative calculation engine. Report generation uses stored snapshots and must not rerun a solver silently.

### Added acceptance criteria

- AC-15: Every completed user-facing activity exposes Generate report and Save As; non-numerical activities produce a meaningful PDF summary.
- AC-16: Each implemented module supports its applicable formats above and appears in the central report register with entity/activity links.
- AC-17: Exported values match the stored result snapshot; warnings, units and revision status survive export.
- AC-18: Preview, cancellation, overwrite handling, denied paths and interrupted exports behave consistently across modules.
- AC-19: Offline packaged Windows app generates and saves each supported report format without external runtime installation.
- AC-20: Report generation after source changes preserves old issued artifacts and clearly labels stale source revisions.
