"""Recorded-data imports: evidence, rejection, revisions and transactional guarantees."""

import csv
import hashlib
import json
import zipfile
from pathlib import Path

import pytest
from openpyxl import Workbook, load_workbook
from pypdf import PdfReader

from geopy_lepro.application.imports.schema import DATASETS, TEMPLATE_VERSION
from geopy_lepro.application.projects.contracts import (
    OperationCancelled,
    ProjectError,
    StaleRevision,
)
from geopy_lepro.application.reports.contracts import ReportCancelled
from geopy_lepro.infrastructure.persistence.projects import LocalProjectGateway
from geopy_lepro.infrastructure.reporting import create_report_service


@pytest.fixture
def project(tmp_path):
    gateway = LocalProjectGateway(tmp_path / "settings", create_report_service())
    project = gateway.create(
        tmp_path / "Synthetic imports.ngfproj",
        {
            "name": "Synthetic imports",
            "code": "SYN-004",
            "synthetic": True,
        },
        "Import tester",
    )
    yield project
    project.close()


def source_file(tmp_path, dataset, rows=None, suffix=".csv"):
    schema = DATASETS[dataset]
    path = tmp_path / (dataset + suffix)
    rows = [schema.example] if rows is None else rows
    if suffix == ".csv":
        with path.open("w", encoding="utf-8-sig", newline="") as stream:
            csv.writer(stream).writerows([[f.name for f in schema.fields], *rows])
    else:
        book = Workbook()
        book.active.title = "Records"
        for row in [[f.name for f in schema.fields], *rows]:
            book.active.append(list(row))
        book.save(path)
        book.close()
    return path


def config(dataset, **changes):
    result = {
        "mapping": {f.name: f.name for f in DATASETS[dataset].fields},
        "length_unit": "m",
        "decimal": ".",
        "date_order": "ISO",
        "coordinate_reference": "Synthetic grid",
        "vertical_datum": "Synthetic datum",
        "references_confirmed": True,
        "synthetic_examples_confirmed": True,
        "template_version": TEMPLATE_VERSION,
    }
    result.update(changes)
    return result


def validated(project, tmp_path, dataset, rows=None, cfg=None, suffix=".csv"):
    source = source_file(tmp_path, dataset, rows, suffix)
    service = project.imports()
    attempt = service.start(source, "Import tester")
    assert attempt["completion_status"] == "loaded", attempt
    return service.validate(
        attempt,
        dataset,
        "CSV" if suffix == ".csv" else "Records",
        cfg or config(dataset),
        "Import tester",
    )


def seed(project, tmp_path, dataset):
    value = validated(project, tmp_path, dataset)
    assert value["ready"], value
    return project.imports().commit(value, "Import tester")


def test_all_datasets_reopen_backup_source_lineage_and_reports(project, tmp_path):
    for dataset in DATASETS:
        activity = seed(project, tmp_path, dataset)
        assert activity.module == "imports"
        assert activity.evidence[0].content_sha256
        record = project.list_imported(dataset)[0]
        lineage = record.payload["lineage"]
        assert lineage["batch_id"] == activity.snapshot.payload["details"]["batch_id"]
        assert lineage["source_row"] == 2
        assert (
            hashlib.sha256(
                project.attachment_path(lineage["attachment_id"]).read_bytes()
            ).hexdigest()
            == lineage["source_sha256"]
        )
        for fmt in ("pdf", "csv", "xlsx"):
            report = project.generate_activity_report(activity.activity_id, format=fmt)
            assert report.manifest.format == fmt
            assert project.export_report(report, None) is None
            destination = project.export_report(report, tmp_path / f"{dataset}.{fmt}")
            assert destination.read_bytes() == report.artifact_path.read_bytes()
            if fmt == "pdf":
                text = " ".join(page.extract_text() for page in PdfReader(destination).pages)
                assert lineage["source_sha256"] in text
                assert "committed" in text and "SYNTHETIC" in text
            else:
                preview = project.imports().preview_export(report)
                assert str(activity.activity_id) in json.dumps(preview)
    assert len(project.list_imported()) == 8
    assert project.list_imported("spt")[0].payload["values"]["status"] == "refusal"
    assert (
        project.list_imported("design_piles")[0].record_id
        != project.list_imported("survey_piles")[0].record_id
    )
    package = project.backup(tmp_path / "imports.ngfpack")
    gateway = LocalProjectGateway(tmp_path / "settings2", create_report_service())
    root = gateway.restore(package, tmp_path / "Restored imports.ngfproj", "Verifier")
    restored = gateway.open(root, "Verifier")
    try:
        assert [r.canonical_json for r in restored.list_imported()] == [
            r.canonical_json for r in project.list_imported()
        ]
        assert len(restored.list_reports()) == 24
    finally:
        restored.close()
    root = project.root
    project.close()
    reopened = gateway.open(root, "Verifier")
    try:
        assert len(reopened.list_imported()) == 8
    finally:
        reopened.close()


