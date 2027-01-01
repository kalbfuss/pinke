"""PySide6 (Qt) user interface for pinke.

The window follows MVC: models in ``pinke.models``/``pinke.cbs``, shared rules
in ``pinke.validation``, controller in ``pinke.storage``, and the view modules
(``pinke.overview``, ``pinke.project_detail``, ``pinke.cost_summary_screen``,
``pinke.cbs_screens``, ``pinke.panels``, ``pinke.ui_tables``,
``pinke.ui_trees``, ``pinke.ui_columns``, ``pinke.ui_helpers``) hold the Qt
views. The main window has a native menu bar (File/Edit/CBS/Help — Edit holds
the usual entries with Windows-typical shortcuts), one icon toolbar rebuilt
for the active tab, and a tab widget as the central workspace: a permanent
project overview tab plus closable project, CBS-template, and cost-summary
tabs. Toolbar actions act on the selected row. The modal dialogs (currencies,
columns, preferences) live in ``pinke.dialogs``.

"""
from __future__ import annotations
import os
import sys
from pathlib import Path
from typing import NamedTuple
from PySide6.QtCore import QLocale, QSettings, Qt, QUrl
from PySide6.QtGui import QAction, QActionGroup, QDesktopServices, QIcon, QKeySequence
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QMainWindow,
    QMenu,
    QMessageBox,
    QStyle,
    QTabBar,
    QTabWidget,
    QToolButton,
    QWidget,
)
from pinke import __version__
from pinke.cli import CliError, parse_cli_args
from pinke.dialogs import ExchangeRatesDialog, PreferencesDialog
from pinke.i18n import (
    LANGUAGE_SETTING_KEY,
    SYSTEM,
    current_language,
    language_choices,
    resolve_language,
    resolve_number_format,
    set_language,
    set_number_format,
    tr,
    trf,
)
from pinke.models import Project
from pinke.storage import DatabaseState, Storage
from pinke.storage_portability import default_examples_dir, install_examples
from pinke.undo import (
    DEFAULT_MAX_UNDO_STEPS,
    UNDO_STEPS_SETTING_KEY,
    UndoableStorage,
    UndoStack,
)
from pinke.portability_controller import PortabilityController
from pinke.resources import ResourceError, is_frozen, validate_resource_manifest
from pinke.overview import ProjectListScreen
from pinke.project_detail import ProjectDetailScreen
from pinke.cost_summary_screen import ProjectCostSummaryScreen
from pinke.cbs_screens import CbsEntriesScreen, CbsManagerScreen
from pinke.ui_helpers import (
    make_clipboard_icon,
    make_cost_summary_icon,
    make_glyph_icon,
    make_hierarchical_list_icon,
    make_page_with_plus_icon,
    make_pages_icon,
    make_refresh_icon,
    make_table_copy_icon,
)
from pinke.uistyle import MessageBoxWrapFilter

DB_FILENAME = "pinke.db"
DEFAULT_WINDOW_WIDTH = 1280
DEFAULT_WINDOW_HEIGHT = 800

AUTHOR = "Bernd Kalbfuss (Langweiler) <kalbfuss@gmx.net>"
"""The project's author, shown in the About dialog."""

GITHUB_URL = "https://github.com/kalbfuss/pinke"
"""The project page on GitHub (from the git remote), opened from the Help menu."""

LICENSE_URL = "https://www.gnu.org/licenses/gpl-3.0.html"
"""Canonical URL of the full GPL v3 text (the LICENSE file is GPL-3.0-only)."""


def _default_data_dir() -> str:
    """Per-user application data directory (QStandardPaths when a QCoreApplication exists)."""
    from PySide6.QtCore import QCoreApplication, QStandardPaths

    if QCoreApplication.instance() is not None:
        location = QStandardPaths.writableLocation(QStandardPaths.AppDataLocation)
        if location:
            return location
    return str(Path.home() / ".local" / "share" / "pinke")


def _show_resource_error(error: ResourceError) -> None:
    """Show a localized error for missing or unreadable frozen resources."""
    settings = QSettings("pinke", "pinke")
    preference = str(settings.value(LANGUAGE_SETTING_KEY, SYSTEM))
    set_language(resolve_language(preference, QLocale.system().name()))
    QMessageBox.critical(
        None,
        tr("Packaging error"),
        trf(
            "Pinke cannot start because bundled resources are missing or unreadable.\n{details}",
            details=str(error),
        ),
    )


def _validate_frozen_resources() -> None:
    """Validate frozen resources before window creation and exit nonzero on failure."""
    if not is_frozen():
        return
    try:
        validate_resource_manifest()
    except ResourceError as error:
        _show_resource_error(error)
        raise SystemExit(1) from error


def _as_bool(value) -> bool:
    """Interpret a QSettings value as bool (INI roundtrips may yield strings)."""
    if isinstance(value, str):
        return value.strip().lower() == "true"
    return bool(value)


def _deduplicated_shortcuts(*keys: QKeySequence) -> list[QKeySequence]:
    """Shortcut list with duplicates removed (platform keys may coincide)."""
    unique: list[QKeySequence] = []
    for key in keys:
        if key not in unique:
            unique.append(key)
    return unique


