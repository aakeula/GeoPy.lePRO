"""Bounded safe static-reading files and identifiable blank templates."""

import csv
import io
from pathlib import Path

from openpyxl import Workbook

from geopy_lepro.application.projects.contracts import OperationCancelled, ProjectError
from geopy_lepro.application.static_tests.service import BASE_FIELDS, TEMPLATE_VERSION

from .files import MAX_ROWS, MAX_SOURCE, LocalImportFiles, atomic_output, safe_text, table_from_rows


class StaticImportFiles:
    def read(self, path, filename, cancelled, progress):
        if Path(filename).suffix.lower() != ".csv":
            tables = LocalImportFiles().read(path, filename, cancelled, progress)
            definitions = tables.get("Definitions", {}).get("headers", [])
            version = (
                TEMPLATE_VERSION
                if definitions == ["Template", TEMPLATE_VERSION]
                else "external/unidentified"
            )
            for table in tables.values():
                table["template_version"] = version
            return tables
        if path.stat().st_size > MAX_SOURCE:
            raise ProjectError("Static source exceeds32MiB")
        text = path.read_bytes().decode("utf-8-sig")
        rows = []
        metadata = []
        reader = csv.reader(io.StringIO(text), strict=True)
        for row in reader:
            number = reader.line_num
            if cancelled():
                raise OperationCancelled("Static file parsing cancelled")
            if not rows and row and row[0].startswith("#STATIC_"):
                metadata.append(row)
                if row[0] == "#STATIC_TEMPLATE" and row != ["#STATIC_TEMPLATE", TEMPLATE_VERSION]:
                    raise ProjectError("Unsupported static template version")
                if len(metadata) > 2000:
                    raise ProjectError("Static template metadata limit is2000 rows")
                continue
            rows.append((number, row))
            if len(rows) > MAX_ROWS + 1:
                raise ProjectError("Static import limit is20000 rows")
            progress(len(rows), 0)
        table = table_from_rows(rows)
        table["template_metadata"] = metadata
        table["template_version"] = (
            TEMPLATE_VERSION
            if ["#STATIC_TEMPLATE", TEMPLATE_VERSION] in metadata
            else "external/unidentified"
        )
        return {"CSV": table}

    def template(self, destination, gauges):
        if destination is None:
            return None
        fields = list(BASE_FIELDS) + ["gauge:" + g for g in gauges]

        def write(path):
            definitions = [
                ["Template", TEMPLATE_VERSION],
                ["Field", "Required", "Unit / definition"],
            ]
            for name in fields:
                definitions.append(
                    [
                        name,
                        "optional"
                        if name in {"observations", "interruption", "control_observations"}
                        else "required",
                        "Original instrument unit; confirm setup and mapping"
                        if name.startswith("gauge:")
                        else "ISO8601 timestamp with offset"
                        if name == "timestamp"
                        else "Explicit load unit N/kN/kip"
                        if name == "load_unit"
                        else "Reading ID / stage / event / branch / source / "
                        "reference; original text preserved",
                    ]
                )
            if Path(path).suffix.lower() == ".csv":
                with Path(path).open("w", encoding="utf-8-sig", newline="") as stream:
                    writer = csv.writer(stream)
                    writer.writerow(["#STATIC_TEMPLATE", TEMPLATE_VERSION])
                    for row in definitions[1:]:
                        writer.writerow(["#STATIC_FIELD", *[safe_text(x) for x in row]])
                    writer.writerow(fields)
                return
            if Path(path).suffix.lower() != ".xlsx":
                raise ProjectError("Choose CSV or XLSX template")
            book = Workbook()
            data = book.active
            data.title = "Data"
            data.append(fields)
            definitions_sheet = book.create_sheet("Definitions")
            for row in definitions:
                definitions_sheet.append(row)
            examples = book.create_sheet("SYNTHETIC examples")
            examples.append(fields)
            sample = dict(
                id="SYN-R001",
                timestamp="2026-10-19T10:00:00+01:00",
                stage="SYN-L1",
                event="loading",
                branch="SYN-branch1",
                load=0,
                load_unit="kN",
                load_source="SYN-LOAD",
                reference="SYN-REF",
                control_observations="SYN only",
                observations="EXAMPLE ONLY; not site evidence",
                interruption="",
            )
            for gauge in gauges:
                sample["gauge:" + gauge] = 0
            examples.append([sample.get(f, "") for f in fields])
            book.save(path)
            book.close()

        return atomic_output(destination, write)
