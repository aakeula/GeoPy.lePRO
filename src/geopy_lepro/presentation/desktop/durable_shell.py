"""Project controller: widgets call application ports, never SQL or file adapters."""

from pathlib import Path
from threading import Event
from uuid import uuid4

from PySide6.QtCore import QTimer, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QFileDialog,
    QLabel,
    QListWidget,
    QMessageBox,
    QPushButton,
    QScrollArea,
)

from geopy_lepro import PRODUCT_NAME, __version__
from geopy_lepro.application.projects.contracts import OperationCancelled, ProjectGateway
from geopy_lepro.application.reports.contracts import ReportCancelled

from .construction_widgets import ConstructionWorkspace
from .design_widgets import DesignWorkspace
from .import_records import ImportedRecordsPanel
from .import_wizard import ImportWizard
from .investigation_widgets import GroundModelWorkspace, InvestigationWorkspace, preview_artifact
from .pages.demo_page import DemoModulePage
from .project_widgets import (
    AttachmentsPage,
    NewProjectDialog,
    ProjectDetailsPage,
    ProjectReportsPage,
    StorageTask,
)
from .quality_widgets import QualityWorkspace
from .shell import ShellWindow
from .static_test_widgets import StaticTestWorkspace


class DurableShellWindow(ShellWindow):
    def __init__(self, service, report_root, generate, gateway: ProjectGateway, parent=None):

        self.session = None

        self.gateway = gateway

        self.pending = {}

        self.records = {}

        self.loading = False

        self.io_worker = None

        self._automatic_backup_running = False

        self._after_backup_task = None

        self.author = "Local operator (unverified)"

        self.last_report = None

        self.saved_copy = None

        self.cancel_event = Event()

        self._closing = False

        super().__init__(service, report_root, generate, parent)

        self.setWindowTitle(f"{PRODUCT_NAME} · Durable draft projects")

        self.autosave_timer = QTimer(self)

        self.autosave_timer.setSingleShot(True)

        self.autosave_timer.setInterval(900)

        self.autosave_timer.timeout.connect(self.save_drafts)

        self.backup_timer = QTimer(self)

        self.backup_timer.setInterval(60000)

        self.backup_timer.timeout.connect(self.automatic_backup)

        self.backup_timer.start()

        self.autosave = QCheckBox("Draft autosave")

        self.autosave.setChecked(True)

        self.autosave.toggled.connect(self._autosave_changed)

        self.toolbar.insertWidget(self.toolbar.actions()[0], self.autosave)

        self.save_button = QPushButton("Save drafts")

        self.save_button.clicked.connect(self.save_drafts)

        self.toolbar.addWidget(self.save_button)

        self.start.new_button.setEnabled(True)

        self.start.new_button.setToolTip("Create a local versioned .ngfproj project")

        self.start.new_button.clicked.connect(self.new_project)

        self.start.open_button.setEnabled(True)

        self.start.open_button.setToolTip("Open an existing local .ngfproj directory")

        self.start.open_button.clicked.connect(self.open_project)

        self.start.restore_button.setEnabled(True)

        self.start.restore_button.setToolTip(
            "Verify and restore .ngfpack into a new project directory"
        )

        self.start.restore_button.clicked.connect(self.restore_project)

        for label in self.start.findChildren(QLabel):
            if label.text().startswith("Not implemented · New"):
                label.setText(
                    "New / Open / Restore use durable local storage. A project permits "
                    "one writable session. Backups restore into a new directory."
                )

            elif label.text().startswith("No real recent projects"):
                label.setText("Double-click an available project below to reopen its saved drafts.")

            elif "Prompt 2 interface shell" in label.text():
                label.setText(f"Version {__version__} · Local / offline · Draft project storage")

        self.recent_list = QListWidget()

        self.recent_list.setAccessibleName("Recent projects; double click to open")

        self.recent_list.setMaximumHeight(140)

        self.start.widget().layout().insertWidget(
            self.start.widget().layout().count() - 2, self.recent_list
        )

        self.recent_list.itemDoubleClicked.connect(self.open_recent)

        file_menu = self.menus["File"]

        for action in file_menu.actions():
            text = action.text()

            for prefix, callback in (
                ("New Project", self.new_project),
                ("Open Project", self.open_project),
                ("Open Recent", self.show_start),
                ("Save Project", self.save_drafts),
            ):
                if text.startswith(prefix):
                    action.setText(prefix)

                    action.setEnabled(True)

                    action.setToolTip("Local draft project storage")

                    action.triggered.connect(callback)

        self._action("Close project", self.close_project, file_menu)

        self._action("Manual backup...", self.manual_backup, file_menu)

        self._action("Export .ngfpack...", lambda: self.manual_backup(exchange=True), file_menu)

        self._action("Restore / import .ngfpack...", self.restore_project, file_menu)

        self._action(
            "Reload saved project (discard pending edits)...", self.reload_project, file_menu
        )

        self.refresh_recent()

        self.import_action = self._action(
            "Import recorded data...", self.open_import_wizard, file_menu, "Ctrl+Shift+I"
        )

        for action in self.toolbar.actions():
            if action.text().startswith("Import"):
                action.setEnabled(True)

                action.setToolTip("Import CSV/XLSX recorded data into an open project")

                action.triggered.connect(self.open_import_wizard)

    def open_import_wizard(self):

        if not self.session or self.io_worker:
            self.statusBar().showMessage(
                "Open a project and finish pending storage work before importing.", 6000
            )

            return

        def show():

            wizard = ImportWizard(self.session, self.author, parent=self)

            wizard.changed.connect(self._refresh_lists)

            wizard.exec()

            for page in self.pages.values():
                if hasattr(page, "imported_panel"):
                    page.imported_panel.populate()

            self._refresh_lists()

        self._leave(show)

    def refresh_recent(self):

        self.recent_entries = self.gateway.recent_projects()

        self.recent_list.clear()

        for entry in self.recent_entries:
            suffix = "" if entry["available"] else " · MISSING"

            self.recent_list.addItem(f"{entry['path']}{suffix}")

    def open_recent(self, _item):

        index = self.recent_list.currentRow()

        if index >= 0:
            self.open_path(Path(self.recent_entries[index]["path"]))

    def _autosave_changed(self, enabled):

        if enabled and self.pending:
            self.autosave_timer.start()

        elif not enabled:
            self.autosave_timer.stop()

    def _task(self, function, success=None, quiet=False):

        if self.io_worker is not None:
            if self._automatic_backup_running and self._after_backup_task is None:
                self._after_backup_task = (function, success, quiet)

                self.statusBar().showMessage("Action queued until automatic backup finishes.", 5000)

                return True

            self.statusBar().showMessage("Wait for the current storage operation to finish.", 5000)

            return False

        automatic = self._automatic_backup_running

        worker = StorageTask(function, self)

        self.io_worker = worker

        self.job_progress.show()

        def resume_foreground():

            if automatic:
                self._automatic_backup_running = False

                queued, self._after_backup_task = self._after_backup_task, None

                if queued:
                    self._task(*queued)

        def completed(value):

            self.io_worker = None

            self.job_progress.hide()

            if success:
                try:
                    success(value)

                except Exception as error:
                    failed(error)

            resume_foreground()

        def failed(error):

            self.io_worker = None

            self.job_progress.hide()

            if getattr(self, "project_reports", None) is not None:
                self.project_reports.cancel_button.setEnabled(False)

            if isinstance(error, (OperationCancelled, ReportCancelled)):
                self.statusBar().showMessage(
                    "Cancelled · Previous saved artifacts preserved.", 8000
                )

            else:
                if self.pending:
                    self.save_state.setText("SAVE FAILED · Draft edits retained  ")

                    self.save_state.setToolTip(str(error))

                message = f"{type(error).__name__}: {error}"

                self.statusBar().showMessage(message, 15000)

                if not quiet:
                    QMessageBox.warning(
                        self,
                        "Operation failed · previous saved state preserved",
                        message + "\nPending form edits have not been discarded. "
                        "Resolve the problem and retry; reload before retrying a stale form.",
                    )

            resume_foreground()

        worker.completed.connect(completed)

        worker.failed.connect(failed)

        worker.finished.connect(worker.deleteLater)

        worker.start()

        return True

    def _leave(self, callback):

        if self.io_worker is not None:
            self.statusBar().showMessage(
                "A storage operation is running; try again when it finishes."
            )

            return

        if self.dirty:
            choice = QMessageBox.question(
                self,
                "Unsaved draft changes",
                "Save pending draft changes before continuing?",
                QMessageBox.StandardButton.Save
                | QMessageBox.StandardButton.Discard
                | QMessageBox.StandardButton.Cancel,
                QMessageBox.StandardButton.Save,
            )

            if choice == QMessageBox.StandardButton.Cancel:
                return

            if choice == QMessageBox.StandardButton.Save:
                if self.session:
                    self.save_drafts(on_done=lambda: self._leave(callback))

                return

            self.autosave_timer.stop()

            self.pending.clear()

            self.dirty = False

            if self.session:
                self.attach_session(self.session)

        callback()

    def _release(self, callback):

        if self.session:
            old = self.session

            def done(_):

                self.session = None

                self._detach_workspace()

                self.show_start()

                callback()

            self._task(old.close, done)

        else:
            callback()

    def _detach_workspace(self):

        self.last_report = None

        self.saved_copy = None

        self.records.clear()

        for route in self.page_specs:
            old = self.pages.get(route)

            if old is not None:
                self.page_stack.removeWidget(old)

                old.deleteLater()

            self.pages[route] = None

        self._replace_page("reports", self.report_scroll)

        self.project_reports = None

        self.active_route = "overview"

        self.findChild(QLabel, "syntheticBanner").setText(
            "SYNTHETIC WORKSPACE · Temporary demonstration only; no project open."
        )

        self.findChild(QLabel, "sidebarCaption").setText("SYN-001\nSynthetic workspace")

        self.setWindowTitle(f"{PRODUCT_NAME} · Durable draft projects")

    def new_project(self):

        def choose():

            dialog = NewProjectDialog(self)

            if dialog.exec() == QDialog.DialogCode.Accepted:
                path, metadata, author = dialog.values()

                self.author = author

                self._release(
                    lambda: self._task(
                        lambda: self.gateway.create(path, metadata, author), self.attach_session
                    )
                )

        self._leave(choose)

    def open_project(self):

        folder = QFileDialog.getExistingDirectory(self, "Open .ngfproj project directory")

        if folder:
            self.open_path(Path(folder))

    def open_path(self, path):

        self._leave(
            lambda: self._release(
                lambda: self._task(
                    lambda: self.gateway.open(path, self.author), self.attach_session
                )
            )
        )

    def reload_project(self):

        if self.session:
            self.open_path(self.session.root)

    def close_project(self):

        def closed():

            self.pending.clear()

            self.records.clear()

            self.dirty = False

            self.save_state.setText("No project open  ")

            self.show_start()

            self.refresh_recent()

        self._leave(lambda: self._release(closed))

    def _replace_page(self, route, page):

        old = self.pages.get(route)

        if old is not None:
            self.page_stack.removeWidget(old)

            if old is not self.report_scroll:
                old.deleteLater()

        self._add_page(route, page)

    def attach_session(self, session):

        self.session = session

        self.last_report = None

        self.saved_copy = None

        self.records = {record.key: record for record in session.list_records()}

        self.pending.clear()

        self.dirty = False

        for route in self.page_specs:
            old = self.pages.get(route)

            if old:
                self.page_stack.removeWidget(old)

                old.deleteLater()

            self.pages[route] = None

        project = self.records["project"].payload

        self.project_page = ProjectDetailsPage(
            project, self.records["design_basis"].payload, session.backup_settings()
        )

        self.project_page.changed.connect(self.stage_details)

        self.project_page.backup_settings_requested.connect(self.configure_backups)

        self.project_page.backup_requested.connect(self.manual_backup)

        self.project_page.export_requested.connect(lambda: self.manual_backup(exchange=True))

        self.project_page.auto_backup_requested.connect(lambda: self.automatic_backup(force=True))

        self._replace_page("project", self.project_page)

        self.files_page = AttachmentsPage()

        self.files_page.add_requested.connect(self.add_attachment)

        self.files_page.copy_requested.connect(self.copy_attachment)

        self._replace_page("audit", self.files_page)

        self.project_reports = ProjectReportsPage()

        self.project_reports.generate_requested.connect(self.generate_activity)

        self.project_reports.preview_requested.connect(self.preview_report)

        self.project_reports.save_requested.connect(self.save_report)

        self.project_reports.csv_requested.connect(self.save_csv)

        self.project_reports.cancel_button.clicked.connect(self.cancel_event.set)

        self.project_reports.open_button.clicked.connect(self.open_saved_copy)

        self.project_reports.folder_button.clicked.connect(
            lambda: (
                QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.saved_copy.parent)))
                if self.saved_copy
                else None
            )
        )

        self._replace_page("reports", self.project_reports)

        self._wire_reports(self.project_page.report_actions, "project")

        self._refresh_lists()

        self.refresh_recent()

        self.setWindowTitle(f"{PRODUCT_NAME} · {project['name']} · Draft")

        self.findChild(QLabel, "syntheticBanner").setText(
            ("SYNTHETIC PROJECT · " if project.get("synthetic") else "DRAFT PROJECT · ")
            + "Saved records only; no production engineering calculations or approval."
        )

        self.findChild(QLabel, "sidebarCaption").setText(f"{project['code']}\n{project['name']}")

        self.save_state.setText("Draft saved · Not approved  ")

        self.active_route = "project"

        super().open_demo()

    def open_validation_workspace(self):

        if not self.session:
            QMessageBox.information(self, "Validation & Reviews", "Open or create a project first.")

            return

        from .validation_widgets import ValidationWorkspace

        dialog = QDialog(self)

        dialog.setWindowTitle("GeoPy.lePRO · Validation & Reviews")
        dialog.setModal(True)

        dialog.resize(1200, 850)

        from PySide6.QtWidgets import QVBoxLayout

        layout = QVBoxLayout(dialog)

        scroll = QScrollArea()

        scroll.setWidgetResizable(True)

        self.validation_workspace = ValidationWorkspace(
            self.session, self.author, self._task, self._refresh_lists
        )

        scroll.setWidget(self.validation_workspace)

        layout.addWidget(scroll)

        self.validation_dialog = dialog

        dialog.show()

    def _get_page(self, route):

        fresh = self.pages.get(route) is None

        page = super()._get_page(route)

        if fresh and self.session and isinstance(page, DemoModulePage):
            self.loading = True

            record = self.records.get(f"draft:{route}")

            data = record.payload if record else {}

            if not self.records["project"].payload.get("synthetic") and not record:
                data = {
                    "rows": [["DRAFT-001"] + [""] * (len(page.spec.headers) - 1)],
                    "quantity": "",
                    "notes": "",
                }

            if data:
                model = page.records.model

                model.beginResetModel()

                model.rows = [list(row) for row in data["rows"]]

                model.endResetModel()

                model.undo_stack.clear()

                page.quantity.edit.setText(data.get("quantity", ""))

                page.notes.setText(data.get("notes", ""))

            page.row_ids = data.get("row_ids", [str(uuid4()) for _ in page.records.model.rows])

            page.notes.setPlaceholderText("Draft note · saved with this module")

            for label in page.findChildren(QLabel):
                if "Session edits are not an audit trail" in label.text():
                    label.setText(
                        "Persisted drafts have UUIDs and revision history. "
                        "See Reports for saved activity snapshots; review is Draft."
                    )

                elif "There are no attached source documents" in label.text():
                    label.setText(
                        "Illustrative references only. Real originals are managed in Audit & Files."
                    )

            self._wire_reports(page.report_actions, f"draft:{route}")

            if route == "monitoring":
                from .monitoring_widgets import MonitoringWorkspace
                page.workflow = MonitoringWorkspace(
                    self.session, self.author, self._task, self._refresh_lists
                )
                scroll = QScrollArea()
                scroll.setWidgetResizable(True)
                scroll.setWidget(page.workflow)
                page.tabs.insertTab(0, scroll, "Offline monitoring workspace")
                page.tabs.setCurrentIndex(0)
                for index in range(1, page.tabs.count()):
                    page.tabs.setTabVisible(index, False)
                page.report_actions.hide()

            if route in {"investigation", "design", "quality"}:
                page.imported_panel = ImportedRecordsPanel(
                    self.session, self.author, route, self._refresh_lists
                )

                page.tabs.insertTab(0, page.imported_panel, "Imported records")

                page.tabs.setCurrentIndex(0)

            if route in {"ground", "investigation", "design", "construction", "testing", "quality"}:
                workspace = (
                    QualityWorkspace
                    if route == "quality"
                    else GroundModelWorkspace
                    if route == "ground"
                    else (
                        StaticTestWorkspace
                        if route == "testing"
                        else ConstructionWorkspace
                        if route == "construction"
                        else DesignWorkspace
                        if route == "design"
                        else InvestigationWorkspace
                    )
                )

                page.workflow = workspace(
                    self.session, self.author, self._task, self._refresh_lists
                )

                page.workflow.setMinimumHeight(1150)

                scroll = QScrollArea()

                scroll.setWidgetResizable(True)

                scroll.setWidget(page.workflow)

                page.tabs.insertTab(
                    0,
                    scroll,
                    "As-built QA/QC workspace"
                    if route == "quality"
                    else "Ground-model workspace"
                    if route == "ground"
                    else (
                        "Static-test workspace"
                        if route == "testing"
                        else "Construction workspace"
                        if route == "construction"
                        else "Pile-design workspace"
                        if route == "design"
                        else "Investigation workflow"
                    ),
                )

                if route == "testing":
                    from .pit_widgets import PitWorkspace

                    page.pit_workflow = PitWorkspace(
                        self.session, self.author, self._task, self._refresh_lists
                    )

                    pit_scroll = QScrollArea()

                    pit_scroll.setWidgetResizable(True)

                    pit_scroll.setWidget(page.pit_workflow)

                    page.tabs.insertTab(1, pit_scroll, "Experimental low-strain PIT")

                if route == "design":
                    from .settlement_widgets import SettlementWorkspace

                    page.settlement_workflow = SettlementWorkspace(
                        self.session, self.author, self._task, self._refresh_lists
                    )

                    settlement_scroll = QScrollArea()

                    settlement_scroll.setWidgetResizable(True)

                    settlement_scroll.setWidget(page.settlement_workflow)

                    page.tabs.insertTab(1, settlement_scroll, "Experimental load-settlement")
                    from .group_widgets import GroupWorkspace
                    page.group_workflow = GroupWorkspace(
                        self.session, self.author, self._task, self._refresh_lists
                    )
                    group_scroll = QScrollArea()
                    group_scroll.setWidgetResizable(True)
                    group_scroll.setWidget(page.group_workflow)
                    page.tabs.insertTab(2, group_scroll, "Experimental pile groups")
                    from .structural_widgets import StructuralWorkspace
                    page.structural_workflow = StructuralWorkspace(
                        self.session, self.author, self._task, self._refresh_lists
                    )
                    structural_scroll = QScrollArea()
                    structural_scroll.setWidgetResizable(True)
                    structural_scroll.setWidget(page.structural_workflow)
                    page.tabs.insertTab(3, structural_scroll, "Experimental RC sections")


                page.tabs.setCurrentIndex(0)

            self.loading = False

        if hasattr(page, "workflow"):
            page.workflow.refresh()

        return page

    def stage_details(self, key, values):

        if not self.session or self.loading:
            return

        record = self.records[key]

        payload = {**record.payload, **values}

        self.stage(key, record.kind, payload)

    def stage(self, key, kind, payload, units="SI"):

        record = self.records.get(key)

        self.pending[key] = {
            "key": key,
            "kind": kind,
            "payload": payload,
            "expected_revision": record.revision if record else 0,
            "units": units,
        }

        self.dirty = True

        self.save_state.setText("Unsaved draft changes  ")

        if self.autosave.isChecked():
            self.autosave_timer.start()

        self._refresh_status()

    def mark_dirty(self):

        if self.loading:
            return

        if not self.session:
            super().mark_dirty()

            return

        page = self.pages[self.active_route]

        if isinstance(page, DemoModulePage):
            rows = [list(row) for row in page.records.model.rows]

            self.stage(
                f"draft:{self.active_route}",
                "module_draft",
                {
                    "rows": rows,
                    "headers": list(page.spec.headers),
                    "quantity": page.quantity.edit.text(),
                    "notes": page.notes.text(),
                    "unit": page.spec.unit,
                    "row_ids": page.row_ids,
                    "synthetic": self.records["project"].payload.get("synthetic", False),
                },
                page.spec.unit,
            )

    def save_drafts(self, _checked=False, on_done=None):

        self.autosave_timer.stop()

        if not self.session or not self.pending:
            if on_done:
                on_done()

            return

        if self.io_worker:
            if self.autosave.isChecked():
                self.autosave_timer.start()

            return

        entries = list(self.pending.values())

        session = self.session

        self.save_state.setText("Saving drafts...  ")

        def saved(records):

            for entry, record in zip(entries, records, strict=True):
                self.records[record.key] = record

                current = self.pending.get(record.key)

                if current == entry:
                    self.pending.pop(record.key)

                elif current:
                    current["expected_revision"] = record.revision

            self.dirty = bool(self.pending)

            self.save_state.setText(
                "Unsaved new edits  " if self.dirty else "Draft saved · Not approved  "
            )

            self._refresh_lists()

            self._refresh_status()

            if self.pending and self.autosave.isChecked():
                self.autosave_timer.start()

            if on_done and not self.pending:
                on_done()

        self._task(lambda: session.save_many(entries, self.author), saved, quiet=True)

    def _refresh_lists(self):

        if not self.session:
            return

        self.files_page.populate(self.session.attachments())

        self.project_reports.populate(self.session.activities(), self.session.list_reports())

        for page in self.pages.values():
            if hasattr(page, "report_actions"):
                self._update_report_actions(page.report_actions)

    def _wire_reports(self, controls, key):

        controls.record_key = key

        controls.buttons[0].clicked.connect(lambda: self.generate_for_key(key))

        controls.buttons[1].clicked.connect(lambda: self.preview_report(self.last_report))

        controls.buttons[2].clicked.connect(lambda: self.save_report(self.last_report))

        self._update_report_actions(controls)

    def _update_report_actions(self, controls):

        key = controls.record_key

        controls.buttons[0].setEnabled(key in self.records)

        for button in controls.buttons:
            button.setToolTip("Activity summary of saved records; no engineering calculation")

        controls.buttons[1].setEnabled(self.last_report is not None)

        controls.buttons[2].setEnabled(self.last_report is not None)

        controls.notice.setText(
            "Saved draft activity summary only · Unsaved form edits are excluded. "
            "Preview / Save As use the most recently generated summary."
        )

    def generate_for_key(self, key):

        if self.session and key in self.records:
            entity = self.records[key].record_id

            activities = self.session.activities()

            activity = next((item for item in activities if entity in item.entity_ids), None)

            if activity:
                self.generate_activity(activity.activity_id)

    def generate_activity(self, activity_id):

        if not self.session or self.io_worker:
            return

        self.cancel_event.clear()

        self.project_reports.cancel_button.setEnabled(True)

        def generated(report):

            self.last_report = report

            self.project_reports.cancel_button.setEnabled(False)

            self._refresh_lists()

            self.statusBar().showMessage(
                f"{report.manifest.format.upper()} registered · "
                f"{report.manifest.activity.review_status.value} / "
                f"{report.manifest.activity.freshness_status.value}",
                8000,
            )

        format = self.project_reports.format.currentText()

        self._task(
            lambda: self.session.generate_activity_report(
                activity_id, self.cancel_event.is_set, format
            ),
            generated,
        )

    def preview_report(self, report):

        if report:
            preview_artifact(report, self.session, self)

    def save_report(self, report):

        if not report or not self.session:
            return

        destination, _ = QFileDialog.getSaveFileName(
            self,
            "Save activity artifact As",
            report.manifest.artifact_name,
            f"{report.manifest.format.upper()} (*.{report.manifest.format})",
        )

        if destination:
            self._task(
                lambda: self.session.export_report(report, Path(destination)), self._copy_saved
            )

    def _copy_saved(self, path):

        self.saved_copy = path

        self.project_reports.open_button.setEnabled(bool(path))

        self.project_reports.folder_button.setEnabled(bool(path))

        self.statusBar().showMessage(f"Saved verified copy: {path}", 10000)

    def open_saved_copy(self):

        if self.saved_copy:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.saved_copy)))

    def save_csv(self):

        if not self.session:
            return

        destination, _ = QFileDialog.getSaveFileName(
            self, "Save activity register", "activities.csv", "CSV (*.csv)"
        )

        if destination:
            self._task(
                lambda: self.session.export_activity_csv(Path(destination)), self._copy_saved
            )

    def add_attachment(self):

        if not self.session:
            return

        source, _ = QFileDialog.getOpenFileName(self, "Preserve an original attachment")

        if source:
            self._task(
                lambda: self.session.add_attachment(Path(source), self.author),
                lambda _: self._refresh_lists(),
            )

    def copy_attachment(self, entry):

        destination, _ = QFileDialog.getSaveFileName(
            self, "Save verified original copy", entry["name"]
        )

        if destination:
            self._task(
                lambda: self.session.export_attachment(entry["attachment_id"], Path(destination)),
                self._copy_saved,
            )

    def configure_backups(self, config):

        if self.session:
            record = self.records.get("backup_settings")

            def configured(saved):

                self.records[saved.key] = saved

                self._refresh_lists()

                self.statusBar().showMessage("Backup settings saved.", 6000)

            self._task(
                lambda: self.session.configure_backups(
                    config, record.revision if record else 0, self.author
                ),
                configured,
            )

    def manual_backup(self, _checked=False, exchange=False):

        if not self.session:
            return

        destination, _ = QFileDialog.getSaveFileName(
            self,
            "Export project" if exchange else "Manual backup",
            "project.ngfpack",
            "GeoPy package (*.ngfpack)",
        )

        if destination:

            def done(path):

                self._refresh_lists()

                self._copy_saved(path)

            self._task(
                lambda: self.session.backup(
                    Path(destination), "exchange" if exchange else "manual"
                ),
                done,
            )

    def automatic_backup(self, _checked=False, force=False):

        if self.session and not self.io_worker and not self.pending:

            def done(path):

                if path:
                    self._refresh_lists()

                    self.statusBar().showMessage(f"Automatic backup saved: {path}", 8000)

            self._automatic_backup_running = True

            self._task(lambda: self.session.automatic_backup(force=force), done, quiet=True)

    def restore_project(self):

        def choose():

            archive, _ = QFileDialog.getOpenFileName(
                self, "Restore / import verified project package", "", "GeoPy package (*.ngfpack)"
            )

            if not archive:
                return

            destination, _ = QFileDialog.getSaveFileName(
                self, "Choose a NEW .ngfproj directory", "Restored.ngfproj", "Project (*.ngfproj)"
            )

            if destination:

                def restored(path):

                    if path:
                        self.open_path(path)

                self._release(
                    lambda: self._task(
                        lambda: self.gateway.restore(Path(archive), Path(destination), self.author),
                        restored,
                    )
                )

        self._leave(choose)

    def select_entity(self, entity):

        super().select_entity(entity)

        if self.session and "project" in self.records:
            self.breadcrumb.setText(
                f"{self.records['project'].payload['name']} / "
                f"{self.route_titles[self.active_route]} / {entity}"
            )

            record = self.records.get(f"draft:{self.active_route}")

            self.provenance.setText(
                f"Project UUID: {self.session.project_id}\n"
                f"Source: local saved draft; {self.author}\n"
                + (
                    f"Record UUID: {record.record_id}\nRevision: {record.revision}\n"
                    f"Units: {record.units}\nExecution: {record.execution} · "
                    f"Review: {record.review} · Freshness: {record.freshness}"
                    if record
                    else "No saved module draft yet · Engineering execution: Not run"
                )
            )

    def navigate(self, route, query=None):

        super().navigate(route, query)

        if self.session and route == "monitoring":
            self.inspector.hide()
            self.entity_label.setText("Monitoring register")
            self.breadcrumb.setText(
                self.session.read_record("project").payload["name"] + " / Monitoring"
            )
            self.page_description.setText(
                "Offline observation register, explicit movement processing and response history"
            )

        if self.session and route in {"project", "reports", "audit"}:
            self.page_description.setText(
                "Durable draft records and verified activity summaries · No engineering approval"
            )

    def _refresh_status(self):

        if self.session:
            self.location_status.setText(
                f"{self.session.root} · "
                + ("Unsaved draft" if self.dirty else "Saved draft")
                + " · Engineering validation: not run"
            )

        else:
            super()._refresh_status()

    def show_start(self):

        super().show_start()

        if self.session:
            self.location_status.setText(f"Project still open: {self.session.root}")

    def open_demo(self):

        if self.session:
            self.statusBar().showMessage(
                "Current project workspace · Close project before exploring the temporary demo.",
                7000,
            )

        super().open_demo()

    def show_about(self):

        QMessageBox.information(
            self,
            PRODUCT_NAME,
            f"{PRODUCT_NAME} {__version__}\n"
            "Draft storage and recovery. No production engineering calculations.\n"
            "Ctrl+N New · Ctrl+O Open · Ctrl+S Save drafts · Ctrl+R Reports\n"
            "Alt+N Navigation · Alt+I Inspector · Ctrl+Home Start screen\n"
            "Automatic backups run while this application and project are open.",
        )

    def closeEvent(self, event):

        if self._closing:
            event.accept()

            return

        if self.session:
            event.ignore()

            def done():

                self._closing = True

                QTimer.singleShot(0, self.close)

            self._leave(lambda: self._release(done))

        else:
            super().closeEvent(event)