UNDO_GLYPH = "\u21b6"  # ↶ anticlockwise top semicircle arrow
REDO_GLYPH = "\u21b7"  # ↷ clockwise top semicircle arrow
CUT_GLYPH = "\u2702"  # ✂ black scissors
EXPAND_GLYPH = "\u229e"  # ⊞ squared plus
COLLAPSE_GLYPH = "\u229f"  # ⊟ squared minus
EXPAND_TO_LEVEL_GLYPH = "\u21ca"  # ⇊ downwards double arrow
CURRENCY_GLYPH = "\u20ac"  # € euro sign


class LevelMenuAction:
    """Toolbar entry marker: the button opens a level-picker menu below itself.

    ``widget`` is the tree screen (ProjectListScreen, ProjectDetailScreen,
    CbsManagerScreen, or CbsEntriesScreen); the menu lists Level 1 to
    ``widget.max_tree_level()`` and choosing an entry calls
    ``widget.expand_to_level(level)``.
    """

    def __init__(
        self,
        widget: ProjectListScreen
        | ProjectDetailScreen
        | CbsManagerScreen
        | CbsEntriesScreen,
    ) -> None:
        self.widget = widget


class ActionSpec(NamedTuple):
    """One toolbar/menu action spec: stable key, label, icon, handler, shortcuts.

    ``icon`` is either a QStyle standard icon enum or a ready QIcon.
    ``handler`` is either a callable run on trigger or a ``LevelMenuAction``,
    whose level-picker menu is attached to the action instead.
    ``shortcuts`` are QKeySequences (Windows-typical keys where they exist).
    """

    key: str
    label: str
    icon: object
    handler: object
    shortcuts: tuple = ()


# Edit-menu entries after Undo/Redo: (action key, label msgid)
EDIT_MENU_KEYS = (
    ("cut", "Cut"),
    ("copy", "Copy"),
    ("paste", "Paste"),
    ("duplicate", "Duplicate"),
    ("delete", "Delete"),
)


