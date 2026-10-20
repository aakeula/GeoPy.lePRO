# Prompt 5 verification - 18 October 2026

Version: 0.5.0.dev1. Repository virtual environment: CPython 3.12 on the development
Windows host. PRD, architecture, build prompts and standing reporting amendment
were read before implementation. Only Prompt 5 was added; no foundation solver.

## Gate and supported scope

A named independent engineering reviewer and acceptance evidence are **PENDING**.
The user said they will provide them. No identity or acceptance was invented.
Production capability allowlist stays empty. Application services reject live
project SPT/stress execution; the interface enables synthetic execution only.
Local attributed model review is distinct from engineering method acceptance.

Supported synthetic methods are explicit-factor N60, explicitly bounded sand
square-root overburden normalization, and 1D piecewise self-weight total/pore/
effective stress for one hydrostatic table. Method sources, equations, units,
assumptions, applicability and predeclared tolerances are in
`docs/engineering/methods/Investigation_v1.md` and the benchmark ledger.
Empirical soil-property registry entries remain unavailable because verified
implementation/applicability/reviewer evidence is incomplete.

## Entry verification

Actual command:

```powershell
.\.venv\Scripts\python.exe -m pytest -q tests/integration/test_imports.py tests/ui/test_import_wizard.py
```

23 passed in 69.61 s. This exercised Prompt 4 imports, validation/completion
reports, source evidence, duplicate/correction handling and persistence, including
reopening and backup/restore. No blocking Prompt 4 failure was found.

## Numerical and software verification

The ledger preceded kernel implementation. Published expected values come from
FHWA GEC6's N=30, ER=80% example (N60=40) and FHWA NHI-06-088 Example 2-1
(20 ft: total=2200 psf, pore=624 psf, effective=1576 psf). Equipment factors of one
and increment decompositions in software fixtures are explicitly synthetic.
Synthetic independent arithmetic checks include N60=39.6 with specified factors,
CN=1.7/(N1)60=68 for explicitly chosen bounds/cap, and layered stress at 5 m of
101/40/61 kPa. No synthetic limit is presented as a standard recommendation.

Predeclared absolute tolerances: 1e-9 for N/factor outputs, 1e-8 kPa for stress,
1e-10 m for geometry/reference consistency. These software comparisons do not
establish independent engineering acceptance. The named reviewer gate is unfulfilled.

