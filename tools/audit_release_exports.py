"""Independent readers for generated release outputs; no solver imports/reruns."""

import argparse
import csv
import json
import subprocess
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

from openpyxl import load_workbook
from PIL import Image, ImageDraw
from pypdf import PdfReader


def audit(folder, destination, poppler):
    destination.mkdir(parents=True, exist_ok=True)
    result = dict(pdf=[], spreadsheets=[], software_only=True)
    for path in sorted(folder.glob("*.pdf")):
        reader = PdfReader(path)
        text = "\n".join(page.extract_text() for page in reader.pages)
        assert "GeoPy.lePRO" in text and "DRAFT" in text.upper(), path
        assert "revision" in text.lower() and "SHA-256" in text, path
        pages = sorted({0, len(reader.pages) // 2, len(reader.pages) - 1})
        contact = Image.new("RGB", (430 * len(pages), 650), "white")
        draw = ImageDraw.Draw(contact)
        for i, page in enumerate(pages):
            prefix = destination / (path.stem + "-" + str(page + 1))
            subprocess.run(
                [
                    str(poppler),
                    "-f",
                    str(page + 1),
                    "-l",
                    str(page + 1),
                    "-r",
                    "65",
                    "-gray",
                    "-png",
                    "-singlefile",
                    str(path),
                    str(prefix),
                ],
                check=True,
                capture_output=True,
            )
            with Image.open(str(prefix) + ".png") as image:
                image.thumbnail((420, 610))
                contact.paste(image.convert("RGB"), (i * 430, 30))
            draw.text((i * 430 + 10, 8), f"{path.stem} / page {page + 1}", fill="black")
        contact.save(destination / (path.stem + "-contact.png"))
        result["pdf"].append(
            dict(
                file=path.name,
                pages=len(reader.pages),
                sampled_pages=[p + 1 for p in pages],
                text_provenance="passed",
                visual="requires human inspection",
            )
        )
    for path in sorted(folder.glob("*.xlsx")):
        book = load_workbook(path, read_only=True, data_only=False)
        assert "Provenance" in book.sheetnames
        # Independently parse the underlying OOXML with the standard XML reader.
        with zipfile.ZipFile(path) as archive:
            cells = 0
            for name in archive.namelist():
                if name.startswith("xl/worksheets/sheet") and name.endswith(".xml"):
                    root = ET.fromstring(archive.read(name))
                    assert not list(root.iter("{*}f"))
                    for element in root.iter():
                        assert element.tag.rsplit("}", 1)[-1] != "f", "Executable formula"
                        cells += element.tag.rsplit("}", 1)[-1] == "c"
        with path.with_suffix(".csv").open(encoding="utf-8-sig", newline="") as stream:
            csv_rows = list(csv.reader(stream))
        # Report IDs/times differ across formats; compare the stored data cells only.
        csv_values = {cell.lstrip("'") for row in csv_rows for cell in row}
        checked = 0
        for sheet in book:
            if sheet.title == "Provenance":
                continue
            for row in sheet:
                for cell in row:
                    assert cell.data_type != "f"
                    if cell.value is not None:
                        value = str(cell.value).lstrip("'")
                        # JSON and string cells must match exactly. Excel numeric encoding
                        # may change insignificant trailing decimals, checked numerically.
                        if value not in csv_values:
                            assert isinstance(cell.value, (int, float)) and any(
                                _near(cell.value, v) for v in csv_values
                            ), (path.name, sheet.title, cell.coordinate, value[:200])
                        checked += 1
        book.close()
        result["spreadsheets"].append(
            dict(
                file=path.name,
                xml_cells=cells,
                matched_snapshot_cells=checked,
                readers="openpyxl + independent OOXML/stdlib CSV",
                excel_desktop="NOT PERFORMED",
            )
        )
    (destination / "independent-reader-audit.json").write_text(
        json.dumps(result, indent=2), "utf-8"
    )


def _near(a, b):
    try:
        return abs(a - float(b)) <= max(1e-12, abs(a) * 1e-14)
    except ValueError:
        return False


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("poppler", type=Path)
    args = parser.parse_args()
    audit(args.folder, args.destination, args.poppler)
