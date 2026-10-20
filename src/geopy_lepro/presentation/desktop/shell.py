"""Resizable desktop shell. Project and engineering operations remain unavailable."""

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWidgets import (
    QDockWidget,
    QLabel,
    QLineEdit,
    QListWidget,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSplitter,
    QStackedWidget,
    QToolBar,
    QVBoxLayout,
    QWidget,
)

from geopy_lepro import PRODUCT_NAME, __version__
from geopy_lepro.application.demo import DEMO_NAME, DEMO_WARNING, PAGES, ROUTES
from geopy_lepro.presentation.desktop.app import BootstrapWindow
from geopy_lepro.presentation.desktop.components.fields import (
    EvidenceLink,
    StateIndicators,
    wrapped,
)
from geopy_lepro.presentation.desktop.pages.demo_page import DemoModulePage, OverviewPage
from geopy_lepro.presentation.desktop.pages.start import StartPage


class ShellWindow(QMainWindow):
    def __init__(self, service, report_root: Path, generate, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"{PRODUCT_NAME} · Interface preview")
        self.resize(1440, 900)
        self.setMinimumSize(900, 600)
        self.dirty = False
        self.active_route = "overview"
        self.pages = {}
        self.route_titles = dict(ROUTES)
        self.root_stack = QStackedWidget()
        self.setCentralWidget(self.root_stack)
        self.start = StartPage()
        self.start.open_demo.connect(self.open_demo)
        self.root_stack.addWidget(self.start)
        self.workspace = QWidget()
        workspace_layout = QVBoxLayout(self.workspace)
        workspace_layout.setContentsMargins(0, 0, 0, 0)
        workspace_layout.setSpacing(0)
        banner = wrapped(DEMO_WARNING, "syntheticBanner")
        workspace_layout.addWidget(banner)
        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        sidebar = QWidget()
        sidebar.setObjectName("sidebar")
        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(12, 18, 12, 14)
        sidebar_layout.addWidget(wrapped("GeoPy.lePRO", "sidebarBrand"))
        sidebar_layout.addWidget(wrapped("SYN-001\nSynthetic workspace", "sidebarCaption"))
        self.navigation = QListWidget()
        self.navigation.setObjectName("navigation")
        self.navigation.setAccessibleName("Workspace navigation; use arrow keys to choose a module")
        for _, title in ROUTES:
            self.navigation.addItem(title)
        self.navigation.currentRowChanged.connect(self._navigation_changed)
        sidebar_layout.addWidget(self.navigation, 1)
        home = QPushButton("← Start screen")
        home.clicked.connect(self.show_start)
        sidebar_layout.addWidget(home)
        sidebar.setMinimumWidth(190)
        self.splitter.addWidget(sidebar)
        centre = QWidget()
        centre_layout = QVBoxLayout(centre)
        centre_layout.setContentsMargins(22, 16, 22, 16)
        centre_layout.setSpacing(12)
        self.breadcrumb = wrapped("", "breadcrumb")
        centre_layout.addWidget(self.breadcrumb)
        self.page_title = wrapped("", "pageTitle")
        centre_layout.addWidget(self.page_title)
        self.page_description = wrapped("", "muted")
        centre_layout.addWidget(self.page_description)
        self.search = QLineEdit()
        self.search.setPlaceholderText(
            "Search synthetic records by ID, description or source (Ctrl+K)"
        )
        self.search.setAccessibleName("Find a synthetic record across modules")
        self.search.returnPressed.connect(self.find_record)
        centre_layout.addWidget(self.search)
        self.page_stack = QStackedWidget()
        centre_layout.addWidget(self.page_stack, 1)
        self.splitter.addWidget(centre)
        self.splitter.setStretchFactor(0, 0)
        self.splitter.setStretchFactor(1, 1)
        self.splitter.setChildrenCollapsible(False)
        self.splitter.setSizes([215, 920])
        workspace_layout.addWidget(self.splitter, 1)
        self.root_stack.addWidget(self.workspace)
        self.inspector = QDockWidget("Selection inspector", self)
        self.inspector.setMinimumWidth(240)
        self.inspector.setAllowedAreas(
            Qt.DockWidgetArea.LeftDockWidgetArea | Qt.DockWidgetArea.RightDockWidgetArea
        )
        inspector_scroll = QScrollArea()
        inspector_scroll.setWidgetResizable(True)
        details = QWidget()
        details.setMinimumWidth(225)
        detail_layout = QVBoxLayout(details)
        self.entity_label = wrapped("No selection", "sectionTitle")
        detail_layout.addWidget(self.entity_label)
        detail_layout.addWidget(StateIndicators())
        self.provenance = wrapped(
            "Units: shown beside fields and in table headings\n\n"
            "Source: built-in synthetic fixture\n\n"
            "Assumptions: layout demonstration only\n\n"
            "Confidence: not assessed\n\n"
            "Revision: session draft; no stored snapshot"
        )
        detail_layout.addWidget(self.provenance)
        detail_layout.addWidget(EvidenceLink("SYNTHETIC-REFERENCE"))
        detail_layout.addWidget(wrapped("Linked records", "sectionTitle"))
        for entity in ("P-S01", "P-S02", "BH-S01"):
            button = QPushButton(f"Go to {entity}")
            button.clicked.connect(lambda _=False, e=entity: self.go_to_entity(e))
            detail_layout.addWidget(button)
        detail_layout.addStretch()
        inspector_scroll.setWidget(details)
        self.inspector.setWidget(inspector_scroll)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.inspector)
        self.inspector.resize(250, 650)
        self.resizeDocks([self.inspector], [250], Qt.Orientation.Horizontal)
        overview = OverviewPage()
        overview.navigate_requested.connect(self.navigate)
        self._add_page("overview", overview)
        self.page_specs = {spec.route: spec for spec in PAGES if spec.route != "overview"}
        for route in self.page_specs:
            self.pages[route] = None
        self.reports_page = BootstrapWindow(service, report_root, generate, compact=True)
        self.report_scroll = QScrollArea()
        self.report_scroll.setWidgetResizable(True)
        self.report_scroll.setWidget(self.reports_page)
        self._add_page("reports", self.report_scroll)
        self._build_actions()
        self._build_status()
        self.reports_page.generate_button.clicked.connect(self._watch_report_job)
        self.show_start()
        self.setStyleSheet(SHELL_STYLE)

    def _add_page(self, route, page):
        self.pages[route] = page
        self.page_stack.addWidget(page)

    def _get_page(self, route):
        if self.pages[route] is None:
            page = DemoModulePage(self.page_specs[route])
            page.dirty.connect(self.mark_dirty)
            page.selected.connect(self.select_entity)
            self._add_page(route, page)
        return self.pages[route]

    def _unavailable(self, title, menu=None, shortcut=None):
        action = QAction(title, self)
        action.setEnabled(False)
        action.setToolTip(
            "Not implemented · Underlying project or engineering functionality is unavailable"
        )
        action.setStatusTip(action.toolTip())
        if shortcut:
            action.setShortcut(shortcut)
        if menu:
            menu.addAction(action)
        else:
            self.addAction(action)
        return action

    def _action(self, title, callback, menu=None, shortcut=None):
        action = QAction(title, self)
        action.triggered.connect(callback)
        if shortcut:
            action.setShortcut(shortcut)
        if menu:
            menu.addAction(action)
        else:
            self.addAction(action)
        return action

    def _build_actions(self):
        menus = {
            name: self.menuBar().addMenu(f"&{name}")
            for name in ("File", "Edit", "View", "Project", "Calculate", "Reports", "Tools", "Help")
        }
        self.menus = menus  # Retain Python ownership for extension controllers.
        self._unavailable(
            "New Project · Not implemented", menus["File"], QKeySequence.StandardKey.New
        )
        self._unavailable(
            "Open Project · Not implemented", menus["File"], QKeySequence.StandardKey.Open
        )
        self._unavailable("Open Recent · Not implemented", menus["File"])
        self._unavailable(
            "Save Project · Not implemented", menus["File"], QKeySequence.StandardKey.Save
        )
        self._action("Open Synthetic Workspace", self.open_demo, menus["File"])
        self._action("Start screen", self.show_start, menus["File"], "Ctrl+Home")
        self._action("Exit", self.close, menus["File"], "Alt+F4")
        self.undo_action = self._action(
            "Undo session edit", lambda: self._undo(False), menus["Edit"]
        )
        self.redo_action = self._action(
            "Redo session edit", lambda: self._undo(True), menus["Edit"]
        )
        self.inspect_action = self.inspector.toggleViewAction()
        self.inspect_action.setShortcut("Alt+I")
        menus["View"].addAction(self.inspect_action)
        self._action("Focus navigation", self.navigation.setFocus, menus["View"], "Alt+N")
        self._action("Find record", self.search.setFocus, menus["View"], "Ctrl+K")
        self._action("Project & Standards", lambda: self.open_route("project"), menus["Project"])
        self._unavailable("Run calculation · Not implemented", menus["Calculate"])
        self._action(
            "Report register", lambda: self.open_route("reports"), menus["Reports"], "Ctrl+R"
        )
        self._unavailable("Engineering report · Not implemented", menus["Reports"])
        self._action("Software diagnostic", lambda: self.open_route("reports"), menus["Tools"])
        self._action("About / keyboard shortcuts", self.show_about, menus["Help"], "F1")
        for number, (route, _) in enumerate(ROUTES[:9], 1):
            self._action(
                f"Navigate {route}",
                lambda _=False, r=route: self.open_route(r),
                shortcut=f"Alt+{number}",
            )
        self.toolbar = QToolBar("Workspace actions", self)
        self.toolbar.setMovable(False)
        self.toolbar.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
        self.addToolBar(self.toolbar)
        self.save_state = QLabel("Session only · No project saving  ")
        self.toolbar.addWidget(self.save_state)
        for label in ("Import", "Validate", "Run", "Compare revisions", "Export"):
            self.toolbar.addAction(self._unavailable(label))
        self.toolbar.addSeparator()
        self.toolbar.addAction(self.inspect_action)

    def _build_status(self):
        self.location_status = QLabel("No project open")
        self.statusBar().addWidget(self.location_status, 1)
        self.job_progress = QProgressBar()
        self.job_progress.setRange(0, 0)
        self.job_progress.setMaximumWidth(100)
        self.job_progress.hide()
        self.statusBar().addPermanentWidget(self.job_progress)
        self.statusBar().addPermanentWidget(QLabel("Local / offline"))
        self.statusBar().setAccessibleName(
            "Project path, session save state, validation and job status"
        )

    def open_demo(self):
        self.root_stack.setCurrentWidget(self.workspace)
        self.toolbar.show()
        self.inspect_action.setEnabled(True)
        self.inspector.setVisible(self.width() >= 1200)
        self.navigate(self.active_route)
        self.navigation.setFocus()

    def show_start(self):
        self.root_stack.setCurrentWidget(self.start)
        self.toolbar.hide()
        self.inspector.hide()
        self.inspect_action.setEnabled(False)
        self.location_status.setText(
            "No real project open · Synthetic session retained" if self.dirty else "No project open"
        )
        self.start.demo_button.setFocus()

    def open_route(self, route):
        if self.root_stack.currentWidget() is self.start:
            self.open_demo()
        self.navigate(route)

    def _navigation_changed(self, row):
        if 0 <= row < len(ROUTES):
            self.navigate(ROUTES[row][0])

    def navigate(self, route, query=None):
        if route not in self.pages:
            raise ValueError(f"Unknown route: {route}")
        self.active_route = route
        row = [key for key, _ in ROUTES].index(route)
        self.navigation.blockSignals(True)
        self.navigation.setCurrentRow(row)
        self.navigation.blockSignals(False)
        page = self._get_page(route)
        self.page_stack.setCurrentWidget(page)
        self.page_title.setText(self.route_titles[route])
        self.breadcrumb.setText(f"{DEMO_NAME}  /  {self.route_titles[route]}")
        description = (
            page.spec.description
            if isinstance(page, DemoModulePage)
            else "Software diagnostic reports only; engineering reports are not implemented."
            if route == "reports"
            else "Synthetic records and unresolved evidence; no compliance score."
        )
        self.page_description.setText(description)
        if isinstance(page, DemoModulePage):
            if query is not None:
                page.records.filter.setText(query)
            current = page.records.table.currentIndex()
            self.select_entity(
                str(page.records.proxy.index(current.row(), 0).data() or "No selection")
            )
        else:
            self.select_entity(
                "Synthetic workspace" if route == "overview" else "Software diagnostic"
            )
        self.undo_action.setEnabled(isinstance(page, DemoModulePage))
        self.redo_action.setEnabled(isinstance(page, DemoModulePage))
        self._refresh_status()

    def select_entity(self, entity):
        self.entity_label.setText(entity)
        self.breadcrumb.setText(
            f"{DEMO_NAME}  /  {self.route_titles[self.active_route]}  /  {entity}"
        )

    def mark_dirty(self):
        self.dirty = True
        self.save_state.setText("Unsaved synthetic session edits  ")
        self._refresh_status()

    def _refresh_status(self):
        self.location_status.setText(
            "Synthetic workspace · No project path · "
            + ("Unsaved session edits" if self.dirty else "Session only")
            + " · Validation: not run · No engineering job"
        )

    def _watch_report_job(self):
        worker = self.reports_page.worker
        if worker is not None and worker.isRunning():
            self.job_progress.show()
            self.statusBar().showMessage("Generating synthetic software diagnostic PDF...")
            worker.finished.connect(self.job_progress.hide)
            worker.finished.connect(self.statusBar().clearMessage)

    def _undo(self, redo):
        page = self.pages[self.active_route]
        if isinstance(page, DemoModulePage):
            stack = page.records.model.undo_stack
            stack.redo() if redo else stack.undo()

    def go_to_entity(self, entity):
        self.navigate("investigation" if entity.startswith("BH") else "design", entity)

    def find_record(self):
        query = self.search.text().strip()
        if not query:
            return
        for route, spec in self.page_specs.items():
            page = self.pages[route]
            rows = page.records.model.rows if page is not None else spec.rows
            if any(query.casefold() in " ".join(row).casefold() for row in rows):
                self.navigate(route, query)
                return
        self.statusBar().showMessage(f"No synthetic record matches '{query}'", 5000)

    def show_about(self):
        QMessageBox.information(
            self,
            f"About {PRODUCT_NAME}",
            f"{PRODUCT_NAME} {__version__}\nPrompt 2 · Synthetic interface shell\n\n"
            "Alt+N: navigation · Arrow keys: change module\nAlt+1…9: module shortcuts\n"
            "Ctrl+K: search · Ctrl+R: Reports · Alt+I: inspector\nCtrl+Home: start screen\n"
            "Tables: F2 edit, Ctrl+Z undo, Ctrl+Y redo, Ctrl+V paste preview.\n\n"
            "No production calculations. No project saving. "
            "Session state survives navigation only.",
        )

    def closeEvent(self, event):
        worker = self.reports_page.worker
        if worker is not None and worker.isRunning():
            self.reports_page.cancel_generation()
            self.statusBar().showMessage("Cancelling diagnostic report; close again when finished.")
            event.ignore()
            return
        if self.dirty:
            choice = QMessageBox.question(
                self,
                "Discard synthetic session edits?",
                "These temporary edits cannot be saved to a project. Close and discard them?",
                QMessageBox.StandardButton.Discard | QMessageBox.StandardButton.Cancel,
                QMessageBox.StandardButton.Cancel,
            )
            if choice != QMessageBox.StandardButton.Discard:
                event.ignore()
                return
        super().closeEvent(event)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "inspector") and self.width() < 1200:
            self.inspector.hide()


