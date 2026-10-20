# As-built reconciliation and QA/QC — Prompt 9

GeoPy.lePRO0.9.0.dev1: **As-Built & QA → As-built QA/QC workspace**. Use this
workspace's persistent pile UUID selector and saved records. Surrounding generic draft
shell tabs/inspector remain illustrative. This stage adds no automatic foundation
certification. Local reviewer names are attribution, not authenticated digital signatures.
Live projects may capture/review records; numerical comparisons remain **SYNTHETIC ONLY**
pending the named independent reviewer and field-validation evidence still outstanding.

## Reconcile and review one synthetic pile

1. Launch `.\.venv\Scripts\python.exe -m geopy_lepro`. Create a **synthetic project**,
   then open **As-Built & QA**. Choose **Prepare unsaved SYNTHETIC QA examples**. This
   creates labelled draft design/installation records if none exist, fills two unsaved
   survey rows and prepares a tolerance profile. It does not create accepted site data.
2. In **Profiles / evidence / local review**, save the prepared profile. Its explicit
   synthetic limits are radial0.04m and absolute-level0.03m, with source/applicability and
   visible version. Submit, check and approve using a reason and a different local checker.
   Approval of this synthetic profile does not enable a production numerical method.
3. Create a new **requirements** record using the example below. Save and locally
   submit/check/approve it. Select this record in the close-out tab. These requirements
   and closure-authority names are project decisions; no universal list or limit is assumed.
4. In **Survey originals / import**, download a blank **CSV/XLSX template**. Downloads
   are also available in the import wizard. Version `survey-qa-1`; definitions explain
   required fields, units and dates. XLSX Data is blank and examples are in the separate
   **SYNTHETIC examples** sheet. CSV has a version/definition preamble and blank data area.
5. Either validate the prepared manual rows after explicitly confirming the selected
   pile UUID and Cartesian references, then confirm the batch; or import a populated
   CSV/XLSX. Manual source pile IDs must match the selected pile label. For aliases use
   the wizard's explicit JSON source-pile-ID → UUID map, using the displayed known UUIDs.
   Select a sheet, map columns, confirm decimal convention, units/datums and Cartesian
   type, preview original and normalized values, resolve errors, then confirm.
   Synthetic example sheets require explicit consent in a synthetic project.
6. In the wizard every excluded physical source row needs a reason and revalidation.
   Duplicate IDs/roles (case/whitespace insensitive) and unmatched IDs block import.
   Existing points require an explicit correction revision outside bulk import. Invalid
   rows are never silently discarded; file bytes/hash, mapping, sheet/row and batch
   references remain in immutable records. Formula/macro/external-link content is rejected.
7. Select exact design and surveyed point records plus the approved profile in
   **Deviation / plan / review queue**, then calculate. The example produces
   dE+0.03m, dN+0.04m, radial0.05m and dZ−0.02m. Elevations are positive upward;
   differences are measured minus design. The radial exceedance creates an open review
   issue, not an automatic failure/repair decision. Measurement, configured tolerance,
   evidence readiness and engineering disposition are shown separately.
8. Plan symbols are square design and circle measured, with Easting/Northing in metres.
   Scroll within the workspace to reach the chart/results/actions on small screens.
   The chart and report use the same stored normalized point coordinates. No coordinate
   transformation occurs. Unresolved or different CRS/datums/level references block
   comparison. User-declared Cartesian reference identity is not an external CRS audit.
9. Inspect the readiness table, evidence states, missing-evidence list, review queue and
   timeline JSON. Missing/pending/incomplete/inconclusive remain distinct. External
   integrity/static/structural/material reports can be attached and attributed without
   invoking an unavailable engine. See the evidence example below. Review/acceptance
   requires original attachments, source, attribution/report revision and explicit local
   approval. A locally reviewed inconclusive report remains inconclusive.
10. In **Nonconformance / close-out**, select the issue and approved requirements. Assign
    a responsible person; propose a disposition; have a different named reviewer review;
    close through a configured local authority with supporting attachment UUIDs. Decisions
    include investigation, additional testing, redesign, repair, replacement or justified
    acceptance. The app selects no remedy. A replacement requires another existing pile
    UUID and remains linked to the original issue/piles in both evidence views. Reopen
    explicitly when new evidence warrants it; previous closure and basis remain in history.
11. Generate an immutable **DRAFT completion dossier**. Missing evidence, open/stale
    issues or missing current compatible reconciliation keep readiness incomplete. A
    within-tolerance point alone never establishes complete readiness. Positional
    exceedance requires externally checked structural/group/cap review; no Pe, reinforcement
    capacity or redistribution solver is supplied. Even `ready_for_accountable_review`
    never certifies the foundation.
