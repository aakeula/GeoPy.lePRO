"""Real Qt import sequence, issue resolution, persistence and report actions."""

import csv
import time

import pytest
from PySide6.QtCore import QCoreApplication, QEvent
from PySide6.QtWidgets import QComboBox, QDialog, QFileDialog, QLineEdit

from geopy_lepro.application.imports.schema import DATASETS
from geopy_lepro.infrastructure.persistence.projects import LocalProjectGateway
from geopy_lepro.infrastructure.reporting import create_report_service
from geopy_lepro.presentation.desktop.app import ReportPreview, create_application
from geopy_lepro.presentation.desktop.import_records import ImportedRecordsPanel
from geopy_lepro.presentation.desktop.import_wizard import ImportWizard, TablePreview


def settle(wizard, timeout=20):
    app = create_application([])
    until = time.monotonic() + timeout
    while time.monotonic() < until:
        app.processEvents()
        if wizard.worker is None:
            app.processEvents()
            return
        time.sleep(0.01)
    raise AssertionError("Import worker did not finish")


@pytest.fixture
def project(tmp_path):
    app = create_application([])
    gateway = LocalProjectGateway(tmp_path / "settings", create_report_service())
    session = gateway.create(
        tmp_path / "SYN-UI.ngfproj",
        {"name": "Synthetic UI import", "code": "SYN-UI", "synthetic": True},
        "UI tester",
    )
    yield session
    session.close()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    app.processEvents()


def input_file(tmp_path, dataset, duplicate=False):
    schema = DATASETS[dataset]
    path = tmp_path / (dataset + ".csv")
    with path.open("w", newline="", encoding="utf-8") as stream:
        csv.writer(stream).writerows(
            [
                [f.name for f in schema.fields],
                schema.example,
                *([schema.example] if duplicate else []),
            ]
        )
    return path


def to_validation(wizard, path):
    wizard.show()
    wizard.file_path.setText(str(path))
    wizard.next_button.click()
    settle(wizard)
    assert wizard.stack.currentIndex() == 1, wizard.status.text()
    wizard.next_button.click()
    assert wizard.stack.currentIndex() == 2
    wizard.next_button.click()
    assert wizard.stack.currentIndex() == 3
    for key, value in {"length_unit": "m", "decimal": ".", "date_order": "ISO"}.items():
        wizard.options[key].setCurrentText(value)
    wizard.options["coordinate_reference"].setText("Synthetic local grid")
    wizard.options["vertical_datum"].setText("Synthetic datum")
    wizard.reference_confirmed.setChecked(True)
    wizard.next_button.click()
    settle(wizard)
    assert wizard.stack.currentIndex() == 4
    assert "Original" in wizard.preview_table.horizontalHeaderItem(2).text()
    wizard.next_button.click()
    settle(wizard)
    assert wizard.stack.currentIndex() == 5


def test_complete_eight_dataset_journey_and_reports(project, tmp_path, monkeypatch):
    for dataset in DATASETS:
        wizard = ImportWizard(project, "UI tester", dataset)
        to_validation(wizard, input_file(tmp_path, dataset))
        assert wizard.validation["ready"], wizard.validation
        wizard.next_button.click()
        assert wizard.stack.currentIndex() == 6
        wizard.confirm_commit.setChecked(True)
        wizard.next_button.click()
        settle(wizard)
        assert wizard.committed, wizard.status.text()
        if dataset in {"boreholes", "spt", "design_piles", "survey_piles"}:
            for fmt in ("pdf", "csv", "xlsx"):
                wizard.report_format.setCurrentText(fmt)
                wizard.generate_button.click()
                settle(wizard)
                assert wizard.report is not None
                if fmt == "pdf":
                    preview = ReportPreview(wizard.report.preview_path, wizard)
                    assert preview.document.pageCount() > 0
                    preview.document.close()
                    preview.close()
                else:
                    monkeypatch.setattr(TablePreview, "exec", lambda _: QDialog.DialogCode.Accepted)
                    wizard.preview_button.click()
                target = tmp_path / f"UI-{dataset}.{fmt}"
                monkeypatch.setattr(
                    QFileDialog, "getSaveFileName", lambda *args, p=target: (str(p), "")
                )
                wizard.save_button.click()
                settle(wizard)
                assert target.read_bytes() == wizard.report.artifact_path.read_bytes()
        wizard.reject()
        wizard.deleteLater()
        panel = ImportedRecordsPanel(project, "UI tester", DATASETS[dataset].route, lambda: None)
        panel.dataset.setCurrentIndex(panel.dataset.findData(dataset))
        panel.populate()
        assert panel.table.rowCount() == 1
        assert panel.table.item(0, 0).text() == DATASETS[dataset].example[0]
        panel.deleteLater()


def test_duplicate_resolution_cancel_and_report_dialog_cancel(project, tmp_path, monkeypatch):
    wizard = ImportWizard(project, "UI tester")
    to_validation(wizard, input_file(tmp_path, "boreholes", duplicate=True))
    assert not wizard.validation["ready"]

    def exclude(dialog):
        dialog.findChildren(QComboBox)[0].setCurrentIndex(2)
        dialog.findChildren(QLineEdit)[-1].setText("Synthetic duplicate excluded deliberately")
        return QDialog.DialogCode.Accepted

    monkeypatch.setattr(QDialog, "exec", exclude)
    wizard.resolve_row(1)
    wizard.run_validation()
    settle(wizard)
    assert wizard.validation["ready"]
    assert wizard.validation["excluded_count"] == 1
    wizard.validation_reports()
    wizard.generate_button.click()
    settle(wizard)
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *args: ("", ""))
    before = list(tmp_path.glob("*.pdf"))
    wizard.save_button.click()
    assert list(tmp_path.glob("*.pdf")) == before
    wizard.reject()
    assert not project.list_imported()
    assert any(a.activity_type == "import_cancelled" for a in project.activities())
    wizard.deleteLater()


def test_xlsx_template_selected_sheet_and_saved_mapping(project, tmp_path):
    path = project.imports().template("boreholes", tmp_path / "Synthetic template.xlsx")
    wizard = ImportWizard(project, "UI tester")
    wizard.file_path.setText(str(path))
    wizard.show()
    wizard.advance()
    settle(wizard)
    wizard.sheet.setCurrentText("Synthetic examples")
    wizard.advance()
    assert wizard.stack.currentIndex() == 1  # explicit example consent required
    wizard.examples_confirmed.setChecked(True)
    wizard.advance()
    assert wizard.stack.currentIndex() == 2
    wizard.profile_name.setText("Synthetic template mapping")
    wizard.save_profile()
    settle(wizard)
    assert "Synthetic template mapping" in project.imports().profiles()
    wizard.reject()
    wizard.deleteLater()