@pytest.mark.parametrize(
    "dataset", ["samples", "spt", "soil_intervals", "groundwater", "laboratory", "survey_piles"]
)
def test_missing_foreign_links_block_entire_batch(project, tmp_path, dataset):
    value = validated(project, tmp_path, dataset)
    assert not value["ready"]
    assert any("Missing linked" in error for error in value["rows"][0]["errors"])
    with pytest.raises(ProjectError):
        project.imports().commit(value, "Tester")
    assert not project.list_imported()


def test_duplicates_explicit_exclusion_and_revision_keep_original(project, tmp_path):
    schema = DATASETS["boreholes"]
    rows = [list(schema.example), list(schema.example)]
    value = validated(project, tmp_path, "boreholes", rows)
    assert not value["ready"] and len(value["rows"]) == 2
    cfg = config(
        "boreholes", decisions={"3": {"exclude": True, "reason": "Duplicate source observation"}}
    )
    value = validated(project, tmp_path, "boreholes", rows, cfg)
    assert value["ready"] and value["excluded_count"] == 1
    project.imports().commit(value, "Tester")
    original = project.list_imported()[0]
    old_pdf = project.generate_activity_report(value["activity_id"])
    old_bytes = old_pdf.artifact_path.read_bytes()
    rows[0][1] = "101"
    value = validated(project, tmp_path, "boreholes", rows[:1])
    assert not value["ready"]
    cfg = config(
        "boreholes", decisions={"2": {"action": "revise", "reason": "Survey record correction"}}
    )
    value = validated(project, tmp_path, "boreholes", rows[:1], cfg)
    project.imports().commit(value, "Tester")
    current = project.list_imported()[0]
    assert current.record_id == original.record_id and current.revision == 2
    history = project.import_record_history(current.record_id)
    assert len(history) == 2
    assert json.loads(history[0]["canonical_json"])["values"]["easting"] == "100"
    assert old_pdf.artifact_path.read_bytes() == old_bytes


def test_mixed_units_dates_decimal_and_blank_zero_refusal(project, tmp_path):
    seed(project, tmp_path, "boreholes")
    schema = DATASETS["spt"]
    index = {f.name: i for i, f in enumerate(schema.fields)}
    row = list(schema.example)
    row[index["status"]] = "measured"
    row[index["blows"]] = "0"
    row[index["refusal_note"]] = ""
    row[index["length_unit"]] = "mm"
    row[index["penetration"]] = "150"
    value = validated(project, tmp_path, "spt", [row])
    assert value["ready"]
    assert value["rows"][0]["normalized"]["penetration"] == "0.150"
    assert value["rows"][0]["normalized"]["blows"] == "0"
    row[index["blows"]] = ""
    assert not validated(project, tmp_path, "spt", [row])["ready"]
    row[index["penetration"]] = ""
    row[index["status"]] = "not_tested"
    assert validated(project, tmp_path, "spt", [row])["ready"]
    row[index["length_unit"]] = "ambiguous"
    assert not validated(project, tmp_path, "spt", [row])["ready"]
    bh = list(DATASETS["boreholes"].example)
    bh[0] = "SYN-BH02"
    bh[1] = "1,234"
    bh[4] = "01/02/2026"
    assert not validated(project, tmp_path, "boreholes", [bh])["ready"]
    value = validated(
        project, tmp_path, "boreholes", [bh], config("boreholes", decimal=",", date_order="DMY")
    )
    assert value["ready"]
    assert value["rows"][0]["normalized"]["date"] == "2026-02-01"
    assert value["rows"][0]["normalized"]["easting"] == "1.234"
    assert not validated(
        project, tmp_path, "boreholes", [bh], config("boreholes", coordinate_reference="Unresolved")
    )["ready"]


