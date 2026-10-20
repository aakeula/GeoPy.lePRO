"""Bounded survey interchange; never execute workbook content."""

import csv
import io
from pathlib import Path

from openpyxl import Workbook

from geopy_lepro.application.projects.contracts import OperationCancelled, ProjectError
from geopy_lepro.domain.quality import SURVEY_FIELDS

from .files import MAX_ROWS, MAX_SOURCE, LocalImportFiles, atomic_output, table_from_rows

VERSION = "survey-qa-1"


class SurveyImportFiles:
    def read(self, path, filename, cancelled, progress):
        if Path(filename).suffix.lower() != ".csv":
            tables = LocalImportFiles().read(path, filename, cancelled, progress)
            version = (
                VERSION
                if tables.get("Definitions", {}).get("headers") == ["Template", VERSION]
                else "external/unidentified"
            )
            for table in tables.values():
                table["template_version"] = version
            return tables
        if path.stat().st_size > MAX_SOURCE:
            raise ProjectError("Survey source exceeds32MiB")
        rows = []
        version = "external/unidentified"
        metadata = []
        for_csv = csv.reader(io.StringIO(path.read_bytes().decode("utf-8-sig")), strict=True)
        for row in for_csv:
            if cancelled():
                raise OperationCancelled("Survey parsing cancelled")
            if not rows and row and row[0].startswith("#QA_"):
                metadata.append(row)
                if len(metadata) > 1000:
                    raise ProjectError("Survey template metadata limit exceeded")
                if row[0] == "#QA_TEMPLATE":
                    if row != ["#QA_TEMPLATE", VERSION]:
                        raise ProjectError("Unknown survey template version")
                    version = VERSION
                continue
            rows.append((for_csv.line_num, row))
            if len(rows) > MAX_ROWS + 1:
                raise ProjectError("Survey import exceeds20000 rows")
            progress(len(rows), 0)
        table = table_from_rows(rows)
        table["template_version"] = version
        return {"CSV": table}

    def template(self, destination):
        if destination is None:
            return None
        definitions = [["Template", VERSION], ["Field", "Required / definition"]]
        for field in SURVEY_FIELDS:
            definitions.append(
                [
                    field,
                    "Required; original explicit value. "
                    + (
                        "m/mm/ft"
                        if field == "unit"
                        else "YYYY-MM-DD"
                        if field == "survey_date"
                        else "nonnegative linear measurement uncertainty in coordinate units"
                        if field == "uncertainty"
                        else "design / surveyed / revised_design (separate records)"
                        if field == "role"
                        else "head / shaft centre"
                        if field == "point_kind"
                        else "Confirm mapping/reference; no assumed engineering default"
                    ),
                ]
            )

        def write(path):
            if Path(destination).suffix.lower() == ".csv":
                with path.open("w", encoding="utf-8-sig", newline="") as stream:
                    writer = csv.writer(stream)
                    writer.writerow(["#QA_TEMPLATE", VERSION])
                    writer.writerows([["#QA_FIELD", *r] for r in definitions[1:]])
                    writer.writerow(SURVEY_FIELDS)
            elif Path(destination).suffix.lower() == ".xlsx":
                book = Workbook()
                book.active.title = "Data"
                book.active.append(SURVEY_FIELDS)
                sheet = book.create_sheet("Definitions")
                for row in definitions:
                    sheet.append(row)
                example = book.create_sheet("SYNTHETIC examples")
                example.append(SURVEY_FIELDS)
                for role, e, n, z in [("design", 100, 200, 10), ("surveyed", 100.03, 200.04, 9.98)]:
                    row = dict(
                        point_id="SYN-" + role,
                        pile_id="SYN-P1",
                        role=role,
                        point_kind="head",
                        easting=e,
                        northing=n,
                        level=z,
                        unit="m",
                        crs="SYN local Cartesian",
                        horizontal_datum="SYN origin",
                        vertical_datum="SYN bench",
                        reference_level="pile cutoff",
                        survey_date="2026-10-19",
                        surveyor="SYN surveyor",
                        uncertainty=0,
                        source="SYNTHETIC ONLY",
                    )
                    example.append([row[f] for f in SURVEY_FIELDS])
                book.save(path)
                book.close()
            else:
                raise ProjectError("Choose CSV or XLSX template")

        return atomic_output(Path(destination), write)
