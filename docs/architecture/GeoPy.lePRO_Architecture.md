# GeoPy.lePRO — Combined software architecture

Companion to GeoPy.lePRO_PRD.md. Target structure; create folders as their features are implemented. Use a modular monolith with pure numerical kernels, application workflows, storage adapters and a native desktop interface.

## Technology decisions

Python + PySide6/Qt Widgets; NumPy/SciPy for calculations; Pydantic at data boundaries; Pint for unit validation; SQLAlchemy/Alembic with SQLite; pandas/openpyxl for interchange; Matplotlib for interactive and exported figures. Select a PDF renderer through an early Windows packaging spike. Pin compatible versions after testing. No local web server, cloud account or separately installed Python is required.

## Repository architecture

```text
GeoPy.lePRO/
├── pyproject.toml
├── <dependency lockfile>
├── README.md
├── AGENTS.md
├── LICENSE
├── THIRD_PARTY_NOTICES.md
├── docs/
│   ├── product/                    # PRD, scope, journeys, acceptance matrix
│   ├── architecture/               # decisions, dependencies, storage format
│   ├── engineering/
│   │   ├── methods/                # equations, applicability, units, references
│   │   ├── validation/             # independent benchmarks and review evidence
│   │   └── limitations.md
│   ├── data_dictionary/
│   └── user_guide/
├── src/geopy_lepro/
│   ├── __init__.py
│   ├── __main__.py                  # safe startup, freeze_support
│   ├── bootstrap.py                 # composition root wires services/adapters/UI
│   ├── domain/                      # no Qt, database or filesystem dependencies
│   │   ├── common/                  # IDs, quantities, provenance, revision/status
│   │   ├── projects/                # identity, basis, review policy
│   │   ├── standards/               # edition/profile/applicability models
│   │   ├── investigation/           # boreholes, samples, field/lab observations
│   │   ├── ground_model/            # layers, scenarios, parameter classes
│   │   ├── foundations/             # piles, caps/groups, actions/cases
│   │   ├── construction/            # operations, tickets, inspections
│   │   ├── testing/                 # stages, readings, interpretations
│   │   ├── quality/                 # surveys, tolerances, dispositions
│   │   └── monitoring/              # instruments, baselines, thresholds
│   ├── engineering/                 # headlessly testable numerical kernels
│   │   ├── registry.py              # explicit allowlist of supported method versions
│   │   ├── contracts.py             # inputs/results/diagnostics
│   │   ├── geoprobe_py/
│   │   │   ├── spt.py
│   │   │   ├── stress_profiles.py
│   │   │   ├── correlations.py
│   │   │   └── parameter_derivation.py
│   │   ├── foundationdesign_py/
│   │   │   ├── geometry.py
│   │   │   ├── shaft_resistance.py
│   │   │   ├── base_resistance.py
│   │   │   ├── axial_capacity.py
│   │   │   ├── design_combinations.py
│   │   │   ├── settlement/          # later validated t-z/q-z/consolidation
│   │   │   ├── groups/              # later
│   │   │   └── structural/          # later P-M and pile-cap capabilities
│   │   ├── pilebuild_py/
│   │   │   └── concrete_reconciliation.py
│   │   ├── piletest_py/
│   │   │   ├── static/              # stages and separate interpreters
│   │   │   └── integrity/           # later signals/processing/interpretations
│   │   ├── pileqaqc_py/
│   │   │   ├── survey_deviations.py
│   │   │   ├── tolerance_checks.py
│   │   │   └── eccentricity_screening.py
│   │   └── geomonitor_py/
│   │       └── movements.py
│   ├── application/                 # orchestrates workflows through interfaces
│   │   ├── ports/                   # repositories, blobs, jobs, reports, clock
│   │   ├── dto/                     # typed UI-facing requests/responses
│   │   ├── projects/
│   │   ├── imports/                 # mapping, preview, transactional commit
│   │   ├── investigation/
│   │   ├── ground_models/
│   │   ├── designs/
│   │   ├── construction/
│   │   ├── tests/
│   │   ├── quality/
│   │   ├── monitoring/
│   │   ├── reviews/                 # allowed transitions and attribution
│   │   ├── jobs/                    # snapshots, cancellation, run lifecycle
│   │   ├── revisions/               # dependency graph and staleness
│   │   └── reports/                 # issue manifests/revision selection
│   ├── infrastructure/              # implements application ports
│   │   ├── persistence/
│   │   │   ├── database.py
│   │   │   ├── orm/
│   │   │   ├── repositories/
│   │   │   ├── unit_of_work.py
│   │   │   └── migrations/
│   │   ├── storage/                 # blobs, manifests, staged writes, recovery
│   │   ├── backups/                 # consistent snapshots, safe restore
│   │   ├── importers/               # csv/xlsx/instrument adapters
│   │   ├── exporters/               # tabular exports and project packages
│   │   ├── workers/                 # spawn-safe bounded process execution
│   │   ├── reporting/               # PDF renderer and template adapters
│   │   ├── platform/                # Windows paths/locks
│   │   └── diagnostics/             # redacted logs/support bundles
│   ├── presentation/
│   │   ├── desktop/
│   │   │   ├── app.py
│   │   │   ├── shell/               # menus, sidebar, inspector, status bar
│   │   │   ├── navigation/          # routes/selection context
│   │   │   ├── pages/
│   │   │   │   ├── start/
│   │   │   │   ├── overview/
│   │   │   │   ├── project_basis/
│   │   │   │   ├── investigation/
│   │   │   │   ├── ground_model/
│   │   │   │   ├── design/
│   │   │   │   ├── construction/
│   │   │   │   ├── testing/
│   │   │   │   ├── quality/
│   │   │   │   ├── monitoring/
│   │   │   │   ├── reports/
│   │   │   │   └── audit_files/
│   │   │   ├── viewmodels/          # bindings; no formulas/SQL
│   │   │   ├── tablemodels/         # paginated Qt table models
│   │   │   ├── components/          # quantity fields, errors, status badges
│   │   │   ├── dialogs/             # import/review/backup/export
│   │   │   ├── plots/               # interactive plot adapters
│   │   │   └── theme/               # tokens/styles/accessibility
│   │   └── figures/                 # shared UI-independent figure specs
│   └── resources/
│       ├── icons/
│       ├── templates/
│       ├── import_schemas/
│       └── method_profiles/         # reviewed profiles with references
├── tests/
│   ├── unit/
│   ├── engineering_benchmarks/
│   ├── integration/
│   ├── ui/
│   ├── reports/
│   ├── packaging/
│   └── fixtures/
├── examples/
│   ├── synthetic_coastal_site/
│   └── import_templates/
├── tools/
├── packaging/windows/               # bundle spec, installer, metadata
└── .github/workflows/               # optional hosted CI, Windows builds
```

