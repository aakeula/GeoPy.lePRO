# GeoPy.lePRO demonstration guide

Use only synthetic data for numerical demonstrations. Keep original project evidence.
Install the unsigned demonstration installer as your normal user; it defaults to
LocalAppData/Programs/GeoPy.lePRO Demo and creates a Start menu shortcut. Windows may
warn about the unsigned publisher. Verify the supplied SHA-256 against your trusted
copy. No elevated privileges, separate Python or internet are needed by the packaged
workflow on the development host; clean-machine qualification remains outstanding.

## Complete sample workflow

1. Launch GeoPy.lePRO Demo. At Start choose Restore project and select the delivered
   SYNTHETIC-complete.ngfpack, restoring to a NEW writable folder ending .ngfproj
   outside the installation. Open that folder. The sample contains an intentionally
   incomplete draft dossier, missing evidence and an open assigned QA issue.
2. To repeat from scratch, create a project and explicitly label it synthetic.
   Investigation > Import or the module template controls provide eight versioned
   CSV/XLSX templates. Template examples are synthetic metadata, not live records.
   The import wizard runs file/sheet, mapping, explicit units/references, preview,
   validation, resolution and confirm. Save a mapping profile if useful. Never
   assume a blank is zero; retain exclusions and their reasons.
3. Investigation's synthetic fixture button imports six CSV datasets through the
   import service. Review raw increments and refusal beside corrected SPT. Use the
   explicit synthetic factors; a refusal retains no invented N. Ground Model lets
   you create a layered model and water scenario, then submit, check and approve
   using distinct local attributions. Review observed/source links and assumptions.
4. Calculate stress using that approved model/scenario. Foundation Design offers a
   clearly labelled synthetic configuration, explicit factors/actions and run.
   Overall design assessment remains incomplete: settlement/structural checks are
   unavailable. Review source revisions and each intermediate result.
5. Construction records an installation linked by the design pile UUID, actual
   geometry/levels and concrete ticket allocation/deductions. Reconcile only after
   confirming recorded extents, units, allowance source and completeness.
6. Testing > Static Compression records setup/calibration, readings, settings and
   explicit requirements. Validate/commit readings and run the supported synthetic
   interpretations. Unsupported methods and inconclusive interpretations stay visible.
7. As-Built & QA keeps design/survey points distinct. Confirm a common Cartesian
   reference, approve an explicit tolerance profile and requirements policy, compare,
   then assign/review issues. Do not close unresolved issues to make a dossier pass.
   Generate the draft dossier; missing integrity/structural evidence remains incomplete.
8. Every persisted activity appears in Reports. Select it and an available format,
   Generate, Preview, Save As, then Open saved copy or Show saved folder. Cancel the
   native chooser to save nothing. Existing destinations require overwrite approval.
   ZIP preview shows the manifest/member register. It does not extract archives.
9. Revise a source record with a reason: old runs/reports remain immutable, dependent
   views become stale, and explicit recalculation is required. Never use stale draft
   values as approved engineering outputs. Back up, close and restore to verify data.

Detailed guides in docs/user cover each module. The automated release diagnostic
runs these application services in one project and renders actual Qt previews;
it is not a substitute for manually exercising all controls and native choosers:

    GeoPy.lePRO.exe --release-test C:\GeoPyProof\fresh-run

Use a new proof folder on each run. It writes release-test.json, screenshots, reports,
originals, a project, restored copy and a SYNTHETIC-complete.ngfpack. Allow a few minutes.
