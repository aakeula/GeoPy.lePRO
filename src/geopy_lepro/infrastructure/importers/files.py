"Untrusted file parsing and atomic tabular output. Never evaluate spreadsheet code."

import csv
import io
import json
import os
import tempfile
import zipfile
from datetime import date, datetime
from pathlib import Path

from defusedxml.ElementTree import fromstring
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill

from geopy_lepro.application.imports.schema import DATASETS, TEMPLATE_VERSION
from geopy_lepro.application.projects.contracts import ProjectError
from geopy_lepro.infrastructure.persistence.packages import check_cancel

MAX_SOURCE = 32 * 1024**2
MAX_EXPANDED = 128 * 1024**2
MAX_ROWS = 20000
MAX_COLUMNS = 100


def safe_text(value):
    text = str(value) if value is not None else ""
    return "'" + text if text.lstrip().startswith(("=", "+", "-", "@", "\t", "\r")) else text


def atomic_output(destination, write, cancelled=lambda: False):
    if destination is None:
        return None
    destination = Path(destination).resolve()
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(
            dir=destination.parent, suffix=destination.suffix, prefix=".geopy-table-", delete=False
        ) as stream:
            temporary = Path(stream.name)
        check_cancel(cancelled)
        write(temporary)
        with temporary.open("r+b") as stream:
            os.fsync(stream.fileno())
        check_cancel(cancelled)
        os.replace(temporary, destination)
        return destination
    finally:
        if temporary:
            temporary.unlink(missing_ok=True)


def write_tables(path, tables, cancelled=lambda: False):
    """Write only literal cells. Each format carries required provenance rows."""
    # Excel silently truncates strings beyond 32767 UTF-16 code units. Use the
    # same lossless representation in both formats, bounded even for astral text.
    expanded = {}
    chunks = [
        [
            "Table",
            "Row (1-based)",
            "Column (1-based)",
            "Chunk",
            "Chunks",
            "Formula escape added",
            "Literal segment",
        ]
    ]
    for name, rows in tables.items():
        expanded[name] = []
        for row_number, row in enumerate(rows, 1):
            check_cancel(cancelled)
            normalized = []
            for column, value in enumerate(row, 1):
                text = str(value) if value is not None else ""
                if len(text.encode("utf-16-le")) > 60000:
                    parts = [text[i : i + 12000] for i in range(0, len(text), 12000)]
                    normalized.append(
                        f"LONG CELL: {name} row {row_number} column {column}; "
                        f"{len(parts)} segments in Long cell values"
                    )
                    for index, part in enumerate(parts, 1):
                        chunks.append(
                            [
                                name,
                                row_number,
                                column,
                                index,
                                len(parts),
                                safe_text(part) != part,
                                part,
                            ]
                        )
                else:
                    normalized.append(value)
            expanded[name].append(normalized)
    if len(chunks) > 1:
        expanded["Long cell values"] = chunks
    tables = expanded
    if Path(path).suffix.casefold() == ".csv":
        with Path(path).open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.writer(stream)
            for name, rows in tables.items():
                writer.writerow([safe_text(name)])
                for row in rows:
                    check_cancel(cancelled)
                    writer.writerow([safe_text(v) for v in row])
        return
    book = Workbook()
    book.remove(book.active)
    for name, rows in tables.items():
        sheet = book.create_sheet(name[:31])
        for row in rows:
            check_cancel(cancelled)
            sheet.append([safe_text(v) if not isinstance(v, (int, float)) else v for v in row])
        sheet.freeze_panes = "A2"
        sheet.auto_filter.ref = sheet.dimensions
        for cell in sheet[1]:
            cell.font = Font(color="FFFFFF", bold=True)
            cell.fill = PatternFill("solid", fgColor="173D4D")
        for column in sheet.columns:
            letter = column[0].column_letter
            sheet.column_dimensions[letter].width = min(
                70, max(18, max(len(str(c.value or "")) for c in column[:100]) + 2)
            )
        for row in sheet:
            for cell in row:
                cell.alignment = Alignment(vertical="top", wrap_text=True)
    book.save(path)
    book.close()


