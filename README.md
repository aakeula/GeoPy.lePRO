# GeoPy.lePRO

Version **0.11.6.dev2** — launch-screen update. Prompt 11F's **dev1** qualification
remains historical; see [current launch checks](docs/implementation/Launch_Screen.md).
Classification: **DEMONSTRATION / DEVELOPMENT**, unsigned. No independent engineering
acceptance or clean-machine qualification is claimed. Python package: `geopy_lepro`.

Offline Windows desktop application with durable projects, traceable CSV/XLSX imports,
investigation/ground models, bounded bored-pile design, construction, static testing,
as-built QA, experimental nonlinear settlement/PIT/groups/circular sections and offline
monitoring. See the [actual implementation inventory](docs/release/Readiness_Inventory.md)
for supported scope and exclusions. Earlier verification records describe their own builds.

## Run

From PowerShell at the repository root:

```powershell
.\.venv\Scripts\python.exe -m geopy_lepro
```

For installed use run the per-user Start menu shortcut. The current portable executable
is `dist/0.11.6.dev1/GeoPy.lePRO/GeoPy.lePRO.exe`; keep the entire directory together.
Packaged normal use bundles its runtime; no separate Python or internet is required by
the development-host proofs. Clean Windows without developer tools remains unqualified.

## Sample workflows

Start with an explicitly SYNTHETIC project and the module demonstration controls.
[Quick start and complete journeys](docs/release/User_Guide.md) cover import, investigation,
ground review, design, construction, static comparison, surveys/QA and restore.
[Monitoring](docs/user/Monitoring_Workflow.md), [structural sections](docs/user/Structural_Section_Workflow.md)
and the other guides in docs/user explain advanced controls and explicit inputs.

Investigation > Import offers versioned CSV/XLSX templates, also under
`src/geopy_lepro/resources/import_templates`; dataset-specific construction/testing/PIT/
monitoring import controls provide their own templates. Examples are clearly labelled;
no example engineering values are automatically inserted into real project records.

Every persisted activity uses the central Reports register: Generate, Preview, native
Save As. Available table/plot/evidence formats depend on stored activity content. Keep
warnings and provenance. Back up through the application, close it, and restore to a
new local `.ngfproj` directory. Never copy a live SQLite file alone.

## Verification and build

```powershell
.\.venv\Scripts\python.exe -m pytest -o faulthandler_timeout=120
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe tools/qualify_release.py output/new-source-qualification
.\packaging\windows\build.ps1
.\.venv\Scripts\python.exe tools/qualify_release.py output/new-frozen-qualification --executable dist/0.11.6.dev1/GeoPy.lePRO/GeoPy.lePRO.exe
```

Use a fresh output directory for each qualification. The runner checks process exits,
JSON completion, version and frozen/source identity; it cannot approve an engineering
method. See [current actual results](docs/implementation/Prompt_11F_Verification.md),
[build instructions](packaging/windows/README.md) and
[installation / clean-machine reproduction](docs/release/Windows_Qualification.md).
Generated installers, projects, logs and private evidence stay outside version control.

## Engineering and distribution gates

Numerical methods remain experimental. Non-synthetic preliminary execution requires
current passing version/build evidence and explicit acknowledgement through Validation
& Reviews. Missing numerical prerequisites, unsupported conditions and failed verification
remain blocked. Reviewed use requires genuine scope-bound evidence and authorized review;
a typed local name or file hash does not authenticate a digital signature.

Formal standard/factor profiles are not enabled. Structural EC2 edition, National Annex/
project provisions, licensed copy and independent structural reviewer remain pending;
generic section material values are explicit inputs, not verified Eurocode design values.
See [method/review register](docs/release/Engineering_Validation_Register.md),
[limitations](docs/engineering/limitations.md) and [acceptance matrix](docs/release/Acceptance_Matrix.md).
No automatic foundation certification. No application distribution license has been
selected; third-party notices do not settle Qt source/offer/relink or other obligations.
# Launch-screen update — 0.11.6.dev2

Normal desktop launch now shows the approved **Geo.pylePRO by akeula** artwork with
real startup-stage text and indeterminate progress. Run
`.\.venv\Scripts\python.exe -m geopy_lepro` from the repository root. Existing
diagnostic modes bypass the splash. See [launch verification and visual limits](docs/implementation/Launch_Screen.md).
The previous 0.11.6.dev1 release qualification below remains historical evidence;
this presentation update does not grant engineering approval.

## Assessment and improvement backlog

- [Capability audit — 21 October 2026](docs/audits/Capability_Audit_2026-10-21.md): dated assessment of
  `c434d5a387c2ec1b234be4d6e8352843d6cc595e` only, with stated evidence limits and no independent engineering approval.
- [Improvement plan](docs/roadmap/Improvement_Plan.md): maintained backlog retaining the audit's dated baseline; progress and decisions require supporting evidence.