SHELL_STYLE = """
QWidget { font-family: 'Segoe UI'; font-size: 10pt; }
QLabel#heroTitle { font-size: 36pt; font-weight: 600; color: #15374a; }
QLabel#pageTitle { font-size: 24pt; font-weight: 600; color: #15374a; }
QLabel#subtitle { font-size: 15pt; color: #526975; }
QLabel#eyebrow { color: #087f83; font-weight: 600; }
QLabel#muted, QLabel#breadcrumb { color: #526975; }
QLabel#sectionTitle { font-size: 13pt; font-weight: 600; color: #15374a; }
QWidget#sidebar { background: #16394b; }
QLabel#sidebarBrand { color: white; font-size: 18pt; font-weight: 600; }
QLabel#sidebarCaption { color: #bdd9df; }
QListWidget#navigation { border: none; background: #16394b; color: #edf5f7; }
QListWidget#navigation::item { padding: 10px 6px; border-radius: 4px; }
QListWidget#navigation::item:selected { background: #286175; color: white; }
QListWidget#navigation::item:focus { border: 1px solid #94d7db; }
QLabel#syntheticBanner { background: #fff0cd; color: #644807; padding: 9px 16px; }
QLabel#stateBadge { background: #e7eff3; color: #24445a; padding: 7px; border-radius: 4px; }
QLabel#blocking { color: #9b2e26; font-weight: 600; }
QLabel#caution { color: #795509; padding: 6px 0; }
QFrame#demoCard { background: white; border: 1px solid #d4e3e8; border-radius: 7px; padding: 16px; }
QPushButton { padding: 7px 12px; }
QPushButton#primaryButton { background: #087f83; color: white; padding: 13px; font-weight: 600; }
QPushButton#overviewCard { background: white; color: #15374a;
    border: 1px solid #cbdce3; text-align: left; }
QLineEdit { padding: 6px; border: 1px solid #aebfc8; border-radius: 3px; background: white; }
QLineEdit:focus, QPushButton:focus, QTabBar::tab:focus { border: 2px solid #087f83; }
QHeaderView::section { background: #e9f0f4; color: #24445a; padding: 8px; border: none; }
QTableView { gridline-color: #e0e8ec; border: 1px solid #d1dfe5; }
QToolBar { padding: 6px; border-bottom: 1px solid #d1dfe5; }
QDockWidget::title { background: #e9f0f4; padding: 9px; color: #24445a; }
QTabBar::tab { padding: 9px 14px; }
"""
