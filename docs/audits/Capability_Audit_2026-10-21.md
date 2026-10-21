# GeoPy.lePRO — Repository capability and release-readiness audit

Date: 21 October 2026  
Repository: [aakeula/GeoPy.lePRO](https://github.com/aakeula/GeoPy.lePRO) — private  
Reviewed ref: `c434d5a387c2ec1b234be4d6e8352843d6cc595e` on `main`  
Application version: `0.11.6.dev1`  
Audit type: read-only repository/documentation review and selected source/test inspection.

## Overall conclusion

GeoPy.lePRO contains a substantial desktop implementation, not just a specification. Its own current release classification is **DEMONSTRATION / DEVELOPMENT**. That classification is consistent with the inspected engineering registry, pending standards configuration, restricted advanced solvers and documented qualification gaps.

It is ready for structured demonstrations, reproducibility work and preparation of independent engineering review. This audit does not establish production fitness, standards compliance or engineering approval.

## Evidence boundary

Inspected the complete repository file inventory (359 files), README, dependency configuration, repository instructions, current readiness inventory, acceptance matrix, standards and validation registers, and Prompt 11F verification report. Inspected selected implementation and test files covering the engineering registry, group analysis, structural sections, nonlinear settlement, PIT, monitoring, validation/review enforcement, reporting contracts and packaging acceptance.

No full local checkout was available in this chat workspace. I did not execute the application, rerun tests, inspect the installed UI, reproduce calculations, verify local installer hashes or authenticate reviewer documents. A file's existence is not proof that its complete workflow works. Source inspection supports implementation findings; historical run claims below remain attributed to the repository record.

GitHub Actions returned zero workflow runs; the reviewed tree contained no `.github/workflows` files. GitHub Releases returned an empty list. Neither observation means the developer's local build artifacts are absent.

## Capability inventory

| Area | Evidence-supported present scope | Important restriction |
|---|---|---|
| Desktop/projects | Python/PySide6 application, local project storage, attachments, backups, restore and revision workflows have implementation and test records | No clean-machine or full operator qualification reproduced here |
| Imports | CSV/XLSX mapping, explicit units/reference metadata, validation, exclusions and transactional import workflows | No OCR/proprietary-format support; ambiguous data require resolution |
| Investigation | Explicit-factor SPT corrections, bounded sand overburden normalization and hydrostatic stress calculations | Empirical property inference disabled; unsupported groundwater models and cross-sections unavailable |
| Ground model | Layers, parameter categories, provenance, groundwater scenarios and local review states | No automatic spatial ground interpretation or authenticated engineering approval |
| Axial pile resistance | Bounded bored-pile compression methods, documented explicit parameters and action/resistance breakdowns | Formal code-profile allowlist is empty; no general pile-design certification |
| Construction | Installation/inspection records, ticket allocation and concrete reconciliation | Consumption discrepancies are not automatic defect diagnoses |
| Static tests | Channel/stage processing and supported separate interpretation methods with diagnostic outcomes | Procedure compliance, interpretation applicability and engineering acceptance remain separate |
| Nonlinear settlement | Piecewise user-supplied t-z/q-z curves, pile elasticity and monotonic single-pile compression solver | No group interaction, consolidation, cyclic, downdrag or long-term response in this solver |
| PIT | Raw-signal normalization, baseline correction, integration, filtering, amplification, repeat comparison and reflector interpretation inputs | No unique defect/geometry diagnosis, capacity assessment, high-strain or CSL implementation |
| Groups | Immediate linear elastic interaction for identical vertical piles under a rigid free-standing cap, with equilibrium/compatibility checks | No general nonlinear group settlement, layered-elasticity model, group/block resistance or cap design |
| Structural | Generic circular strain-compatibility calculations with explicit material inputs, action/reference safeguards | Formal structural pass/fail, adopted EC2 profile, pile-cap design, detailing and member-stability checks are not enabled |
| As-built/QA | Coordinate reconciliation, configured tolerance comparisons, issue/evidence workflows and draft dossier | No inclination inferred from a single head point; no automatic foundation acceptance |
| Monitoring | Baseline changes, elapsed-time rates, compatible differential observations and configured threshold events | Offline processing; no closed-app scheduler, live sensor integration or external alerts |
| Reports | Shared activity snapshots, report manifests/registration and module-specific PDF/table/figure providers | Available formats depend on stored activity content; every possible user export has not been independently inspected |
| Validation/review | Separate software, engineering and review status; version/build/scope-bound evidence and review transitions | Local attribution is not independently authenticated identity or digital signing |

## Important differences from the original plan

1. Completing Prompt 11D has not completed code-compliant pile and pile-cap design. The current structural solver is generic and the standard edition, annex/provisions, licensed-copy location and independent reviewer remain unresolved.
2. Group analysis is a bounded elastic response calculation. It does not supply the full group resistance or long-term settlement assessment described in the broader roadmap.
3. Soil-property correlations and stratigraphic cross-sections are not enabled. Imported evidence and explicit approved parameters are therefore central to the current workflow.
4. Monitoring only evaluates supported observations while processing/application execution occurs. It is not an unattended monitoring service.
5. PDF/CSV/XLSX and supported plot/evidence formats exist, but the readiness inventory reports some JSON-based setup editors and in-memory registers. Interface polish and interactive scale remain work items.
6. Original architectural proposals do not exactly describe the implementation: `pyproject.toml` uses PySide6, NumPy, SciPy, ReportLab, openpyxl, defusedxml, tzdata and Matplotlib. Pydantic, Pint, SQLAlchemy and Alembic are not declared runtime dependencies. This is an architectural reconciliation task, not by itself a defect or reason to rewrite working persistence.

## Test and packaging evidence

The committed Prompt 11F verification record reports:

- Final full source test suite: **409 passed**.
- Ten successful frozen application journeys on the development host.
- Representative audits of 17 PDFs and 66,368 nonempty exported table-cell comparisons.
- Local installer, reinstall and uninstall checks, preserving synthetic user files.
- A development installer and portable archive, kept outside Git.

These are recorded developer results, **not runs reproduced by this audit**. Generated detailed evidence is ignored by Git and was not available to verify here. The report lists artifact paths and hashes, but that does not prove the artifacts exist on the current machine or match the current repository commit without reproduction.

The same record explicitly leaves these open:

- Clean supported Windows without Python/internet.
- Cross-version installer upgrade qualification on a clean machine.
- Physical/manual accessibility, Windows DPI and native-dialog acceptance.
- Full interactive workload/performance targets.
- Physical power-loss/device-failure qualification beyond injected failures.
- Long directory paths: a documented failure at 283 characters.
- Authenticode signing and unresolved distribution/licensing obligations.

## Engineering approval status

`engineering/registry.py` exposes an empty production capability allowlist and empty accepted code profiles. Experimental numerical methods exist separately. The application validation service checks current benchmark evidence, exact version/build scope and review records; its tests explicitly verify that passing software tests do not imply independent approval.

This is an important safeguard. Do not remove it to make the interface appear complete. Instead supply genuine method-specific evidence and retain explicit scope limitations.

Review workflow correctness does not authenticate the claimed reviewer or prove the underlying evidence is scientifically adequate. External identity checking, actual document review and professional accountability remain necessary.

## Companion improvement plan

The actionable backlog is maintained separately in the [improvement plan](../roadmap/Improvement_Plan.md). This audit preserves the findings and evidence limits for the reviewed commit. Splitting the documents does not constitute a new repository inspection or test run.

## Recommended first release scope

Use **GeoPy.lePRO Development Preview** for the current package. Present supported record management, imports, construction evidence, QA workflows and reporting, with experimental calculations clearly labelled. Any use of project records still requires appropriate access controls, backups and operator checks.

Select a small engineering scope for the first independently reviewed release rather than trying to approve every advanced module together. A possible starting scope is explicit-factor SPT, simple hydrostatic stress and bounded single-pile resistance, subject to the appointed reviewer's agreement and available evidence.

Do not describe the entire product as production-approved because one method becomes accepted. Publish a method-by-method capability and validation matrix.

## Source links

All links below are pinned to the audited commit; access requires repository permission.

- [README and product classification](https://github.com/aakeula/GeoPy.lePRO/blob/c434d5a387c2ec1b234be4d6e8352843d6cc595e/README.md)
- [Readiness inventory](https://github.com/aakeula/GeoPy.lePRO/blob/c434d5a387c2ec1b234be4d6e8352843d6cc595e/docs/release/Readiness_Inventory.md)
- [Acceptance matrix](https://github.com/aakeula/GeoPy.lePRO/blob/c434d5a387c2ec1b234be4d6e8352843d6cc595e/docs/release/Acceptance_Matrix.md)
- [Recorded Prompt 11F results](https://github.com/aakeula/GeoPy.lePRO/blob/c434d5a387c2ec1b234be4d6e8352843d6cc595e/docs/implementation/Prompt_11F_Verification.md)
- [Standards configuration register](https://github.com/aakeula/GeoPy.lePRO/blob/c434d5a387c2ec1b234be4d6e8352843d6cc595e/docs/release/Standards_Configuration_Register.md)
- [Engineering registry](https://github.com/aakeula/GeoPy.lePRO/blob/c434d5a387c2ec1b234be4d6e8352843d6cc595e/src/geopy_lepro/engineering/registry.py)
- [Validation service](https://github.com/aakeula/GeoPy.lePRO/blob/c434d5a387c2ec1b234be4d6e8352843d6cc595e/src/geopy_lepro/application/validation/service.py)
- [Group solver](https://github.com/aakeula/GeoPy.lePRO/blob/c434d5a387c2ec1b234be4d6e8352843d6cc595e/src/geopy_lepro/engineering/foundationdesign_py/groups.py)
- [Structural section solver](https://github.com/aakeula/GeoPy.lePRO/blob/c434d5a387c2ec1b234be4d6e8352843d6cc595e/src/geopy_lepro/engineering/foundationdesign_py/structural/sections.py)

No remote repository files were changed by this audit.
