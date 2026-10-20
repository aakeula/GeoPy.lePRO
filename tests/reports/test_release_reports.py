"""Release formats retain immutable snapshots and bounded original evidence."""

import hashlib
import json
import zipfile

import pytest
from openpyxl import load_workbook
from pypdf import PdfReader

from geopy_lepro.application.reports.contracts import ReportCancelled, available_formats
from geopy_lepro.infrastructure.importers.files import write_tables
from geopy_lepro.infrastructure.persistence.projects import LocalProjectGateway
from geopy_lepro.infrastructure.reporting import create_report_service


def test_large_excel_cell_is_losslessly_segmented_in_both_formats(tmp_path):
    import csv

    value = "=SYN long evidence " + ("\U0001f4cd evidence " * 5000)
    for fmt in ("csv", "xlsx"):
        path = tmp_path / ("long." + fmt)
        write_tables(path, {"Evidence": [["Value"], [value]]})
        if fmt == "xlsx":
            book = load_workbook(path, read_only=True, data_only=False)
            assert "LONG CELL" in book["Evidence"]["A2"].value
            rows = list(book["Long cell values"].values)[1:]
            assert all(c.data_type != "f" for sheet in book for row in sheet for c in row)
            book.close()
        else:
            with path.open(encoding="utf-8-sig", newline="") as stream:
                all_rows = list(csv.reader(stream))
            offset = all_rows.index(["Long cell values"]) + 2
            rows = all_rows[offset:]
        rebuilt = "".join(str(row[6])[1:] if str(row[5]) == "True" else str(row[6]) for row in rows)
        assert rebuilt == value


def test_project_register_formats_evidence_and_regeneration(tmp_path):
    gateway = LocalProjectGateway(tmp_path / "settings", create_report_service())
    s = gateway.create(tmp_path / "SYN.ngfproj", dict(name="SYN", code="S10"), "Tester")
    try:
        original = tmp_path / "original.txt"
        original.write_text("=SYN evidence, literal not a formula", "utf-8")
        attachment = s.add_attachment(original, "Tester")
        # Real import activities carry explicit original-file references.
        s.record_import_attempt(
            dict(
                batch_id="SYN",
                completion_status="cancelled",
                attachment_id=attachment["attachment_id"],
                filename=original.name,
                source_sha256=attachment["sha256"],
                rows=[],
                errors=["SYN cancel"],
            ),
            "Tester",
        )
        activity = next(a for a in s.activities() if a.module == "imports")
        assert "zip" in available_formats(activity) and "png" not in available_formats(activity)
        bundle = s.generate_activity_report(activity.activity_id, format="zip")
        with zipfile.ZipFile(bundle.artifact_path) as archive:
            manifest = json.loads(archive.read("manifest.json"))
            assert len(manifest["evidence"]) == 1
            entry = manifest["evidence"][0]
            assert archive.read(entry["member"]) == original.read_bytes()
            assert hashlib.sha256(archive.read(entry["member"])).hexdigest() == entry["sha256"]
            assert manifest["activity"]["activity_id"] == str(activity.activity_id)
            assert archive.read("summary.pdf").startswith(b"%PDF")
        before = bundle.artifact_path.read_bytes()
        with pytest.raises(ReportCancelled):
            s.generate_activity_report(activity.activity_id, cancelled=lambda: True, format="zip")
        assert len(s.list_reports()) == 1 and bundle.artifact_path.read_bytes() == before
        original_object = s.attachment_path(attachment["attachment_id"])
        original_object.write_text("damaged")
        with pytest.raises(ValueError, match="checksum"):
            s.generate_activity_report(activity.activity_id, format="zip")
        assert len(s.list_reports()) == 1
        original_object.write_bytes(original.read_bytes())
        second = s.generate_activity_report(activity.activity_id, format="zip")
        assert second.manifest.report_revision == "2"
        assert bundle.artifact_path.read_bytes() == before
        project = next(a for a in s.activities() if a.module == "project_storage")
        pdf = s.generate_activity_report(project.activity_id)
        assert "GeoPy.lePRO" in "".join(
            p.extract_text() for p in PdfReader(pdf.artifact_path).pages
        )
        for fmt in ("csv", "xlsx"):
            report = s.generate_activity_report(project.activity_id, format=fmt)
            assert report.manifest.activity.snapshot.sha256 == project.snapshot.sha256
            if fmt == "xlsx":
                book = load_workbook(report.artifact_path, data_only=False)
                assert "Column definitions" in book.sheetnames
                assert all(c.data_type != "f" for sheet in book for row in sheet for c in row)
                book.close()
    finally:
        s.close()
