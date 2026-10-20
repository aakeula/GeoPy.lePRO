# Prompt11C verification and release assessment

Version0.11.3.dev1,19 October2026. EXPERIMENTAL. This record distinguishes numerical
software evidence from engineering validation. No genuine independent reviewer,
signed decision or representative bored-pile group validation dataset has been supplied.

## Dependency/blocker inspection

Reviewed PRD, architecture, build prompts, actual AGENTS.md,11A specification/verification,
prior release assessment and the independent-review framework. The existing11A kernel,
service, worker and immutable persistence remain separate. Initial repository-venv
`python -m pytest tests/unit/test_settlement.py tests/integration/test_settlement_workflows.py -q`:
**16 passed in66.82s**. PIT completion is not a dependency.

The framework had no group method ID/package, equations, benchmark expectations,
actual runs or review. No group-interaction solver existed; independent single-pile
curves could not establish pile-soil-pile interaction. This stage adds its own bounded
method and package records, not an inherited approval. Genuine engineering review,
representative external bored-pile evidence and parameter applicability remain gates.

## Delivered scope

`elastic-group-interaction/1`: immediate linear elastic interaction-factor superposition,
3–25 identical vertical circular bored piles, homogeneous isotropic halfspace and
free-standing rigid cap; explicit static force/moments and load-point eccentricity.
Dense head-flexibility/cap solution, scaled coordinates, matrix/rank/conditioning and
global force/moment/compatibility checks; independent baseline and explicit sensitivity
variants. No interaction coefficient is inferred from spacing; k already includes EA.
No ultimate resistance, group/block mechanism, structural cap/pile or long-term settlement
acceptance is implemented. Overall assessment remains incomplete. No coefficient/standard
adoption or engineering approval is fabricated. The pure kernel has no Qt/DB/filesystem code.

Method specification and predeclared tolerances preceded the kernel. Public author-hosted
1968 Poulos paper and Australian Geomechanics-hosted1971 Poulos/Mattes paper were read;
1971 AppendixC page28 was visually checked. Only selected numerical comparator data/
citations are stored; no copyrighted standards text is redistributed. AppendixC is a
driven-pile/final-settlement mechanics comparator, not physical validation of this scope.

Immutable setup/job/review submission activities include source/design UUID revisions,
ground/water snapshots, coordinate/EA/factor evidence, method/build/status and diagnostics.
Managed attachments, backup/restore, stale propagation and explicit recalculation reuse
the existing project ports. One bounded spawn worker per group job,1–5 variants,120s
timeout, progress/cancel; no partial successful output on failed/cancelled/interrupted jobs.
Group setup, analysis/baseline comparison and review submissions have registered PDF
summaries, preview/native Save As and CSV/XLSX/PNG/SVG/ZIP through shared adapters.
Pending method review remains unnamed; software verification never promotes approval.

## Actual evidence

Initial pure numerical tests:14 passed in0.33s. Initial group integration checks:
5 passed in53.74s, covering spawned calculations, all formats, snapshots/evidence,
backup/restore, staleness, cancellation/failure, interrupted recovery and save rollback.
Framework registration check after correcting its required no-adopted-standard declaration:
1 passed in16.95s. Initial native source proof `--group-test output/p11c-source-draft2`
passed editor,3 charts, report preview/export, pending numerical-validation dossier,
review submission, close/reopen and backup/restore. These are development evidence;
final checks and artifact hashes are recorded below after completion.

Fixed expected square result0.016m,100kN/member and baseline eccentric theta_x0.001rad.
Published rounded expectations:0.042164m, corner57.4kN,middle35.2kN in explicitly
normalized source force units. Actual mechanics comparator0.04219687058823529m,
57.35294117647059kN and35.29411764705883kN; predeclared tolerances0.0001m/.2kN.
Printed coefficient rounding is disclosed. These values do not constitute field calibration
or engineering acceptance. Full response/actual units/tolerances/source are managed evidence.

## Remaining engineering/release gates

Independent source/equation/applicability review; coefficient and isolated stiffness
validity/uncertainty and numerical convergence evidence; representative externally
checked bored-pile groups including eccentric cases; genuine named qualified independent
reviewer, relationship/conflict declarations, dated signed evidence/restrictions and
authorized version/build/scope decision. Synthetic fixtures cannot satisfy physical
validation requirements. No group approval is inherited from11A. Resistance and
structural checks remain missing even if this bounded response method is later reviewed.

