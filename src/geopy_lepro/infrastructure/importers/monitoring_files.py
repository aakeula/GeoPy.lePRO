"""Monitoring interchange adapter; macro/formula/link-safe bounded parsing."""

import csv
import io
from pathlib import Path

from openpyxl import Workbook

from geopy_lepro.application.projects.contracts import OperationCancelled, ProjectError
from geopy_lepro.domain.monitoring import FIELDS, TEMPLATE

from .files import MAX_ROWS, MAX_SOURCE, LocalImportFiles, atomic_output, table_from_rows

DEFINITIONS = {
    "point_id": "Required; existing register display ID",
    "series_id": "Required; exact installed instrument/reference series ID",
    "timestamp": "Required; YYYY-MM-DDTHH:MM:SS+HH:MM or Z; ambiguous dates rejected",
    "reading": "Required except quality=missing; dot decimal; blank is not zero",
    "unit": "Required; m/mm/cm/ft for lengths, exact configured scalar unit",
    "observer": "Required; attributed observer/source operator",
    "source": "Required; record/document/instrument reference",
    "quality": "Required; good/suspect/invalid/missing",
    "notes": "Optional; site conditions and context",
    "reference_datum": "Required; exact point datum; no implicit conversion",
    "attachment_ids": "Optional; semicolon-separated existing managed evidence UUIDs",
}


class MonitoringImportFiles:
    def read(self, path, filename, cancelled, progress):
        if Path(filename).suffix.lower() != ".csv":
            tables = LocalImportFiles().read(path, filename, cancelled, progress)
            version = (
                TEMPLATE
                if tables.get("Definitions", {}).get("headers") == ["Template", TEMPLATE]
                else "external/unidentified"
            )
            for t in tables.values():
                t["template_version"] = version
            return tables
        if path.stat().st_size > MAX_SOURCE:
            raise ProjectError("Monitoring source exceeds32MiB")
        rows, version, metadata = [], "external/unidentified", 0
        reader = csv.reader(io.StringIO(path.read_bytes().decode("utf-8-sig")), strict=True)
        for row in reader:
            if cancelled():
                raise OperationCancelled("Monitoring parsing cancelled")
            if not rows and row and row[0].startswith("#MON_"):
                metadata += 1
                if metadata > 100:
                    raise ProjectError("Excessive monitoring metadata")
                if row[0] == "#MON_TEMPLATE":
                    if row != ["#MON_TEMPLATE", TEMPLATE]:
                        raise ProjectError("Unsupported monitoring template version")
                    version = TEMPLATE
                continue
            rows.append((reader.line_num, row))
            if len(rows) > MAX_ROWS + 1:
                raise ProjectError("Monitoring import exceeds20000 rows")
            progress(len(rows), 0)
        table = table_from_rows(rows)
        table["template_version"] = version
        return {"CSV": table}

    def template(self, destination):
        if destination is None:
            return None

        def write(path):
            if Path(destination).suffix.lower() == ".csv":
                with path.open("w", encoding="utf-8-sig", newline="") as stream:
                    writer = csv.writer(stream)
                    writer.writerow(["#MON_TEMPLATE", TEMPLATE])
                    writer.writerows([["#MON_FIELD", k, v] for k, v in DEFINITIONS.items()])
                    writer.writerow(FIELDS)
            elif Path(destination).suffix.lower() == ".xlsx":
                book = Workbook()
                book.active.title = "Data"
                book.active.append(FIELDS)
                definitions = book.create_sheet("Definitions")
                definitions.append(["Template", TEMPLATE])
                definitions.append(["Field", "Required status, units and definition"])
                for row in DEFINITIONS.items():
                    definitions.append(row)
                examples = book.create_sheet("SYNTHETIC examples")
                examples.append(FIELDS)
                examples.append(
                    [
                        "SYN-A",
                        "SYN-series-A",
                        "2026-10-03T00:00:00Z",
                        "106",
                        "mm",
                        "SYN observer",
                        "SYNTHETIC verification only",
                        "good",
                        "Example; never actual project evidence",
                        "SYN benchmark",
                        "",
                    ]
                )
                book.save(path)
                book.close()
            else:
                raise ProjectError("Choose CSV or XLSX template")

        return atomic_output(Path(destination), write)
