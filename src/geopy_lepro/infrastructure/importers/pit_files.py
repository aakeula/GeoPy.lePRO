"""Safe documented PIT long-table imports and bundled versioned templates."""

import csv
import io
import shutil
from pathlib import Path

from geopy_lepro.application.projects.contracts import OperationCancelled, ProjectError

from .files import MAX_ROWS, MAX_SOURCE, LocalImportFiles, atomic_output, table_from_rows

VERSION = "pit-signal-1"
FIELDS = ("impact_id", "sample_index", "time", "value")


class PitImportFiles:
    def read(self, path, filename, cancelled, progress):
        if Path(filename).suffix.lower() == ".xlsx":
            tables = LocalImportFiles().read(path, filename, cancelled, progress)
            identified = tables.get("Definitions", {}).get("headers", [])[:2] == [
                "Template",
                VERSION,
            ]
            for table in tables.values():
                table["template_version"] = VERSION if identified else "external/unidentified"
            return tables
        if Path(filename).suffix.lower() != ".csv" or path.stat().st_size > MAX_SOURCE:
            raise ProjectError("PIT accepts documented CSV/XLSX exports up to 32 MiB")
        rows = []
        version = "external/unidentified"
        reader = csv.reader(io.StringIO(path.read_bytes().decode("utf-8-sig")), strict=True)
        for row in reader:
            if cancelled():
                raise OperationCancelled("PIT parsing cancelled")
            if not rows and row and row[0].startswith("#PIT_"):
                if row[0] == "#PIT_TEMPLATE":
                    if row != ["#PIT_TEMPLATE", VERSION]:
                        raise ProjectError("Unsupported PIT template version")
                    version = VERSION
                continue
            rows.append((reader.line_num, row))
            if len(rows) > MAX_ROWS + 1:
                raise ProjectError("PIT limit 20000 samples total")
            progress(len(rows), 0)
        table = table_from_rows(rows)
        table["template_version"] = version
        return {"CSV": table}

    def template(self, destination):
        if destination is None:
            return None

        def write(path):
            if path.suffix.lower() == ".xlsx":
                shutil.copyfile(
                    Path(__file__).resolve().parents[2]
                    / "resources"
                    / "import_templates"
                    / "pit_signal.xlsx",
                    path,
                )
            elif path.suffix.lower() == ".csv":
                with path.open("w", encoding="utf-8-sig", newline="") as stream:
                    writer = csv.writer(stream)
                    writer.writerow(["#PIT_TEMPLATE", VERSION])
                    writer.writerow(
                        [
                            "#PIT_INSTRUCTIONS",
                            (
                                "Set units/calibration/positions per impact in saved setup. "
                                "Blank data "
                                "only; no assumed properties."
                            ),
                        ]
                    )
                    for field in FIELDS:
                        writer.writerow(
                            [
                                "#PIT_FIELD",
                                field,
                                "required",
                                "time/value units explicitly declared per impact in setup; "
                                "index integer",
                            ]
                        )
                    writer.writerow(FIELDS)
            else:
                raise ProjectError("Choose CSV or XLSX template")

        return atomic_output(destination, write)
