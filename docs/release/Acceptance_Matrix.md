# PRD acceptance matrix — 0.10.0.dev1

Qualification scope: development-host synthetic demonstration. PASS software checks
never imply independent engineering acceptance. See implementation/Prompt_10_Verification.md
and output/p10-* for actual commands, outcomes and file evidence. Pending/unperformed
items are release gates, not acceptance passes.

| PRD | Status | Evidence and practical limit |
|---|---|---|
| AC-01 clean Windows offline/no Python | UNPERFORMED | No clean VM available; local frozen/installed tests cannot qualify it |
| AC-02 atomic import/rejections | SOFTWARE TESTED | tests/integration/test_imports.py and quality/static workflows; original file/row/reasons retained |
| AC-03 SPT/stress benchmarks | PARTIAL | tests/engineering_benchmarks/test_investigation.py; predeclared arithmetic, named engineering acceptance pending |
| AC-04 resistance/factor combinations | PARTIAL | test_axial_piles.py; synthetic explicit profiles only; formal code allowlist empty |
| AC-05 static interpretation edge cases | SOFTWARE TESTED | test_static_tests.py; missing/intersection/regression diagnostics, no automatic capacity |
| AC-06 revision propagation | SOFTWARE TESTED | investigation/pile/static/quality integration tests; immutable issued snapshots preserved |
| AC-07 consistent backup/traversal | SOFTWARE TESTED | test_projects.py plus same-project release journey restore; remote destinations unsupported |
| AC-08 forced shutdown preservation | PARTIAL | injected faults/interrupted-job recovery tests; OS power-loss qualification unperformed |
| AC-09 provenance in engineering exports | PARTIAL | snapshot tests, independent readers and sampled PDF visual audit; all-page production document qualification outstanding |
| AC-10 missing evidence never acceptance | SOFTWARE TESTED | test_quality_workflows.py; unified dossier remains incomplete/open issue |
| AC-11 keyboard/1280/200% | PARTIAL | native layouts/UI automation; physical Windows high-DPI/accessibility/manual keyboard acceptance outstanding |
| AC-12 cancellation/disk/worker failure | PARTIAL | fault injection/atomic staging tests; actual disk exhaustion/disconnected-device/power loss unperformed |
| AC-13 pure numerical kernels | SOFTWARE TESTED | tests/unit/test_boundaries.py; spawned frozen worker proof checks Qt not imported |
| AC-14 independent reviewer dossiers | BLOCKED | no named independent reviewer or accepted field validation supplied; methods synthetic only |
| AC-15 activity Generate/Save As | PARTIAL | shared activity tools/central register cover persisted activity kinds; fully manual chooser audit every activity unperformed |
| AC-16 applicable formats/register | PARTIAL | PDF/CSV/XLSX; meaningful PNG/SVG; explicit-evidence ZIP added. CSV multi-table sections, separate files outstanding |
| AC-17 values/warnings/revisions | SOFTWARE TESTED | immutable snapshot tests; independent OOXML/CSV audit; long Excel cells losslessly segmented |
| AC-18 preview/export failure behavior | PARTIAL | shared atomic export/Qt preview and automated UI tests; manual native chooser/denied device tests outstanding |
| AC-19 offline packaged formats | PARTIAL | local frozen/installed release diagnostic; no network/runtime needed locally; clean-machine test unperformed |
| AC-20 immutable regeneration/staleness | SOFTWARE TESTED | old artifact hashes/regeneration revisions/stale-state tests; no silent calculation rerun |

Long directory paths FAILED on the development host at293 characters; normal-length
Unicode paths passed create/report/reopen. Automatic-backup/Save As race has a visible
foreground queue and deterministic success/failure regression tests.

## Performance gate

PRD workload: 100 boreholes, 20,000 rows, 2,000 piles, 50 static tests, 1 GiB evidence.
Targets: startup <=10s, navigation <=300ms, first 20k table view <=2s, ordinary axial
run <=2s, cancellation <=2s. Complete reference-workload/UI timing qualification
remains UNPERFORMED unless specifically recorded in the verification log. Functional
small synthetic workflows must not be presented as a large-workload performance pass.

Measured service workload:100 BH0.208s;20,000 intervals19.887s;2,000 design piles4.355s;
all22,100 records read0.847s. 50 static setups/600 readings stored in262.197s (data-volume only). Full paginated
UI/50-test solver/1GiB qualification remains open.

Final supplement:1GiB of distinct attachments passed storage/backup/restore at bounded
file sizes on the full data-volume fixture. This supersedes the earlier1GiB skip.
Installed runtime workflow/format checks, same-version reinstallation, shortcut and
uninstall preservation passed on the development host.253 software tests passed.
Clean Windows, independent method acceptance, physical/manual UI qualification and
full interactive performance targets remain open. See Qualification_Final.json.