## Integration mapping

| Screen | Application operation | Logic | Stored evidence |
|---|---|---|---|
| Project & Standards | ApproveDesignBasis | profile validation | basis/profile revisions |
| Import wizard | PreviewImport / CommitImport | format/domain validation | source hash/mapping/row lineage |
| Investigation | CalculateSPT / CalculateStress | geoprobe_py | snapshots/diagnostics |
| Ground Model | ApproveGroundModel | parameter validation | layers/provenance/review |
| Foundation Design | RunAxialDesign | foundationdesign_py | immutable run/factor breakdown |
| Construction | ReconcileConcrete | pilebuild_py | events/tickets/assumptions |
| Testing | InterpretStaticTest | piletest_py | raw channels/interpretation |
| As-built & QA | CompareSurvey / ResolveIssue | pileqaqc_py | references/tolerance/disposition |
| Monitoring | EvaluateObservations | geomonitor_py | baseline/threshold versions |
| Reports | BuildDraft / IssueReport | report adapter | manifest/artifact hash |

## Calculation request lifecycle

1. Widget passes typed input to its view model.
2. Application validates units, completeness, approved revisions and method applicability.
3. Application stores a queued run with immutable input snapshot and dependencies.
4. Worker receives serializable input and an allowlisted method ID; no Qt object or database session crosses the process boundary.
5. Pure kernel returns values, warnings, intermediate results and diagnostics.
6. Application stages files and commits results only after successful completion; cancellation/failure has a separate status.
7. Qt signals refresh tables/plots from DTOs. Workers never modify widgets.
8. Upstream edits mark dependent results stale. Reports use recorded snapshots rather than current mutable forms.

## Implementation rules

- Formula implementation has one owner in engineering; neither UI nor reporting repeats equations.
- Persist exact method/configuration versions. Historical reports never load current factors silently.
- Use optimistic revision checks to prevent stale form overwrites.
- Serialize writes through a persistence worker; heavy numerics use bounded processes.
- Treat filesystem/database consistency as a recovery workflow, not one SQLite transaction.
- Capability metadata controls which pile types, ground conditions and loads a method supports.
- Internal packages are sufficient initially; publishing seven separate packages adds no release-1 value.
- Validate each advanced solver independently before exposing it as a reviewed engineering capability.

## Activity reporting architecture — required across all modules

Use one shared reporting pipeline rather than separate PDF logic in each screen.

```text
application/reports/
  activity_reports.py       # GenerateActivityReport / ListActivityReports / ExportReport
  contracts.py              # ActivityReportRequest, ReportManifest, artifact descriptors
  providers/                # module-specific snapshot-to-report-content adapters
infrastructure/reporting/
  renderers/                # PDF, XLSX, CSV, PNG/SVG, optional evidence ZIP
  templates/                # common header/provenance + module-specific sections
  artifact_registry.py      # artifact hashes, activity links, revisions/status
presentation/desktop/
  components/report_actions.py
  dialogs/report_options.py
  dialogs/report_preview.py
  pages/reports/             # searchable activity report register
```

Each completed activity stores an ActivityRecord containing module, activity type, entity IDs, source/result revisions, completion state and evidence links. A report provider turns its immutable snapshot into sections, tables, figures and diagnostics. Shared renderers generate artifacts; export copies registered artifacts atomically through the native Save As flow. Common actions are integrated into every activity result view, including validation, record-entry and review activities. Domain and engineering kernels do not import renderers or Qt. Reports from incomplete/failed work disclose limitations; they never invent engineering results.

Include report actions and provider integration in every feature milestone. The final reporting milestone consolidates and qualifies the pipeline; it is not the first time users can export module outputs. Test snapshot consistency, required provenance, format validity, cancellation and export failures across all providers.