12. Select the relevant saved QA activity, then **Generate report → Preview → Save As**.
    PDF summaries/dossiers, literal CSV/XLSX registers and meaningful PNG/SVG plans use
    stored snapshots and appear in central Reports. Import/review activities without
    plan data offer PDF/tables; figure generation explains that no meaningful plot exists.
    The optional ZIP evidence bundle is unavailable; `.ngfpack` remains a separate full
    project backup, not a substitute described as an evidence dossier.

## Explicit record examples

Requirements JSON (replace synthetic values with reviewed project decisions):

```json
{
  "version": "SYN-1",
  "source": "SYN project evidence policy; not a standard",
  "closure_authorities": ["SYN Authority"],
  "rules": [
    {"category": "survey", "minimum_state": "reviewed", "source": "SYN survey requirement"},
    {"category": "integrity_test", "minimum_state": "accepted", "source": "SYN specified test"},
    {"category": "structural_review", "minimum_state": "accepted", "source": "SYN structural requirement"}
  ]
}
```

Supported requirement categories: design, design_position, installation, concrete,
material, static_test, integrity_test, survey, inspection, structural_review, departure.
Select reviewed or accepted explicitly. Requirements are not inferred from geography.
A current compatible surveyed/design comparison with configured tolerances is always
needed for as-built readiness. Original design position cannot fulfil surveyed evidence.

External evidence JSON (select the relevant pile and paste its UUID):

```json
{
  "pile_uuid": "paste-existing-pile-UUID",
  "category": "integrity_test",
  "evidence_state": "inconclusive",
  "description": "SYN external finding; no toe reflection is not automatic failure",
  "source": "SYN external report reference",
  "attribution": "SYN specialist",
  "report_revision": "SYN-R1",
  "attachment_ids": ["paste-original-attachment-UUID"]
}
```

Attach files through **Attach original evidence file**; the display shows UUID/hash.
The attachment is not automatically inserted into every editor. Enter the intended
UUID in the record being saved; this keeps its use explicit. Structured source record
references can be added as `record_references:[{"key":"…","revision":1}]`.
Issue records may include affected_piles, affected_caps and affected_records with
key/revision. Review comments and proposed action explanations are retained as reasons.

Corrections: load the saved record, enter a reason and save a new revision. Point ID,
role and pile UUID are immutable. Original design, surveyed and revised_design positions
stay separate. A revised_design point must be locally approved before comparison.
A profile edit needs a new visible version label and review cycle. Source changes stale
measurements/dossiers as applicable; evidence and issue decisions stale readiness
summaries without invalidating unchanged geometry. Explicitly recalculate/regenerate;
old issued artifacts remain immutable. Reopening a stale issue records the old basis
and explicit current source revisions. Close/reopen and backup/restore preserve history.

## Inclination and unsupported checks

Head-only positions cannot establish inclination. Two separately identified **surveyed
shaft-centre** records at distinct elevations on the same pile, compatible references,
a supplied measurement-method source and suitability acknowledgement can yield a
bounded two-point chord ratio/angle relative to vertical. This is not a complete shaft
axis model. Angular uncertainty propagation is unavailable, so configured inclination
acceptance remains inconclusive. No single-head inference, CRS transformation, structural
Pe/group/cap solver, PIT/dynamic signal interpretation or automatic certification.

See [method and benchmark dossier](../engineering/methods/As_Built_v1.md).
Run the reproducible real-widget journey in a fresh output directory:
`.\.venv\Scripts\python.exe -m geopy_lepro --quality-test output/my-qa-proof`.
Automated filename choosers are substituted; manual native-dialog operation, DPI,
large datasets and clean Windows deployment remain separate qualification work.


If several design-input records share the same canonical pile UUID, comparisons and new
survey validation block until an explicit **basis** record is locally approved. In the
record editor choose basis and supply `pile_uuid`, `design_key`, `design_revision` and
`source`. Save, submit/check/approve; later changes use the same basis key with a reason.
A single design record needs no ambiguous-choice resolution. Exact selected historical
revision and current dependency revisions are both retained; no record-order selection.


Measurement uncertainty is supplied as an explicit absolute horizontal radial/elevation
bound in coordinate units for this bounded screening model, not an unlabelled per-axis
standard deviation. Confirm the source interpretation before use. Native chart axes may
scale independently; use the equal-aspect exported plan for geometric presentation.