Clean Windows without Python/network, manual keyboard/high-DPI/physical dialog checks,
authenticated organizational signing, installer/signing and distribution-license acceptance
remain separate unperformed/unresolved qualifications. Prior installers/bundles are preserved.
The feature is ready for engineering review only after final software checks below;
not ready for engineering design acceptance or an expanded group/lateral/structural scope.

## Final recorded checks and deliverable

- Full repository venv `python -m pytest -q`: **330 passed in1108.02s**.
  Log `output/p11c-full-pytest.log`. This broad run preceded the final sensitivity
  input-table addition. The follow-up focused suite covered numerical/boundary,
  persistence/report/revision and native desktop checks: **25 passed in92.10s**,
  `output/p11c-complete-focused.log`. A final explicit evidence-port declaration has
  no numerical/runtime workflow change; final source and frozen proofs below include it.
- Repository-venv `python -m ruff check .`, `python -m pip check` and
  `python -m compileall -q src`: passed. No numerical dependencies were added.
- Final source `python -m geopy_lepro --group-test output/p11c-source-release`: exit0.
  Complete native editor,3 charts, cap/member tables, two variants/baselines, fixed
  benchmark package/runs/pending unnamed review, reports/preview/export, review
  submission, closing/reopening and evidence-preserving backup/restore passed.
- Final serial PyInstaller directory build: passed,
  `output/p11c-build-release-final.log`; `dist/p11c/GeoPy.lePRO/GeoPy.lePRO.exe`.
  Intermediate builds were interrupted while correcting clipped figure/native labels,
  completing variant parameter tables and finalizing the typed evidence port. Only
  the final serial build is the release candidate recorded here.
- `tools/verify_frozen_source.py`: **156 archived modules match final source**,
  `output/p11c-release-code.json`. Executable SHA256:
  `50c181349669701335d26123971d12a53ebb7b08756c6d5f7b819b48c7c0b443`.
- That executable `--group-test output/p11c-frozen-release`,
  `--settlement-test output/p11c-frozen-release-single-pile` and
  `--self-test output/p11c-frozen-release-self`: all exited0. Source/frozen group
  response dictionaries and benchmark actuals are identical after ignoring member
  UUIDs; `output/p11c-final-evidence.log` records comparison and binary hash.
  Frozen11A regression includes6 charts, all formats/preview and reopen/restore.
- Frozen smoke: Qt6.10.2, NumPy2.3.5, SciPy1.16.3, ReportLab PDF/Qt preview and
  Qt-free spawned numerical diagnostic passed. It is dimensionless deployment
  evidence, not an engineering result. Development host: Windows11 build22621.
- Final source/frozen independent PDF/CSV/OOXML readers passed. Each final analysis
  PDF has48 pages including provenance/detail; pages1,25,48 and plot/native plan
  images were visually inspected by the assistant. Spreadsheet3535 nonempty stored
  data cells matched CSV,3605 OOXML cells; no executable formulas. Source/frozen
  audit folders: `output/p11c-source-release-audit`, `output/p11c-frozen-release-audit`.
  Full variant parameter/provenance tables are now included. Long PDF tables have
  explicit excerpt notices; complete cells remain available in CSV/XLSX/snapshots.
- Final synthetic max force/moment residual2.842170943040401e-14 (respective kN/kNm)
  and compatibility error6.938893903907228e-18m are within the predeclared tolerances.
  Software verification passed; engineering validation **not assessed**; independent
  review **pending**, reviewer unnamed, reviewed use false. No approval was seeded.

Launch the source with `.\.venv\Scripts\python.exe -m geopy_lepro` or keep the whole
`dist/p11c/GeoPy.lePRO` directory and launch its executable. See
`docs/user/Pile_Group_Workflow.md` for the full interface journey and evidence needed.
The package's `Deliverables/Prompt11C` contains the guides/specification, public
benchmark fixture, a labelled synthetic restorable project and qualification record.
Earlier installers remain unchanged. Clean-machine/manual physical UI/Excel-desktop
and signed-distribution qualification have not been performed. Numerical software
verification is complete for this stage; engineering validation/review remain pending.
Ready for engineering review and separately gated next-stage development, not approved
group design or a claim that omitted resistance/structural/long-term checks have passed.