class MainWindow(QMainWindow):
    """Main window: native menu bar, icon toolbar, and the tabbed workspace.

    The central widget is a ``QTabWidget``: a permanent project overview tab
    plus closable project, CBS-template, and project cost-summary tabs. The
    toolbar is rebuilt with the active tab's icon actions on every tab change,
    followed by the universal Undo/Redo actions; the Edit menu holds the usual
    entries (Undo/Redo plus the active tab's clipboard/delete actions) with
    the Windows-typical shortcuts. The status bar's right edge holds a
    language indicator menu for quick language switching. The window size
    and maximized state are saved on close (QSettings) and restored on
    construction. Every data change made through ``self.storage`` (the
    recording ``UndoableStorage`` facade) is undoable via ``undo()`` /
    ``redo()`` within the session.
    """

    def __init__(
        self,
        db_path: str | Path,
        settings: QSettings | None = None,
        **kwargs,
    ) -> None:
        super().__init__(**kwargs)
        self.setWindowTitle("pinke")
        # every message box wraps its text, so long error messages stay fully visible
        self._message_box_wrap = MessageBoxWrapFilter(self)
        app = QApplication.instance()
        if app is not None:
            app.installEventFilter(self._message_box_wrap)
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self.settings = settings if settings is not None else QSettings("pinke", "pinke")
        self._resolve_language()
        self._resolve_number_format()
        self.undo_stack = UndoStack(
            self._settings_int(UNDO_STEPS_SETTING_KEY, DEFAULT_MAX_UNDO_STEPS)
        )
        # on first start with an empty database, import the bundled examples
        # from <workspace>/examples into "Examples" folders (templates first,
        # then projects)
        storage = Storage(str(db_path))
        install_examples(storage, default_examples_dir())
        # the facade records every data change made through this object
        self.storage = UndoableStorage(
            storage, self.undo_stack, on_record=self._update_undo_actions
        )
        self._build_undo_actions()

        self.overview = ProjectListScreen(self, objectName="overview")
        self.cbs_overview = CbsManagerScreen(self, objectName="cbs")
        self._project_tabs: dict[int, QWidget] = {}
        self._template_tabs: dict[int, QWidget] = {}
        self._summary_tabs: dict[int, ProjectCostSummaryScreen] = {}

        self.tabs = QTabWidget()
        self.tabs.setTabsClosable(True)
        self.tabs.setMovable(True)
        self.tabs.tabCloseRequested.connect(self.close_tab)
        self.tabs.currentChanged.connect(self._on_tab_changed)
        self.setCentralWidget(self.tabs)
        self.portability = PortabilityController(self)

        self.toolbar = self.addToolBar(tr("Actions"))
        self._build_menus()
        self._build_status_bar()

        overview_index = self.tabs.addTab(self.overview, tr("Projects"))
        # the project overview tab is permanent: no close button
        self.tabs.tabBar().setTabButton(overview_index, QTabBar.RightSide, None)
        self._build_toolbar()
        self._restore_window_geometry()
        self.retranslate()

    def _resolve_language(self) -> None:
        """Resolve the saved language preference and set the active language."""
        preference = str(self.settings.value(LANGUAGE_SETTING_KEY, SYSTEM))
        set_language(resolve_language(preference, QLocale.system().name()))

    def _resolve_number_format(self) -> None:
        """Resolve the saved number-format preference and set the active format."""
        set_number_format(*resolve_number_format(self.settings))

    def _build_undo_actions(self) -> None:
        """Create the persistent Undo/Redo actions shown in every toolbar.

        The actions are created once and re-added by every toolbar rebuild;
        their icons are the usual curved-arrow symbols rendered from the
        Unicode glyphs (theme-independent), their texts follow the active
        language in ``retranslate`` and their enabled state follows the
        stack in ``_update_undo_actions``.
        """
        self.action_undo = QAction(make_glyph_icon(UNDO_GLYPH), "", self)
        self.action_undo.setShortcuts(
            _deduplicated_shortcuts(QKeySequence.Undo, QKeySequence("Ctrl+Z"))
        )
        self.action_undo.triggered.connect(self.undo)
        self.action_redo = QAction(make_glyph_icon(REDO_GLYPH), "", self)
        self.action_redo.setShortcuts(
            _deduplicated_shortcuts(
                QKeySequence.Redo, QKeySequence("Ctrl+Shift+Z"), QKeySequence("Ctrl+Y")
            )
        )
        self.action_redo.triggered.connect(self.redo)
        self._update_undo_actions()

    def _update_undo_actions(self) -> None:
        """Enable the Undo/Redo actions exactly when steps are available."""
        self.action_undo.setEnabled(self.undo_stack.can_undo())
        self.action_redo.setEnabled(self.undo_stack.can_redo())

    def undo(self) -> None:
        """Restore the previous data state and refresh all open views."""
        self._restore_state(self.undo_stack.undo(self.storage.snapshot()))

    def redo(self) -> None:
        """Re-apply the next undone data state and refresh all open views."""
        self._restore_state(self.undo_stack.redo(self.storage.snapshot()))

    def _restore_state(self, target: DatabaseState | None) -> None:
        """Restore a stack state, refresh every view, and drop stale tabs."""
        if target is None:
            return
        self.storage.restore(target)
        self.refresh_views()

    def refresh_views(self) -> None:
        """Refresh data views and summary titles, close stale tabs, and update undo."""
        self._close_stale_tabs()
        self._refresh_summary_titles()
        for screen in (
            self.overview,
            self.cbs_overview,
            *self._project_tabs.values(),
            *self._template_tabs.values(),
        ):
            screen.refresh()
        self._update_undo_actions()

    def _refresh_summary_titles(self) -> None:
        """Update summary names without recomputing their cached pivot facts."""
        for project_id, screen in list(self._summary_tabs.items()):
            project = self.storage.get_project(project_id)
            if project is None:
                continue
            screen.project = project
            screen.title_label.setText(project.name)
            self._set_summary_tab_text(screen, project.name)

    def _close_stale_tabs(self) -> None:
        """Close tabs whose project or template no longer exists."""
        for project_id in [
            pid for pid in self._project_tabs if self.storage.get_project(pid) is None
        ]:
            self.close_project_tab(project_id)
        for project_id in [
            pid for pid in self._summary_tabs if self.storage.get_project(pid) is None
        ]:
            self.close_cost_summary_tab(project_id)
        for template_id in [
            tid
            for tid in self._template_tabs
            if self.storage.get_template(tid) is None
        ]:
            self.close_template_tab(template_id)

    def _build_menus(self) -> None:
        """Native menu bar: File, Edit, CBS, Help.

        File holds project creation, project export/import, Preferences, and
        Quit; Edit is filled by ``_build_toolbar`` with the usual entries
        (Undo/Redo plus the active tab's clipboard/delete actions); CBS holds
        template overview and template export/import. The menus
        and actions are created without texts; ``retranslate`` sets all
        visible texts from the active language. Shortcuts are
        language-independent and set here once.
        """
        menu_bar = self.menuBar()
        self.menu_file = menu_bar.addMenu("")
        self.action_new_project = self.menu_file.addAction("")
        self.action_new_project.triggered.connect(self._new_project)
        self.action_new_project.setShortcuts(
            _deduplicated_shortcuts(QKeySequence.New, QKeySequence("Ctrl+N"))
        )
        self.action_export_project = self.menu_file.addAction("")
        self.action_export_project.triggered.connect(self.portability.export_project)
        self.action_import_project = self.menu_file.addAction("")
        self.action_import_project.triggered.connect(self.portability.import_project)
        self.menu_file.addSeparator()
        self.action_preferences = self.menu_file.addAction("")
        self.action_preferences.triggered.connect(self._open_preferences)
        self.action_preferences.setShortcuts(
            _deduplicated_shortcuts(QKeySequence.Preferences, QKeySequence("Ctrl+,"))
        )
        self.action_quit = self.menu_file.addAction("")
        self.action_quit.triggered.connect(self.close)
        self.action_quit.setShortcuts(
            _deduplicated_shortcuts(QKeySequence.Quit, QKeySequence("Ctrl+Q"))
        )
        self.menu_edit = menu_bar.addMenu("")
        self.menu_cbs = menu_bar.addMenu("")
        self.action_cbs_templates = self.menu_cbs.addAction("")
        self.action_cbs_templates.triggered.connect(self.open_cbs_overview)
        self.action_export_template = self.menu_cbs.addAction("")
        self.action_export_template.triggered.connect(self.portability.export_template)
        self.action_import_template = self.menu_cbs.addAction("")
        self.action_import_template.triggered.connect(self.portability.import_template)
        self.menu_help = menu_bar.addMenu("")
        self.action_about = self.menu_help.addAction("")
        self.action_about.triggered.connect(self._about)
        self.action_about.setShortcuts(
            _deduplicated_shortcuts(QKeySequence.HelpContents, QKeySequence("F1"))
        )
        self.menu_help.addSeparator()
        self.action_license = self.menu_help.addAction("")
        self.action_license.triggered.connect(self._show_license)
        self.action_github = self.menu_help.addAction("")
        self.action_github.triggered.connect(self._open_github)
        # internal keys are the English source names, independent of the UI language
        self.menus = {
            "File": self.menu_file,
            "Edit": self.menu_edit,
            "CBS": self.menu_cbs,
            "Help": self.menu_help,
        }

    def _build_status_bar(self) -> None:
        """Status bar with a language indicator menu pinned to its right edge.

        The button shows the resolved active language as an uppercase
        two-letter code; clicking it opens a menu with the same choices as
        the Preferences dialog. The actions are built once and updated in
        place by ``_retranslate_status_bar`` (never cleared while the menu
        may be executing a selection). They form an exclusive
        ``QActionGroup`` so at most one choice is ever marked selected,
        independent of handler timing.
        """
        self.language_button = QToolButton()
        self.language_button.setPopupMode(QToolButton.InstantPopup)
        self.language_menu = QMenu(self.language_button)
        self.language_button.setMenu(self.language_menu)
        self.statusBar().addPermanentWidget(self.language_button)
        self._language_group = QActionGroup(self.language_menu)
        self._language_group.setExclusive(True)
        self._language_actions = {}
        for value, _label in language_choices():
            action = self.language_menu.addAction("")
            action.setData(value)
            action.setCheckable(True)
            self._language_group.addAction(action)
            action.triggered.connect(
                lambda _checked=False, v=value: self._select_language(v)
            )
            self._language_actions[value] = action

    def _select_language(self, preference: str) -> None:
        """Save a language choice from the status bar menu and apply it at once."""
        self.settings.setValue(LANGUAGE_SETTING_KEY, preference)
        self.settings.sync()
        self._resolve_language()
        self.apply_language()

    def _retranslate_status_bar(self) -> None:
        """Update the language indicator: code, tooltip, menu texts, check state."""
        preference = str(self.settings.value(LANGUAGE_SETTING_KEY, SYSTEM))
        for value, label in language_choices():
            action = self._language_actions[value]
            action.setText(label)
            action.setChecked(value == preference)
        self.language_button.setText(current_language().upper())
        self.language_button.setToolTip(tr("Language"))

    def retranslate(self) -> None:
        """Re-apply the active language to menus, tab titles, and the toolbar."""
        self.menu_file.setTitle(tr("File"))
        self.action_new_project.setText(tr("New project"))
        self.action_export_project.setText(tr("Export project…"))
        self.action_import_project.setText(tr("Import project…"))
        self.action_preferences.setText(tr("Preferences…"))
        self.action_quit.setText(tr("Quit"))
        self.menu_edit.setTitle(tr("Edit"))
        self.menu_cbs.setTitle(tr("CBS"))
        self.action_cbs_templates.setText(tr("CBS templates"))
        self.action_export_template.setText(tr("Export CBS template…"))
        self.action_import_template.setText(tr("Import CBS template…"))
        self.menu_help.setTitle(tr("Help"))
        self.action_about.setText(tr("About"))
        self.action_license.setText(tr("License…"))
        self.action_github.setText(tr("Project on GitHub"))
        overview_index = self.tabs.indexOf(self.overview)
        if overview_index >= 0:
            self.tabs.setTabText(overview_index, tr("Projects"))
        cbs_index = self.tabs.indexOf(self.cbs_overview)
        if cbs_index >= 0:
            self.tabs.setTabText(cbs_index, tr("CBS templates"))
        self.toolbar.setWindowTitle(tr("Actions"))
        self.action_undo.setText(tr("Undo"))
        self.action_undo.setToolTip(tr("Undo"))
        self.action_redo.setText(tr("Redo"))
        self.action_redo.setToolTip(tr("Redo"))
        self._build_toolbar()
        self._retranslate_status_bar()

    def apply_language(self) -> None:
        """Retranslate the whole window after the active language changed."""
        self.retranslate()
        for screen in (
            self.overview,
            self.cbs_overview,
            *self._project_tabs.values(),
            *self._template_tabs.values(),
            *self._summary_tabs.values(),
        ):
            screen.retranslate()
        self._refresh_summary_titles()

    def _open_preferences(self) -> None:
        """Open the Preferences dialog; apply language, undo limit, and format at once."""
        dialog = PreferencesDialog(self.settings, self.storage, self)
        if dialog.exec() == QDialog.Accepted:
            self.undo_stack.set_max_steps(
                self._settings_int(UNDO_STEPS_SETTING_KEY, DEFAULT_MAX_UNDO_STEPS)
            )
            self._update_undo_actions()
            self._resolve_language()
            self._resolve_number_format()
            self.apply_language()

    def _new_project(self) -> None:
        """Show the overview and open the project panel in create mode."""
        self.show_overview()
        self.overview.add_project()

    def _about(self) -> None:
        """Show the About dialog with version, description, and author."""
        QMessageBox.about(
            self,
            tr("About pinke"),
            f"pinke {__version__}\n"
            f"{tr('Project cost estimation software')}\n\n"
            f"{tr('Author')}: {AUTHOR}",
        )

    def _show_license(self) -> None:
        """Show the license notice (GPL-3.0-only) with the full-text URL."""
        QMessageBox.information(
            self,
            tr("License"),
            trf(
                "pinke is licensed under the GNU General Public License v3.0 only (GPL-3.0-only).\n"
                "Full license text: {url}",
                url=LICENSE_URL,
            ),
        )

    def _open_github(self) -> None:
        """Open the project page on GitHub in the system web browser."""
        QDesktopServices.openUrl(QUrl(GITHUB_URL))

    def selected_project_id(self) -> int | None:
        """Resolve the active project view before the overview selection."""
        current = self.tabs.currentWidget()
        if isinstance(current, (ProjectDetailScreen, ProjectCostSummaryScreen)):
            project_id = current.selected_project_id()
            if project_id is not None:
                return project_id
        return self.overview.selected_project_id()

    def selected_template_id(self) -> int | None:
        """Resolve the active template editor before the CBS overview selection."""
        current = self.tabs.currentWidget()
        if isinstance(current, CbsEntriesScreen):
            template_id = current.selected_template_id()
            if template_id is not None:
                return template_id
        return self.cbs_overview.selected_template_id()

    def target_folder_id(self) -> int | None:
        """Return the overview's public target folder for a new import."""
        return self.overview.target_folder_id()

    def show_overview(self) -> None:
        """Focus the permanent project overview tab."""
        self.tabs.setCurrentWidget(self.overview)

    def open_cbs_overview(self) -> None:
        """Open the CBS overview tab, or focus it when already open."""
        index = self.tabs.indexOf(self.cbs_overview)
        if index < 0:
            index = self.tabs.addTab(self.cbs_overview, tr("CBS templates"))
        self.cbs_overview.refresh()
        self.tabs.setCurrentIndex(index)

    def open_project(self, project: Project) -> None:
        """Open the project's detail tab, focusing it when already open."""
        existing = self._project_tabs.get(project.id)
        if existing is not None:
            self.tabs.setCurrentWidget(existing)
            return
        screen = ProjectDetailScreen(self)
        screen.title_changed.connect(
            lambda text, s=screen: self._set_tab_text(s, text)
        )
        screen.open_project(project)
        self._project_tabs[project.id] = screen
        self.tabs.addTab(screen, project.name)
        self.tabs.setCurrentWidget(screen)

    def close_project_tab(self, project_id: int) -> None:
        """Close a project's tab, e.g. when the project is deleted."""
        screen = self._project_tabs.pop(project_id, None)
        if screen is not None:
            self._remove_tab_widget(screen)

    def _summary_tab_text(self, project_name: str) -> str:
        """Return a localized summary tab title for a project name."""
        return f"{project_name} — {tr('Cost summary')}"

    def _set_summary_tab_text(
        self, screen: ProjectCostSummaryScreen, project_name: str
    ) -> None:
        """Update a summary tab title when its project name changes."""
        index = self.tabs.indexOf(screen)
        if index >= 0:
            self.tabs.setTabText(index, self._summary_tab_text(project_name))

    def open_cost_summary(self, project_id: int | None = None) -> None:
        """Open or explicitly reload a project's cost-summary tab."""
        if project_id is None:
            project_id = self.selected_project_id()
        project = self.storage.get_project(project_id) if project_id is not None else None
        if project is None:
            QMessageBox.warning(
                self, tr("Cost summary"), tr("Select a project first.")
            )
            return
        existing = self._summary_tabs.get(project.id)
        if existing is not None:
            existing.refresh()
            self.tabs.setCurrentWidget(existing)
            return
        screen = ProjectCostSummaryScreen(self)
        screen.title_changed.connect(
            lambda name, s=screen: self._set_summary_tab_text(s, name)
        )
        screen.open_project(project)
        self._summary_tabs[project.id] = screen
        self.tabs.addTab(screen, self._summary_tab_text(project.name))
        self.tabs.setCurrentWidget(screen)

    def close_cost_summary_tab(self, project_id: int) -> None:
        """Close a project's summary tab without closing its detail tab."""
        screen = self._summary_tabs.pop(project_id, None)
        if screen is not None:
            self._remove_tab_widget(screen)

    def open_rates_dialog(self, screen: ProjectDetailScreen) -> None:
        """Open the project's exchange-rate table in a modal dialog.

        Rate changes refresh every open project view immediately (via the
        dialog's ``rates_changed`` signal) and again after the dialog closes.
        """
        project = screen.project
        if project is None or project.id is None:
            return
        dialog = ExchangeRatesDialog(self.storage, self, project)
        dialog.rates_changed.connect(self.refresh_project_tabs)
        dialog.exec()
        self.refresh_project_tabs()

    def refresh_project_tabs(self) -> None:
        """Refresh all open project detail screens (e.g. after rate changes)."""
        for project_screen in self._project_tabs.values():
            project_screen.refresh()

    def open_template(self, template) -> None:
        """Open the template's entry editor tab, focusing it when already open."""
        existing = self._template_tabs.get(template.id)
        if existing is not None:
            self.tabs.setCurrentWidget(existing)
            return
        screen = CbsEntriesScreen(self)
        screen.title_changed.connect(
            lambda text, s=screen: self._set_tab_text(s, text)
        )
        screen.open_template(template)
        self._template_tabs[template.id] = screen
        self.tabs.addTab(screen, template.name)
        self.tabs.setCurrentWidget(screen)

    def close_template_tab(self, template_id: int) -> None:
        """Close a template's editor tab, e.g. when the template is deleted."""
        screen = self._template_tabs.pop(template_id, None)
        if screen is not None:
            self._remove_tab_widget(screen)

    def close_tab(self, index: int) -> None:
        """Close the tab at the given index; the overview tab stays open."""
        widget = self.tabs.widget(index)
        if widget is None or widget is self.overview:
            return
        for registry in (self._project_tabs, self._template_tabs, self._summary_tabs):
            for key, screen in list(registry.items()):
                if screen is widget:
                    del registry[key]
        self._remove_tab_widget(widget)

    def _remove_tab_widget(self, widget: QWidget) -> None:
        """Remove a tab widget from the tab bar and schedule its deletion."""
        index = self.tabs.indexOf(widget)
        if index >= 0:
            self.tabs.removeTab(index)
        widget.deleteLater()

    def _set_tab_text(self, widget: QWidget, text: str) -> None:
        """Update a detail tab's label when its screen's title changes."""
        index = self.tabs.indexOf(widget)
        if index >= 0:
            self.tabs.setTabText(index, text)

    def _on_tab_changed(self, index: int) -> None:
        """Refresh the shown view and rebuild the toolbar for the active tab."""
        if self.tabs.widget(index) is self.overview:
            # keep the displayed totals current after edits in project tabs
            self.overview.refresh()
        self._build_toolbar()

    def _build_toolbar(self) -> None:
        """Rebuild the toolbar and the Edit menu with the active tab's actions.

        The Undo/Redo actions follow on every tab after a separator. The Edit
        menu lists the usual entries: Undo/Redo, then the active tab's
        Cut/Copy/Paste/Duplicate/Delete actions when it provides them (the
        same QAction objects as in the toolbar, so one shortcut owner), else
        disabled entries.
        """
        self.toolbar.clear()
        by_key: dict[str, QAction] = {}
        for spec in self._toolbar_actions(self.tabs.currentWidget()):
            action = QAction(self)
            if isinstance(spec.icon, QIcon):
                action.setIcon(spec.icon)
            else:
                action.setIcon(self.style().standardIcon(spec.icon))
            action.setText(spec.label)
            action.setToolTip(spec.label)
            if spec.shortcuts:
                action.setShortcuts(_deduplicated_shortcuts(*spec.shortcuts))
            if isinstance(spec.handler, LevelMenuAction):
                action.setMenu(self._level_menu(spec.handler.widget))
            else:
                action.triggered.connect(lambda _checked=False, cb=spec.handler: cb())
            self.toolbar.addAction(action)
            by_key[spec.key] = action
            if isinstance(spec.handler, LevelMenuAction):
                button = self.toolbar.widgetForAction(action)
                if isinstance(button, QToolButton):
                    # a click anywhere on the button opens the menu below it
                    button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.toolbar.addSeparator()
        for action in (self.action_undo, self.action_redo):
            self.toolbar.addAction(action)
        self.menu_edit.clear()
        self.menu_edit.addAction(self.action_undo)
        self.menu_edit.addAction(self.action_redo)
        self.menu_edit.addSeparator()
        for key, msgid in EDIT_MENU_KEYS:
            action = by_key.get(key)
            if action is None:
                action = self.menu_edit.addAction(tr(msgid))
                action.setEnabled(False)
            else:
                self.menu_edit.addAction(action)

    def _toolbar_actions(self, widget: QWidget | None) -> list[ActionSpec]:
        """The active view's primary actions as ActionSpec entries.

        ``icon`` is either a QStyle standard icon enum or a ready QIcon
        (the drawn/glyph icons for Copy, Cut, Paste, Duplicate, and the
        expand/collapse actions). ``handler`` is either a callable run on
        trigger or a ``LevelMenuAction``, whose level-picker menu is attached
        to the action instead of running a callback. ``shortcuts`` holds the
        Windows-typical keys where a convention exists.
        """
        if widget is self.overview:
            return [
                ActionSpec("add_project", tr("Add project"), make_page_with_plus_icon(), self.overview.add_project),
                ActionSpec("new_folder", tr("New folder"), QStyle.SP_FileDialogNewFolder, self.overview.add_folder),
                ActionSpec("delete", tr("Delete"), QStyle.SP_TrashIcon, self.overview.delete_selected, (QKeySequence.Delete,)),
                ActionSpec("copy", tr("Copy"), make_pages_icon(), self.overview.copy_selected, (QKeySequence.Copy,)),
                ActionSpec("cut", tr("Cut"), make_glyph_icon(CUT_GLYPH), self.overview.cut_selected, (QKeySequence.Cut,)),
                ActionSpec("paste", tr("Paste"), make_clipboard_icon(), self.overview.paste_clipboard, (QKeySequence.Paste,)),
                ActionSpec("duplicate", tr("Duplicate"), make_pages_icon(with_plus=True), self.overview.duplicate_selected, (QKeySequence("Ctrl+D"),)),
                ActionSpec("expand_all", tr("Expand all"), make_glyph_icon(EXPAND_GLYPH), self.overview.expand_all),
                ActionSpec("collapse_all", tr("Collapse all"), make_glyph_icon(COLLAPSE_GLYPH), self.overview.collapse_all),
                ActionSpec("expand_to_level", tr("Expand to level…"), make_glyph_icon(EXPAND_TO_LEVEL_GLYPH), LevelMenuAction(self.overview)),
                ActionSpec("cbs_templates", tr("CBS templates"), make_hierarchical_list_icon(), self.open_cbs_overview),
                ActionSpec("cost_summary", tr("Cost summary"), make_cost_summary_icon(), lambda: self.open_cost_summary()),
            ]
        if isinstance(widget, ProjectDetailScreen):
            return [
                ActionSpec("add_item", tr("Add item"), make_page_with_plus_icon(), widget.add_item),
                ActionSpec("delete", tr("Delete"), QStyle.SP_TrashIcon, widget.delete_selected_item, (QKeySequence.Delete,)),
                ActionSpec("expand_all", tr("Expand all"), make_glyph_icon(EXPAND_GLYPH), widget.expand_all),
                ActionSpec("collapse_all", tr("Collapse all"), make_glyph_icon(COLLAPSE_GLYPH), widget.collapse_all),
                ActionSpec("expand_to_level", tr("Expand to level…"), make_glyph_icon(EXPAND_TO_LEVEL_GLYPH), LevelMenuAction(widget)),
                ActionSpec("exchange_rates", tr("Exchange rates"), make_glyph_icon(CURRENCY_GLYPH), lambda w=widget: self.open_rates_dialog(w)),
                ActionSpec("cost_summary", tr("Cost summary"), make_cost_summary_icon(), lambda w=widget: self.open_cost_summary(w.selected_project_id())),
            ]
        if isinstance(widget, ProjectCostSummaryScreen):
            return [
                ActionSpec("refresh", tr("Refresh"), make_refresh_icon(), lambda w=widget: w.refresh()),
                ActionSpec("copy", tr("Copy"), make_table_copy_icon(), widget.copy_table, (QKeySequence.Copy,)),
            ]
        if widget is self.cbs_overview:
            return [
                ActionSpec("add_template", tr("Add template"), make_page_with_plus_icon(), widget.add_template, (QKeySequence("Ctrl+Shift+N"),)),
                ActionSpec("new_folder", tr("New folder"), QStyle.SP_FileDialogNewFolder, widget.add_folder),
                ActionSpec("delete", tr("Delete"), QStyle.SP_TrashIcon, widget.delete_selected, (QKeySequence.Delete,)),
                ActionSpec("copy", tr("Copy"), make_pages_icon(), widget.copy_selected, (QKeySequence.Copy,)),
                ActionSpec("cut", tr("Cut"), make_glyph_icon(CUT_GLYPH), widget.cut_selected, (QKeySequence.Cut,)),
                ActionSpec("paste", tr("Paste"), make_clipboard_icon(), widget.paste_clipboard, (QKeySequence.Paste,)),
                ActionSpec("duplicate", tr("Duplicate"), make_pages_icon(with_plus=True), widget.duplicate_selected, (QKeySequence("Ctrl+D"),)),
                ActionSpec("expand_all", tr("Expand all"), make_glyph_icon(EXPAND_GLYPH), widget.expand_all),
                ActionSpec("collapse_all", tr("Collapse all"), make_glyph_icon(COLLAPSE_GLYPH), widget.collapse_all),
                ActionSpec("expand_to_level", tr("Expand to level…"), make_glyph_icon(EXPAND_TO_LEVEL_GLYPH), LevelMenuAction(widget)),
            ]
        if isinstance(widget, CbsEntriesScreen):
            return [
                ActionSpec("add", tr("Add"), make_page_with_plus_icon(), widget.add_entry),
                ActionSpec("up", tr("Up"), QStyle.SP_ArrowUp, lambda: widget.move_selected(-1), (QKeySequence("Alt+Up"),)),
                ActionSpec("down", tr("Down"), QStyle.SP_ArrowDown, lambda: widget.move_selected(1), (QKeySequence("Alt+Down"),)),
                ActionSpec("in", tr("In"), QStyle.SP_ArrowForward, widget.indent_selected, (QKeySequence("Alt+Right"),)),
                ActionSpec("out", tr("Out"), QStyle.SP_ArrowBack, widget.outdent_selected, (QKeySequence("Alt+Left"),)),
                ActionSpec("delete", tr("Delete"), QStyle.SP_TrashIcon, widget.delete_selected, (QKeySequence.Delete,)),
                ActionSpec("copy", tr("Copy"), make_pages_icon(), widget.copy_selected, (QKeySequence.Copy,)),
                ActionSpec("cut", tr("Cut"), make_glyph_icon(CUT_GLYPH), widget.cut_selected, (QKeySequence.Cut,)),
                ActionSpec("paste", tr("Paste"), make_clipboard_icon(), widget.paste_clipboard, (QKeySequence.Paste,)),
                ActionSpec("duplicate", tr("Duplicate"), make_pages_icon(with_plus=True), widget.duplicate_selected, (QKeySequence("Ctrl+D"),)),
                ActionSpec("expand_all", tr("Expand all"), make_glyph_icon(EXPAND_GLYPH), widget.expand_all),
                ActionSpec("collapse_all", tr("Collapse all"), make_glyph_icon(COLLAPSE_GLYPH), widget.collapse_all),
                ActionSpec("expand_to_level", tr("Expand to level…"), make_glyph_icon(EXPAND_TO_LEVEL_GLYPH), LevelMenuAction(widget)),
            ]
        return []

    def _level_menu(
        self,
        widget: ProjectListScreen
        | ProjectDetailScreen
        | CbsManagerScreen
        | CbsEntriesScreen,
    ) -> QMenu:
        """Build the level-picker menu for the given tree screen.

        The menu is (re)populated every time it opens, listing Level 1 up to
        the tree's current maximum depth; choosing an entry expands the tree to
        exactly that 1-based level.
        """
        menu = QMenu(self)

        def populate() -> None:
            menu.clear()
            for level in range(1, widget.max_tree_level() + 1):
                entry = menu.addAction(trf("Level {level}", level=level))
                entry.triggered.connect(
                    lambda _checked=False, lv=level: widget.expand_to_level(lv)
                )

        menu.aboutToShow.connect(populate)
        return menu

    def _restore_window_geometry(self) -> None:
        """Restore the saved window size or apply the larger default size."""
        if self.settings.contains("window/width"):
            width = self._settings_int("window/width", DEFAULT_WINDOW_WIDTH)
            height = self._settings_int("window/height", DEFAULT_WINDOW_HEIGHT)
        else:
            width, height = DEFAULT_WINDOW_WIDTH, DEFAULT_WINDOW_HEIGHT
        self.resize(width, height)
        if _as_bool(self.settings.value("window/maximized", False)):
            self.setWindowState(self.windowState() | Qt.WindowMaximized)

    def _settings_int(self, key: str, default: int) -> int:
        """Read an integer setting, falling back to default on bad values."""
        try:
            return int(self.settings.value(key, default))
        except (TypeError, ValueError):
            return default

    def closeEvent(self, event) -> None:
        """Save the window size and maximized state, then close the storage.

        normalGeometry() is the pre-maximize geometry, so a maximized window
        still saves the size it returns to when unmaximized.
        """
        geometry = self.normalGeometry()
        self.settings.setValue("window/width", geometry.width())
        self.settings.setValue("window/height", geometry.height())
        self.settings.setValue("window/maximized", self.isMaximized())
        self.settings.sync()
        self.storage.close()
        super().closeEvent(event)