Commands exercised during implementation:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m ruff format --check src tests tools
.\.venv\Scripts\python.exe -m compileall -q -x node_modules src tests tools
.\.venv\Scripts\python.exe -m pip check
```

Full regression: 124 passed in 154.64 s before the last fixture-evidence/type
annotation cleanup; focused investigation checks then passed 34 tests. The final
repeat is recorded below. Ruff passed; format check reported 76 files formatted;
compileall passed; pip check reported no broken requirements.

Coverage includes energy percent/fraction equivalence and conflicting raw energy,
missing factors, zero/missing/refusal distinctions in imports, incomplete drives,
normalization bounds and test-specific effective stress, unit conversion, water at
surface/boundaries/below profile, overlaps/gaps, unsupported water conditions and
references, headless import boundaries, missing evidence links, review transitions,
immutable old results, source/model/water revision propagation, explicit
recalculation, cancellation and transaction fault rollback. Investigation and
model/review activities generate real reports; issued snapshots match captured
inputs. CSV/XLSX reuse literal-cell formula-injection protection. Report destination
cancellation, replacement, synthetic denied/interrupted replace and preservation
of previous bytes are exercised for PDF/XLSX/PNG/SVG in both implemented modules.
Shared reporting tests cover interrupted rendering and registry integrity.

An initial assertion expected refusal to sort after tests when sorting by test ID;
SPT profiles were corrected to sort by depth. A new save-safety test initially
requested a plot from a water review with no layer data; explicit unsupported
behavior was correct and the test was corrected to choose a layer-model review.
No failed check was called successful.

## Native desktop observation

```powershell
.\.venv\Scripts\python.exe -m geopy_lepro --investigation-test output/prompt5-final-source-proof
```

Passed, source version 0.5.0.dev1. Native widgets and shared storage worker drove
synthetic source imports, model and water submission/check/approval, SPT profile
including refusal, successful stress, five report formats, PDF/table/PNG/SVG
previews, borehole log, reopening and backup restore. Ten-page PDF rendered through
Qt PDF. Ground-model and investigation screenshots at 1440x900 and investigation
at 1280x720 were inspected. Compact controls were fixed with scrolling. PDF first
page and stress plot were visually inspected; transparent proof screenshots were
composited on white. This is automated desktop observation, not a manual field
engineer usability session. The final post-cleanup source proof is recorded below.

Normal `-m geopy_lepro` was also launched with Start-Process as a bounded smoke
check, remained running after three seconds without stderr, and that specific
smoke process was stopped. This does not substitute for the native workflow proof.

## Packaging and qualification

Matplotlib 3.10.8 and exact transitive dependencies were pinned, editable project
metadata updated, and `tools/collect_third_party_notices.py` completed with a
license manifest. Agg rendering is bundled; no Matplotlib GUI backend is used.
PyInstaller one-folder builds completed on this development host. Final build and
frozen proof outcomes are recorded below when collected.

Clean Windows machine: **NOT PERFORMED**. Manual native chooser use, Windows
scaling/device matrix, deployment on a host without developer dependencies and
public distribution/license qualification remain unperformed. Automated UI tests
inject chooser destinations and test cancel/error paths; they are not those
manual qualifications.

## Remaining requirements and Prompt 6

The workflow and pure services provide a basis for Prompt 6 implementation.
Production engineering use and method enablement remain blocked on the promised
named reviewer and independent acceptance evidence. Prompt 6 requires its own
method, factor configuration and independent validation gate before enabling a
pile solver. No pile-capacity or settlement code was added. All limitations,
including hydrostatic scope, unavailable correlations/cross-sections, local review
attribution, PDF detail limits and metre-only layer plots, are in the user guide.

## Final source checks and frozen omission found

Final full regression after the workflow/fixture/type changes:
`python -m pytest -q > output/prompt5-pytest.log 2>&1`:
**124 passed in 141.34 s**. Ruff, format, compileall and pip dependency checks passed.
`--investigation-test output/prompt5-qualified-source`: **passed**, eleven-page
PDF, all five formats/previews, 101/40/61 kPa at 5 m, refusal retained, reopening
and backup/restore passed after linking the synthetic parameter to actual imported
sample/laboratory fixture evidence.

The first final frozen investigation attempt stalled after producing PNG because
the SVG renderer was absent from the frozen PYZ. Agg-only backend collection does
not include the dynamically requested SVG writer. The development-host process
was terminated, not counted as passed. A build-only pass was not accepted as
functional qualification. Added backend_svg explicitly and configured Agg plus
SVG (both file renderers). The proof now reports worker failures without a hidden
modal warning and uses a repeating preview closer to avoid timer races. No
engineering result or report was fabricated by this failure. Final corrected
frozen results follow below.

## Corrected final qualification - completed

Final command `python -m PyInstaller packaging/windows/geopy_lepro.spec --noconfirm`
completed successfully; log: `output/prompt5-svg-qualified-build.log`. Verified
selected backends `Agg` and `SVG`, and `backend_svg` in the frozen PYZ inventory.
The pre-existing optional `scipy.special._cdflib` hidden-import warning remains;
exercised numerical APIs passed. This is not a claim about every SciPy function.

Final executable SHA-256:
`7ce6dd28a739e2c04247be046bff07f92a57a1abed64729e2815c352fef73354`.
Keep its entire `dist/GeoPy.lePRO` directory, including libraries and notices.

With PATH restricted to Windows System32 and PYTHONPATH/QT_PLUGIN_PATH cleared,
Start-Process -WindowStyle Hidden -Wait was used for these final executable modes:

- `--investigation-test output/p5-frozen-investigation`: **exit 0 / passed**.
  Actual native workflow, raw/refusal and corrected SPT, hydrostatic stresses,
  eleven-page Qt PDF preview, registered/exported PDF/CSV/XLSX/PNG/SVG and SVG
  preview, observed screenshots, borehole log, reopening and backup restore.
- `--import-test output/p5-frozen-import`: **exit 0 / passed**. Prompt 4 XLSX
  wizard regression, PDF/CSV/XLSX registered supplements, three-page Qt PDF,
  reopening and backup restore.
- `--self-test output/p5-frozen-self`: **exit 0 / passed**. Spawned NumPy/SciPy
  numerical diagnostic, Qt event loop, ReportLab PDF, registry/export and Qt PDF
  preview. This remains a deployment diagnostic, not an engineering calculation.

Final harness source proof `--investigation-test output/prompt5-final-harness-source`
also passed after the diagnostic/preview-timer improvement. Final lint, format,
compileall and dependency checks passed. The final 1280x720 frozen desktop capture
was inspected. No automated blocking failure remains. These are development-host
source/frozen observations; **clean-machine qualification remains unperformed**.
The independent engineering review/acceptance gate remains **PENDING**.

Launch: `.\.venv\Scripts\python.exe -m geopy_lepro`, or
`dist/GeoPy.lePRO/GeoPy.lePRO.exe`. Follow `docs/user/Investigation_Workflow.md` for
the complete synthetic journey, references, expected values and limitations.
Prompt 6 implementation can begin on this basis, with its separate method/code
factor/engineering acceptance gates. No live engineering method is enabled here.
