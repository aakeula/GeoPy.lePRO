# Validation & Reviews — actual verification record

19 October 2026; GeoPy.lePRO 0.11.2.dev1. These are software and development-host
deployment checks, not independent engineering validation. No genuine reviewer,
credential, signature, accepted review or field-validation evidence was supplied.

## Implemented scope

The Validation & Reviews workspace records three independent status axes, immutable
version/build/scope-bound packages, predeclared independent expected results, actual
benchmark runs, evidence hashes, assessments, attributed review decisions, restrictions,
authority records and impact assessments. Generic draft saves cannot rewrite the
reserved validation namespace, including by changing the supplied record kind.
Other workflow ports also reject incompatible keys. Only the dedicated serialized
append writer can create validation events.

Shared ActivityRecord/report adapters provide immutable PDF dossiers, CSV/XLSX
registers, preview, native Save As and central report-register entries. Review/run
metadata has separate PDF tables so raw input arrays do not hide essential decisions.
The common detailed-history summary limit is disclosed; complete values remain in
the snapshot and structured exports. No solver runs silently during export.

Existing numerical prerequisites remain enforced. Synthetic development is retained;
non-synthetic preliminary operation requires current passing numerical evidence for
each selected method and an explicit recorded acknowledgement. Failed verification,
altered evidence, unsupported versions and numerical conditions remain blockers.
Rejected review blocks non-synthetic preliminary use. No production method or formal
standards-factor allowlist was populated.

## Automated checks

Commands use the repository virtual environment from the repository root.

| Command/check | Actual outcome |
|---|---|
| `.\.venv\Scripts\python.exe -m pytest` | 308 passed in 770.64s; `output/validation-resumed-pytest.log` |
| Final focused validation, UI, storage and architecture checks below | 38 passed in 93.30s; `output/validation-final-guard-checks.log` |
| `.\.venv\Scripts\python.exe -m ruff check .` | Passed after final source changes |
| `.\.venv\Scripts\python.exe -m pip check` | No broken requirements found |
| `.\.venv\Scripts\python.exe -m compileall -q src` | Passed; no compilation diagnostics |

The full run preceded the final reserved-key storage hardening. The final focused
run exercised that change and all validation, project-storage, UI and dependency
boundary tests; it was followed by source and frozen workflow proofs. No numerical
formulas, factors, curve parameters or solver tolerances changed in that hardening.

Final focused command:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/integration/test_validation_reviews.py tests/ui/test_validation_workspace.py tests/integration/test_projects.py tests/unit/test_boundaries.py -q
```

Coverage includes missing evidence/authority, unnamed pending reviewers, software
pass without independent review, explicit restrictions, mismatched scope/build,
changed method versions and actual runs, malformed reviewer types, fixed tolerances,
independent expected-result declarations, missing numerical factors, evidence
alteration, preliminary opt-in, immutable history, backup/restore, formula-safe XLSX,
PDF/table preview, cancellation, overwrite, denied destinations and interrupted saves.
Fictional reviewers in isolated tests are labelled TEST ONLY and are not demo evidence.

Earlier logs are retained: the first full run found two compatibility failures in
gate messaging/ordering; both were resolved. Runs interrupted at the user's pause
are not counted as successful. A later added regression assertion initially expected
the wrong error text from an already rejecting ground-model port; the corrected
test and final 38-test run passed.

## Source desktop workflow

```powershell
.\.venv\Scripts\python.exe -m geopy_lepro --validation-test output/validation-final-guard-source
```

Exit 0, proof status passed. The harness used the actual desktop workspace to create
a clearly labelled synthetic SPT validation package, run its benchmark, record a
pending reviewer with a null name, capture a dossier, preview PDF/CSV/XLSX, export
registered copies, back up, restore and inspect the restored evidence/history.
Two managed evidence files survived restore. Software verification was passed;
engineering validation remained not assessed; independent review remained pending;
reviewed-use status remained false.

The fixture's expected result was fixed by exact rational arithmetic:
`(14+16)*(80/100)/(60/100)=40 blows/0.30m`. Absolute tolerance `1e-9 blows/0.30m`,
relative tolerance zero, was recorded before running the existing SPT kernel. Actual
N60 was 40. This is independent numerical arithmetic, not field or professional
engineering acceptance. Other methods currently use attributed external run logs;
only explicit-factor SPT v1 has a built-in framework benchmark runner.

Plain `-m geopy_lepro` was also launched for a short startup smoke check. It survived
five seconds; the harness's window-close request was not acknowledged and it terminated
the process. This is not counted as manual desktop or graceful-shutdown qualification.
The source/frozen workflow harnesses and UI tests exited normally.

## Final Windows one-folder build

```powershell
.\.venv\Scripts\python.exe -m PyInstaller packaging/windows/geopy_lepro.spec --noconfirm --distpath dist/validation --workpath build/validation
.\.venv\Scripts\python.exe tools/verify_frozen_source.py dist/validation/GeoPy.lePRO/GeoPy.lePRO.exe src/geopy_lepro output/validation-final-code.json
.\dist\validation\GeoPy.lePRO\GeoPy.lePRO.exe --validation-test output/validation-final-frozen
.\dist\validation\GeoPy.lePRO\GeoPy.lePRO.exe --self-test output/validation-final-frozen-self
```

Build succeeded (`output/validation-final-guard-build.log`). All 146 archived Python
modules matched the final source. Final executable SHA-256:

`4556718c3e8ece09cfd63d188a3f0267d0761233ce227c4348b9c2618081951d`

Both packaged checks passed on the development Windows 11 host. The validation
workflow retained the same numerical result, pending review and two evidence files
after restore. The startup check exercised spawn-safe NumPy 2.3.5/SciPy 1.16.3,
Qt 6.10.2, the PDF renderer and Qt PDF preview. Its dimensionless dependency diagnostic
is labelled as such; it is not an engineering result. No old stage distribution or
Prompt 10 installer was replaced; this separate one-folder build is under
`dist/validation/GeoPy.lePRO`.

## Report inspection

The independent reader tool `tools/audit_release_exports.py` was run on source and
frozen exports using the bundled Poppler renderer. PDF provenance checks passed.
The source dossier has 16 pages; pages 1, 9 and 16 were rendered and inspected, along
with the native workspace screenshot. CSV/XLSX readers matched 1,533 nonempty snapshot
cells; XLSX contained 1,623 XML cells including structure/provenance. Final audit files
are in `output/validation-final-guard-source-audit` and
`output/validation-final-frozen-audit`. PDF page limits/excerpts are explicitly labelled;
structured exports retain full stored values. Export is not an alternative calculation
engine and never removes mandatory status/provenance.

## Remaining qualification and engineering gates

- No clean Windows/no-Python/no-internet deployment, new installer, signing,
  physical keyboard/DPI sweep or Excel-desktop qualification was performed here.
- Local registrar configuration and typed names are attribution, not authenticated
  organizational identity or digital signatures. File hashes prove byte integrity,
  not reviewer authenticity. Storage is not encrypted or administrator-tamper-proof.
- Forms currently use explicit JSON metadata; generic external benchmark logs need
  human checking against entered actuals/builds and their independent expected sources.
- No genuine engineering acceptance was created. Review requirements, unsupported
  methods and the exact method-family evidence still needed are listed in
  `docs/release/Validation_Framework_Assessment.md`.

The framework is ready to capture genuine independent evidence and support engineering
review. Existing methods remain experimental within their documented numerical scope;
formal reviewed engineering use and unsupported capabilities remain gated.