def test_intervals_missing_fields_and_mapping(project, tmp_path):
    seed(project, tmp_path, "boreholes")
    row = list(DATASETS["soil_intervals"].example)
    row[3] = "0"
    assert not validated(project, tmp_path, "soil_intervals", [row])["ready"]
    row[3] = "1.5"
    other = list(row)
    other[0], other[2], other[3] = "SYN-I02", "1", "2"
    assert not validated(project, tmp_path, "soil_intervals", [row, other])["ready"]
    cfg = config("boreholes", mapping={"record_id": "record_id"})
    assert "Map required field" in str(validated(project, tmp_path, "boreholes", cfg=cfg)["errors"])


def test_interval_sweep_matches_independent_pairwise_overlap(project, tmp_path):
    import random
    from decimal import Decimal

    seed(project, tmp_path, "boreholes")
    randomizer = random.Random(10)
    spans = [(0, 100), (100, 101), (101, 102)] + [
        (start := randomizer.randrange(110, 200), start + randomizer.randrange(1, 10))
        for _ in range(80)
    ]
    raw = []
    for index, (top, bottom) in enumerate(spans):
        row = list(DATASETS["soil_intervals"].example)
        row[0], row[2], row[3] = f"SYN-I{index}", str(top), str(bottom)
        raw.append(row)
    result = validated(project, tmp_path, "soil_intervals", raw)
    for index, row in enumerate(result["rows"]):
        top, bottom = map(Decimal, map(str, spans[index]))
        expected = any(
            max(top, Decimal(other[0])) < min(bottom, Decimal(other[1]))
            for j, other in enumerate(spans)
            if j != index
        )
        assert any("Overlapping" in error for error in row["errors"]) == expected


def test_cancel_rollback_and_stale_confirmation(project, tmp_path):
    value = validated(project, tmp_path, "boreholes")
    with pytest.raises(OperationCancelled):
        project.imports().commit(value, "Tester", cancelled=lambda: True)
    assert not project.list_imported()

    def fault(phase):
        if phase == "import_row_saved":
            raise OSError("Synthetic interrupted/disk-full commit")

    project.fault = fault
    with pytest.raises(OSError):
        project.imports().commit(value, "Tester")
    assert not project.list_imported()
    assert any(a.activity_type == "import_failed" for a in project.activities())
    project.fault = lambda _: None
    basis = project.read_record("design_basis")
    project.save_record(basis.key, basis.kind, basis.payload, basis.revision, "Tester")
    with pytest.raises(StaleRevision):
        project.imports().commit(value, "Tester")


def test_template_csv_metadata_and_interrupted_attempt(project, tmp_path):
    source = project.imports().template("boreholes", tmp_path / "Versioned template.csv")
    with source.open("a", encoding="utf-8", newline="") as stream:
        csv.writer(stream).writerow(DATASETS["boreholes"].example)
    attempt = project.imports().start(source, "Tester")
    value = project.imports().validate(attempt, "boreholes", "CSV", config("boreholes"), "Tester")
    assert value["ready"] and value["rows"][0]["row"] > 2
    root = project.root
    project.close()  # Simulates abandoned wizard state; no commit was requested.
    gateway = LocalProjectGateway(tmp_path / "settings", create_report_service())
    reopened = gateway.open(root, "Tester")
    try:
        assert not reopened.list_imported()
        assert any(a.activity_type == "import_interrupted" for a in reopened.activities())
    finally:
        reopened.close()