class PinkeApp:
    """Application entry point for the database, optional import, and Qt loop."""

    def __init__(
        self,
        db_path: str | Path | None = None,
        *,
        import_path: str | None = None,
        qt_argv: list[str] | None = None,
        **kwargs,
    ) -> None:
        if db_path is None:
            db_path = os.path.join(_default_data_dir(), DB_FILENAME)
        self.db_path = str(db_path)
        self.import_path = import_path
        self.qt_argv = qt_argv
        self.window: MainWindow | None = None

    def run(self) -> int:
        """Create the application, optionally import a path, and run the event loop."""
        app = QApplication.instance() or QApplication(self.qt_argv or sys.argv)
        app.setApplicationName("pinke")
        _validate_frozen_resources()
        self.window = MainWindow(self.db_path)
        self.window.show()
        if self.import_path is not None:
            self.window.portability.import_path(self.import_path)
        return app.exec()


def main() -> None:
    """Parse Pinke's import option and run the application."""
    try:
        options = parse_cli_args(sys.argv[1:])
    except CliError as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(2) from None
    if options.self_test_path is not None:
        from pinke.packaging_smoke import run_self_test

        raise SystemExit(
            run_self_test(options.self_test_path, options.profile_path, options.remaining)
        )
    if options.import_path is None:
        PinkeApp().run()
    else:
        PinkeApp(
            import_path=options.import_path,
            qt_argv=[sys.argv[0], *options.remaining],
        ).run()