def textual(value):
    if value is None:
        return ""
    if isinstance(value, (date, datetime)):
        # Excel dates are already typed/unambiguous; retain date component only
        # for date fields, with times preserved for explicit mapping.
        return (
            value.isoformat()
            if not isinstance(value, datetime) or value.time().isoformat() != "00:00:00"
            else value.date().isoformat()
        )
    return str(value)


def table_from_rows(rows):
    if not rows:
        raise ProjectError("Empty sheet/file: header row is required")
    if len(rows[0]) > 2 and rows[0][2]:
        raise ProjectError("Formula/error cells in column headers are rejected")
    headers = [textual(value).strip() for value in rows[0][1]]
    if any(len(value) > 120 for value in headers):
        raise ProjectError("Column names are limited to 120 characters")
    if not headers or any(not h for h in headers) or len(set(headers)) != len(headers):
        raise ProjectError("Column headers must be nonblank and unique")
    if len(headers) > MAX_COLUMNS:
        raise ProjectError("Import limit is 100 columns")
    output = []
    for rownum, row, *issues in rows[1:]:
        errors = list(issues[0]) if issues else []
        if len(row) != len(headers):
            errors.append(f"Row has {len(row)} cells; header has {len(headers)}")
        values = {name: textual(row[i]) if i < len(row) else "" for i, name in enumerate(headers)}
        if any(len(value) > 16000 for value in values.values()):
            raise ProjectError("Cell text exceeds 16,000 character import limit")
        if len(row) > len(headers):
            values["__extra_cells__"] = json.dumps([textual(v) for v in row[len(headers) :]])
        output.append({"row": rownum, "values": values, "errors": errors})
    if not output:
        raise ProjectError("No data rows. Templates have a separate Synthetic examples sheet.")
    return {"headers": headers, "rows": output}


