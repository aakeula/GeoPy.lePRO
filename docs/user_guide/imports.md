# Import recorded data in GeoPy.lePRO

Version: 0.4.0.dev1. Import template: geopy-import-1. Validator: record-validation-1.

## Templates and supported records

Create/open a local project. Investigation, Foundation Design and As-Built & QA
have an **Imported records** tab with dataset selection, **Import / correct records**
and **Templates and field definitions**. The wizard's dataset/sheet page offers
**Save CSV template**, **Save XLSX template** and field definitions/examples.
The global entry is File → Import recorded data (Ctrl+Shift+I).

CSV templates include #GEOPY_TEMPLATE, #INSTRUCTIONS and #FIELD metadata before the
data header. Only this documented preamble is treated as metadata. Append actual
rows below the final header. The preamble includes required/optional fields, units,
version and labelled synthetic example values. XLSX templates keep a blank Data
sheet, Definitions and a separate Synthetic examples sheet. Do not copy synthetic
properties into actual site records. Selecting the examples sheet requires an
explicit acknowledgement. Templates also reside under
src/geopy_lepro/resources/import_templates (XLSX) and examples/import_templates (CSV).

Use boreholes before soil intervals/samples/SPT/groundwater, samples before laboratory
results, and design piles before surveyed piles. IDs are case-insensitively unique
within each dataset, and linked IDs must already exist in the project. Records get
persistent UUIDs. Design and surveyed coordinates remain separate datasets.

## One complete synthetic import

1. Launch `.\.venv\Scripts\python.exe -m geopy_lepro` from the repository root.
   Create a project clearly named SYNTHETIC import demonstration and keep its
   synthetic flag. Open Investigation → Imported records → Borehole locations.
2. Choose Import / correct records. Select `examples/imports/boreholes_SYNTHETIC.csv`.
   Next preserves the original bytes and SHA-256 before reading them.
3. Select Borehole locations and sheet CSV. Map the identically named columns.
   Optionally save a named mapping profile. Loading profiles never preconfirms
   source units/references, and row exclusions/corrections are not reused.
4. Confirm length unit m, decimal separator dot, date interpretation ISO,
   coordinate reference Synthetic local grid, and vertical datum Synthetic datum.
   Check the explicit confirmation. No coordinate transformation is performed.
5. Review the original and normalized values. Select a row to inspect each field.
   Validate. All included rows must be valid before confirmation.
6. If there are issues, double-click a row. Correct explicit values with a reason,
   choose Revise existing record, or Exclude row with a reason. Revalidate. Exclusions,
   original/normalized values and correction reasons remain in the activity snapshot.
7. Next shows counts/source hash/batch ID. Confirm the checkbox, then Confirm import.
   All included records commit in one transaction, or none do. A successful import
   remains draft/unreviewed and does not certify any engineering conclusion.
8. Choose PDF, CSV or XLSX and Generate summary / findings. Preview, then Save As.
   Generated artifacts are registered centrally even before external saving.
   Destination cancellation writes no external file. Previous issued artifacts remain.
9. Close the wizard. Imported records appears in Investigation. Double-click the
   borehole to inspect original source, mapping, references and revision history.
   Close/reopen the project; the UUID and saved values remain. Back up from File and
   restore to a new directory to verify portability.

For XLSX, save the Boreholes template, select its Synthetic examples sheet and
explicitly confirm intentional example import. For all datasets, use the separate
SYNTHETIC CSV files in examples/imports in the order in that folder's README.

## Interpretation and limitations

CSV is UTF-8 and comma-delimited. Quote fields containing commas, including comma
decimals. Choose dot/comma explicitly; thousands separators are not guessed.
Dates accept ISO YYYY-MM-DD, or slash dates under explicitly chosen DMY/MDY.
Lengths accept m/mm/ft and normalize exactly through decimal arithmetic to metres.
Row length_unit values explicitly override the confirmed batch unit. Unknown units,
ambiguous date/decimal forms and unresolved coordinate references block the batch.
No datum/CRS conversion or compatibility assertion against a survey is performed.

Blank and zero remain distinct. SPT uses separate measured/not_tested/refusal status,
actual increments, blows/penetration and refusal notes; no N/N60 or capacity is inferred.
Laboratory units are bounded to %, kPa, MPa, kN/m3, kg/m3, mm and 1. The application
checks record structure, not laboratory method validity or engineering plausibility.

Only CSV/.xlsx are supported. Macro projects, external relationships, embedded
objects and formula/error cells are rejected, never executed. Original evidence
files remain unmodified. Exported spreadsheet cells are literal and protected against
formula injection. Exact normalized decimal values are retained as text where needed
for lossless evidence, not presented as an alternative calculation workbook.

Limits: 32 MiB source, 128 MiB expanded XLSX, 2,000 workbook members, 20,000 data rows
per sheet, 100 columns, 120-character column names, 16,000 characters per source cell.
Header is the first row, apart from the documented CSV template metadata. Import one
sheet/dataset per batch. Unknown units/dialects need explicit source correction.
PDF is a summary (first 100 row dispositions); full findings, rejected/excluded rows,
original/normalized values and mapping are retained in registered CSV/XLSX supplements.
No performance or physical accessibility qualification is implied by these limits.

Interrupted unconfirmed attempts are flagged on reopening. Failed/cancelled attempts
remain available for diagnostic reports in Reports. Project data/revisions and prior
valid exports are preserved on failed writes. Automatic backups require an open app.
Review authority, engineering validation, calculations, plotting, SPT corrections,
soil correlations and foundation methods remain later scope.