@pytest.mark.parametrize("format", ["csv", "xlsx"])
def test_supplement_cancellation_and_renderer_failure_preserve_register(
    project, tmp_path, monkeypatch, format
):
    value = validated(project, tmp_path, "boreholes")
    previous = tuple(project.list_reports())
    with pytest.raises((OperationCancelled, ReportCancelled)) as caught:
        project.generate_activity_report(
            value["activity_id"], cancelled=lambda: True, format=format
        )
    assert "cancel" in str(caught.value).lower()
    assert tuple(project.list_reports()) == previous
    import geopy_lepro.infrastructure.reporting.renderers.import_tables as renderer

    def interrupted(path, *args):
        Path(path).write_bytes(b"Incomplete artifact, never registered")
        raise OSError("Synthetic interrupted render")

    monkeypatch.setattr(renderer, "write_tables", interrupted)
    with pytest.raises(OSError):
        project.generate_activity_report(value["activity_id"], format=format)
    assert tuple(project.list_reports()) == previous
    assert not list((project.root / "reports").glob(".pending-*"))


@pytest.mark.parametrize("content", [b'"unterminated', b"a,a\n1,2", b"a,b\n1,2,3", b"\xff\xfe"])
def test_malformed_files_reportable_without_entity_writes(project, tmp_path, content):
    path = tmp_path / "malformed.csv"
    path.write_bytes(content)
    attempt = project.imports().start(path, "Tester")
    if attempt["completion_status"] == "loaded":
        value = project.imports().validate(
            attempt, "boreholes", "CSV", config("boreholes"), "Tester"
        )
        assert not value["ready"]
    else:
        assert attempt["completion_status"] == "failed"
    activity = next(a for a in project.activities() if a.module == "imports")
    assert project.generate_activity_report(activity.activity_id).artifact_path.is_file()
    assert not project.list_imported()


def test_xlsx_sheet_formulas_external_links_and_macro_rejection(project, tmp_path):
    value = validated(project, tmp_path, "boreholes", suffix=".xlsx")
    assert value["ready"]
    row = list(DATASETS["boreholes"].example)
    row[1] = "=1+2"
    value = validated(project, tmp_path, "boreholes", [row], suffix=".xlsx")
    assert not value["ready"] and "formula/error" in str(value["rows"])
    source = source_file(tmp_path, "boreholes", suffix=".xlsx")
    with zipfile.ZipFile(source, "a") as archive:
        archive.writestr("xl/vbaProject.bin", "SYNTHETIC macro bytes, never execute")
    assert project.imports().start(source, "Tester")["completion_status"] == "failed"
    source = source_file(tmp_path, "boreholes", suffix=".xlsx")
    book = load_workbook(source)
    book.active["A2"].hyperlink = "https://example.com/never-follow"
    book.save(source)
    book.close()
    assert project.imports().start(source, "Tester")["completion_status"] == "failed"


def test_profiles_templates_export_injection_and_failure(project, tmp_path, monkeypatch):
    service = project.imports()
    service.save_profile("Synthetic boreholes", "boreholes", config("boreholes"), "Tester")
    assert "Synthetic boreholes" in service.profiles()
    assert service.profiles()["Synthetic boreholes"]["config"]["references_confirmed"] is False
    for dataset in DATASETS:
        for suffix in (".csv", ".xlsx"):
            assert service.template(dataset, tmp_path / f"template-{dataset}{suffix}").is_file()
    assert service.template("boreholes", None) is None
    rows = [list(DATASETS["boreholes"].example)]
    rows[0][5] = "=DANGEROUS()"
    value = validated(project, tmp_path, "boreholes", rows)
    for fmt in ("csv", "xlsx"):
        report = project.generate_activity_report(value["activity_id"], format=fmt)
        preview = service.preview_export(report)
        assert "=DANGEROUS()" in json.dumps(preview)
        if fmt == "xlsx":
            book = load_workbook(report.artifact_path, data_only=False)
            assert all(cell.data_type != "f" for sheet in book for row in sheet for cell in row)
            book.close()
        destination = tmp_path / f"previous.{fmt}"
        destination.write_bytes(b"previous valid external content")
        import geopy_lepro.infrastructure.reporting.artifact_registry as registry

        with monkeypatch.context() as patch:
            patch.setattr(
                registry.os,
                "replace",
                lambda *args: (_ for _ in ()).throw(PermissionError("Denied")),
            )
            with pytest.raises(PermissionError):
                project.export_report(report, destination)
        assert destination.read_bytes() == b"previous valid external content"