class LocalImportFiles:
    def read(self, path, filename, cancelled, progress):
        if path.stat().st_size > MAX_SOURCE:
            raise ProjectError("Source exceeds 32 MiB limit")
        suffix = Path(filename).suffix.casefold()
        if suffix == ".csv":
            raw = path.read_bytes()
            try:
                text = raw.decode("utf-8-sig")
            except UnicodeDecodeError as exc:
                raise ProjectError("CSV must be UTF-8. Re-export with explicit encoding.") from exc
            # Delimiter is a file-level choice: only comma CSV, quoted comma decimals.
            rows = []
            metadata = []
            reader = csv.reader(io.StringIO(text, newline=""), strict=True)
            for row in reader:
                check_cancel(cancelled)
                if len(rows) > MAX_ROWS:
                    raise ProjectError("Import limit is 20,000 data rows")
                if not rows and row and row[0] == "#GEOPY_TEMPLATE":
                    if (
                        row != ["#GEOPY_TEMPLATE", TEMPLATE_VERSION, row[-1]]
                        or row[-1] not in DATASETS
                    ):
                        raise ProjectError("Unrecognized template version/dataset")
                    metadata.append(row)
                    continue
                if not rows and metadata and row and row[0] in {"#FIELD", "#INSTRUCTIONS"}:
                    metadata.append(row)
                    continue
                rows.append((reader.line_num, row))
                progress(len(rows), 0)
            table = table_from_rows(rows)
            table["template_metadata"] = metadata
            return {"CSV": table}
        if suffix != ".xlsx":
            raise ProjectError("Only UTF-8 .csv and macro-free .xlsx are supported")
        with zipfile.ZipFile(path) as package:
            infos = package.infolist()
            if len(infos) > 2000 or sum(item.file_size for item in infos) > MAX_EXPANDED:
                raise ProjectError("Workbook expanded-size/file-count limit exceeded")
            for item in infos:
                check_cancel(cancelled)
                lower = item.filename.casefold()
                if "vbaproject" in lower or "externallink" in lower or "embeddings/" in lower:
                    raise ProjectError(
                        "Macros, external workbook links and embedded objects are rejected"
                    )
                if lower.endswith(".rels"):
                    document = fromstring(package.read(item))
                    if any(
                        node.attrib.get("TargetMode", "").casefold() == "external"
                        for node in document
                    ):
                        raise ProjectError("External spreadsheet relationships are rejected")
        book = load_workbook(
            io.BytesIO(path.read_bytes()), read_only=True, data_only=False, keep_links=False
        )
        tables = {}
        try:
            for sheet in book:
                if (sheet.max_row or 0) > MAX_ROWS + 1 or (sheet.max_column or 0) > MAX_COLUMNS:
                    raise ProjectError("Workbook exceeds 20,000 rows / 100 columns per sheet")
                rows = []
                for index, cells in enumerate(sheet.iter_rows(), 1):
                    check_cancel(cancelled)
                    if index > MAX_ROWS + 1 or len(cells) > MAX_COLUMNS:
                        raise ProjectError("Workbook exceeds row/column limits")
                    errors = []
                    for cell in cells:
                        if cell.data_type in {"f", "e"}:
                            errors.append(
                                f"{cell.coordinate}: formula/error cells rejected; never evaluated"
                            )
                    values = [cell.value for cell in cells]
                    if rows and len(values) < len(rows[0][1]):
                        values += [None] * (len(rows[0][1]) - len(values))
                    rows.append((index, values, errors))
                    progress(index, sheet.max_row or 0)
                # Keep definitions and blank Data sheet selectable without failing other sheets.
                if rows:
                    try:
                        tables[sheet.title] = table_from_rows(rows)
                    except ProjectError as exc:
                        tables[sheet.title] = {
                            "headers": [textual(v) for v in rows[0][1]],
                            "rows": [],
                            "error": str(exc),
                        }
            return tables
        finally:
            book.close()

    def template(self, dataset, destination):
        if destination is None:
            return None
        schema = DATASETS[dataset]
        if Path(destination).suffix.casefold() == ".xlsx":
            # Templates are bundled artifacts, copied without reinterpretation.
            source = (
                Path(__file__).resolve().parents[2]
                / "resources"
                / "import_templates"
                / f"{dataset}.xlsx"
            )
            return atomic_output(destination, lambda path: path.write_bytes(source.read_bytes()))
        if Path(destination).suffix.casefold() != ".csv":
            raise ProjectError("Choose .csv or .xlsx")

        # CSV data header is accompanied by literal field definitions and example files.
        def write(path):
            with path.open("w", encoding="utf-8-sig", newline="") as stream:
                writer = csv.writer(stream)
                writer.writerow(["#GEOPY_TEMPLATE", TEMPLATE_VERSION, dataset])
                writer.writerow(
                    [
                        "#INSTRUCTIONS",
                        "Definitions and SYNTHETIC examples are metadata. "
                        "Enter actual rows after the final header.",
                    ]
                )
                for field, example in zip(schema.fields, schema.example, strict=True):
                    writer.writerow(
                        [
                            "#FIELD",
                            field.name,
                            field.kind,
                            "required" if field.required else "optional",
                            field.description,
                            "SYNTHETIC example: " + example,
                        ]
                    )
                writer.writerow([f.name for f in schema.fields])

        result = atomic_output(destination, write)
        return result

    def template_details(self, dataset):
        schema = DATASETS[dataset]
        return [
            ["GeoPy.lePRO", TEMPLATE_VERSION, schema.title, "SYNTHETIC examples only"],
            ["Field", "Type", "Required", "Definition / units", "Synthetic example"],
            *[
                [f.name, f.kind, "required" if f.required else "optional", f.description, v]
                for f, v in zip(schema.fields, schema.example, strict=True)
            ],
        ]

    def preview_export(self, path, format):
        if format == "zip":
            import json

            with zipfile.ZipFile(path) as archive:
                if archive.getinfo("manifest.json").file_size > 16 * 1024**2:
                    raise ValueError("Bundle manifest preview exceeds16MiB")
                manifest = json.loads(archive.read("manifest.json"))
                return [
                    ["Entry", "Description"],
                    ["Bundle manifest", json.dumps(manifest, ensure_ascii=False)],
                    *[[i.filename, str(i.file_size) + " bytes"] for i in archive.infolist()],
                ]
        if format == "csv":
            with path.open(encoding="utf-8-sig", newline="") as stream:
                return list(csv.reader(stream))
        book = load_workbook(path, read_only=True, data_only=False, keep_links=False)
        try:
            return [[sheet.title, *map(textual, row)] for sheet in book for row in sheet.values]
        finally:
            book.close()
