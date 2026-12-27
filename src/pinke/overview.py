"""Project overview tab: folders and projects as a tree, panels right.
"""
from __future__ import annotations
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QLabel,
    QScrollArea,
    QSplitter,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)
from pinke.dialogs import PhaseDialog, SubprojectDialog
from pinke.i18n import tr, trf
from pinke.models import Folder, Project, manual_order_key
from pinke.uistyle import apply_title_role, make_error_label
from pinke.validation import ValidationError
from typing import TYPE_CHECKING
from pinke.panels import FolderEditorPanel, ProjectEditorPanel
from pinke.ui_columns import (
    ColumnConfig,
    DEFAULT_OVERVIEW_COLUMNS,
    OVERVIEW_COLUMNS,
    TOTAL_COLUMN_INDEX,
)
from pinke.ui_helpers import (
    DEFAULT_PANEL_WIDTH,
    PANEL_MINIMUM_WIDTH,
    PANEL_WIDTH_SETTING_KEY,
    PanelWidthController,
    SPLITTER_HANDLE_WIDTH,
    confirm_yes_no,
)
from pinke.ui_trees import (
    CollapseTracker,
    OverviewTree,
    TreeSort,
    kind_icon,
    retranslate_tree,
    set_tree_cells,
    visible_row_keys,
)

if TYPE_CHECKING:
    from pinke.app import MainWindow


def _collapse_key(item: QTreeWidgetItem):
    """The collapse-tracking key of an overview row: a folder's id, else None."""
    kind, row_id = item.data(0, Qt.ItemDataRole.UserRole)
    return row_id if kind == "folder" else None


class ProjectListScreen(QWidget):
    """Project overview tab: folders and projects as a tree, panels right.

    Clicking a row shows the editable detail panel (project or folder) right
    of the tree; the toolbar actions act on the selected row. A horizontal
    splitter lets the user drag the panel's left edge to adjust its width;
    an adjusted width is persisted and restored. Copy/Cut/Paste/Duplicate
    work on a session clipboard; folder contents expand and collapse. The
    project detail panel lists the project's subprojects above its Save/Delete
    buttons (position + name, Add/Delete buttons, drag'n'drop reordering);
    Add opens a dialog, and Save stores subproject changes first.
    """

    def __init__(self, window: "MainWindow", **kwargs) -> None:
        super().__init__(**kwargs)
        self.window = window
        self.storage = window.storage
        self._rows: list[tuple[str, int]] = []  # visible (kind, id), display order
        self._items: dict[tuple[str, int], QTreeWidgetItem] = {}
        self._selected: tuple[str, int] | None = None
        self.collapse_tracker = CollapseTracker()  # folder ids the user collapsed
        self._clipboard: tuple[str, int, str] | None = None  # (kind, id, operation)
        self._syncing = False  # True while the tree is rebuilt programmatically

        self.title_label = QLabel()
        apply_title_role(self.title_label)
        self.empty_label = QLabel()
        self.tree = OverviewTree(
            self,
            [label for _key, label, _locked in OVERVIEW_COLUMNS],
            numeric_columns=(TOTAL_COLUMN_INDEX,),
        )
        self.sort = TreeSort(self.tree, on_change=self.refresh)
        self.column_config = ColumnConfig(
            self.tree,
            window.settings,
            "overview",
            OVERVIEW_COLUMNS,
            sort=self.sort,
            default_visible=DEFAULT_OVERVIEW_COLUMNS,
            on_change=self.refresh,
        )
        # aliases kept for call sites and tests
        self.columns_button = self.column_config.button
        self.column_widths = self.column_config.column_widths
        self.tree.itemSelectionChanged.connect(self._on_selection)
        self.tree.itemClicked.connect(self._on_item_clicked)
        self.tree.itemDoubleClicked.connect(self._on_double_click)
        self.collapse_tracker.attach(
            self.tree, _collapse_key, lambda: self._syncing, self._reindex_rows
        )
        self.error_label = make_error_label()

        self.panel = ProjectEditorPanel(self.storage, window.settings, self)
        self.folder_panel = FolderEditorPanel(self.storage, window.settings, self)
        self.panel_container = QWidget()
        container_layout = QVBoxLayout(self.panel_container)
        container_layout.setContentsMargins(0, 0, 0, 0)
        container_layout.addWidget(self.panel)
        container_layout.addWidget(self.folder_panel)
        self.panel.hide()
        self.folder_panel.hide()
        # vertical scrollbar when the window is too short for the panel
        self.panel_scroll = QScrollArea()
        self.panel_scroll.setWidgetResizable(True)
        self.panel_scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        self.panel_scroll.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded
        )
        self.panel_scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        self.panel_scroll.setMinimumWidth(PANEL_MINIMUM_WIDTH)
        self.panel_scroll.setWidget(self.panel_container)
        self.panel_container.setMinimumWidth(PANEL_MINIMUM_WIDTH)
        self.panel_scroll.hide()
        self.panel.save_button.clicked.connect(self._save_panel)
        self.panel.delete_button.clicked.connect(self._delete_panel_project)
        self.panel.close_button.clicked.connect(self._close_panels)
        self.panel.add_subproject_button.clicked.connect(self._add_subproject)
        self.panel.edit_subproject_button.clicked.connect(self._edit_subproject)
        self.panel.delete_subproject_button.clicked.connect(self._delete_subproject)
        # double-clicking a subproject row is equivalent to the Edit button
        self.panel.subprojects_tree.itemDoubleClicked.connect(
            lambda *_args: self._edit_subproject()
        )
        self.panel.add_phase_button.clicked.connect(self._add_phase)
        self.panel.edit_phase_button.clicked.connect(self._edit_phase)
        self.panel.delete_phase_button.clicked.connect(self._delete_phase)
        # double-clicking a phase row is equivalent to the Edit button
        self.panel.phases_tree.itemDoubleClicked.connect(
            lambda *_args: self._edit_phase()
        )
        self.folder_panel.save_button.clicked.connect(self._save_folder_panel)
        self.folder_panel.delete_button.clicked.connect(self._delete_panel_folder)
        self.folder_panel.close_button.clicked.connect(self._close_panels)

        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        self.splitter.addWidget(self.tree)
        self.splitter.addWidget(self.panel_scroll)
        self.splitter.setStretchFactor(0, 1)
        self.splitter.setStretchFactor(1, 0)
        self.splitter.setChildrenCollapsible(False)
        self.splitter.setHandleWidth(SPLITTER_HANDLE_WIDTH)
        self.panel_width = PanelWidthController(
            self.splitter,
            self.panel_scroll,
            window.settings,
            PANEL_WIDTH_SETTING_KEY,
            DEFAULT_PANEL_WIDTH,
            PANEL_MINIMUM_WIDTH,
            parent=self,
        )
        self.panel_width.watch_panel(self.panel)
        self.panel_width.watch_panel(self.folder_panel)

        layout = QVBoxLayout(self)
        layout.addWidget(self.title_label)
        layout.addWidget(self.empty_label)
        layout.addWidget(self.splitter, 1)
        layout.addWidget(self.error_label)

        self.retranslate()

    def retranslate(self) -> None:
        """Re-apply the active language to all visible texts of this screen."""
        self.title_label.setText(tr("Projects"))
        self.empty_label.setText(tr("No projects yet"))
        retranslate_tree(self.tree)
        self.column_config.retranslate()
        self.panel.retranslate()
        self.folder_panel.retranslate()
        self.refresh()

    def refresh(self) -> None:
        """Rebuild the tree from storage, keeping selection and expansion state."""
        folders = self.storage.list_folders()
        projects = self.storage.list_projects()
        folder_children: dict[int | None, list[Folder]] = {}
        for folder in folders:
            folder_children.setdefault(folder.parent_id, []).append(folder)
        project_children: dict[int | None, list[Project]] = {}
        for project in projects:
            project_children.setdefault(project.folder_id, []).append(project)

        self._syncing = True
        self.tree.clear()
        self._items = {}

        def build(parent_item: QTreeWidgetItem | None, parent_id: int | None) -> None:
            entries = [
                (
                    "folder",
                    folder.name,
                    (folder.name,) + ("",) * (len(OVERVIEW_COLUMNS) - 1),
                    folder,
                )
                for folder in folder_children.get(parent_id, [])
            ]
            entries += [
                ("project", project.name, self._project_cells(project), project)
                for project in project_children.get(parent_id, [])
            ]
            for kind, _name, cells, obj in self.sort.ordered(entries):
                item = QTreeWidgetItem()
                item.setIcon(0, kind_icon(kind))
                currency = None
                if kind == "project" and obj.currency_code:
                    currency = self.storage.get_currency(obj.currency_code)
                set_tree_cells(self.tree, item, cells, currency)
                item.setData(0, Qt.ItemDataRole.UserRole, (kind, obj.id))
                if parent_item is None:
                    self.tree.addTopLevelItem(item)
                else:
                    parent_item.addChild(item)
                self._items[(kind, obj.id)] = item
                if kind == "folder":
                    build(item, obj.id)
                    item.setExpanded(obj.id not in self.collapse_tracker.collapsed)

        build(None, None)
        self._syncing = False
        self.sort.apply_indicator()
        self.empty_label.setVisible(not folders and not projects)
        self._reindex_rows()
        if self._selected not in self._items:
            self._selected = None
        else:
            self._syncing = True
            self.tree.setCurrentItem(self._items[self._selected])
            self._syncing = False
        if (
            not self.panel.creating
            and self.panel.project_id is not None
            and self.storage.get_project(self.panel.project_id) is None
        ):
            self._close_panels()  # the panel's project no longer exists
        if (
            not self.folder_panel.creating
            and self.folder_panel.folder_id is not None
            and self.storage.get_folder(self.folder_panel.folder_id) is None
        ):
            self._close_panels()  # the panel's folder no longer exists

    def _project_cells(self, project: Project) -> tuple:
        """The tree row cells of a project, one per overview column.

        The cell order matches ``OVERVIEW_COLUMNS``. The total stays a raw
        float so the header-click sorting orders by the numeric value; the
        build loop renders it with the project's primary currency.
        """
        template = self.storage.get_template(project.cbs_template_id)
        return (
            project.name,
            template.name if template else "",
            project.sponsor,
            project.project_manager,
            project.location,
            float(self.storage.project_total(project.id)),
        )

    def _reindex_rows(self) -> None:
        """Rebuild the visible (kind, id) list in display order from the tree."""
        self._rows = visible_row_keys(self.tree)

    def expand_all(self) -> None:
        """Expand every folder in the tree."""
        self.collapse_tracker.expand_all(self.tree, self._reindex_rows)

    def collapse_all(self) -> None:
        """Collapse every folder in the tree."""
        self.collapse_tracker.collapse_all(
            self.tree,
            {row_id for (kind, row_id) in self._items if kind == "folder"},
            self._reindex_rows,
        )

    def expand_to_level(self, level: int) -> None:
        """Show exactly the rows up to the given 1-based level.

        Folders above the level are expanded, folders at or below it are
        collapsed; the expansion state is kept for the session.
        """
        level = max(1, level)
        self._syncing = True
        try:

            def apply(item: QTreeWidgetItem, item_level: int) -> None:
                kind, row_id = item.data(0, Qt.ItemDataRole.UserRole)
                if kind == "folder":
                    expanded = item_level < level
                    item.setExpanded(expanded)
                    if expanded:
                        self.collapse_tracker.collapsed.discard(row_id)
                    else:
                        self.collapse_tracker.collapsed.add(row_id)
                for index in range(item.childCount()):
                    apply(item.child(index), item_level + 1)

            for index in range(self.tree.topLevelItemCount()):
                apply(self.tree.topLevelItem(index), 1)
        finally:
            self._syncing = False
        self._reindex_rows()

    def max_tree_level(self) -> int:
        """The deepest row level in the tree, 1 when the tree is empty."""

        def depth(item: QTreeWidgetItem) -> int:
            return 1 + max(
                (depth(item.child(index)) for index in range(item.childCount())),
                default=0,
            )

        return max(
            (
                depth(self.tree.topLevelItem(index))
                for index in range(self.tree.topLevelItemCount())
            ),
            default=1,
        )

    def showEvent(self, event) -> None:
        """Retry the pending panel-width restore when the screen is shown."""
        super().showEvent(event)
        self.panel_width.retry_on_show()

    def _on_selection(self) -> None:
        if self._syncing:
            return
        item = self.tree.currentItem()
        if item is None:
            return
        kind, row_id = item.data(0, Qt.ItemDataRole.UserRole)
        self._selected = (kind, row_id)
        self.error_label.setText("")
        self._show_panel_for(kind, row_id)

    def _on_item_clicked(self, item: QTreeWidgetItem, column: int) -> None:
        """Show the detail panel for the clicked row, even if already selected."""
        kind, row_id = item.data(0, Qt.ItemDataRole.UserRole)
        self._selected = (kind, row_id)
        self._show_panel_for(kind, row_id)

    def _show_panel_for(self, kind: str, row_id: int) -> None:
        """Open the matching detail panel in edit mode for the given entry."""
        if kind == "folder":
            folder = self.storage.get_folder(row_id)
            if folder is not None:
                self.panel.hide()
                self.folder_panel.show_folder(folder)
                self.folder_panel.show()
                self.panel_scroll.show()
        else:
            project = self.storage.get_project(row_id)
            if project is not None:
                self.folder_panel.hide()
                self.panel.show_project(project)
                self.panel.show()
                self.panel_scroll.show()

    def _close_panels(self) -> None:
        """Hide both detail panels and their container."""
        self.panel.hide()
        self.folder_panel.hide()
        self.panel_scroll.hide()

    def _select_entry(self, kind: str, row_id: int) -> None:
        """Select the entry's row (expanding its ancestors) and show its panel."""
        key = (kind, row_id)
        if key not in self._items:
            return
        item = self._items[key]
        parent = item.parent()
        while parent is not None:
            parent.setExpanded(True)
            parent = parent.parent()
        self._selected = key
        self._syncing = True
        self.tree.setCurrentItem(item)
        self._syncing = False
        self._reindex_rows()
        self._show_panel_for(kind, row_id)

    def select_row(self, row_index: int) -> None:
        """Select a visible row by its index in display order."""
        if 0 <= row_index < len(self._rows):
            self._selected = self._rows[row_index]
            self.error_label.setText("")

    def _on_double_click(self, item: QTreeWidgetItem, column: int) -> None:
        """Open the double-clicked project in its own tab."""
        kind, row_id = item.data(0, Qt.ItemDataRole.UserRole)
        if kind == "project":
            project = self.storage.get_project(row_id)
            if project is not None:
                self.window.open_project(project)

    def _target_folder_id(self) -> int | None:
        """The folder new items and pastes go into.

        The selected folder, else the selected project's folder, else the
        top level (None).
        """
        if self._selected is None:
            return None
        kind, row_id = self._selected
        if kind == "folder":
            return row_id
        project = self.storage.get_project(row_id)
        return project.folder_id if project is not None else None

    def add_project(self) -> None:
        """Open the project panel in create mode for the target folder."""
        target = self._target_folder_id()
        self._selected = None
        self.tree.setCurrentItem(None)
        self.error_label.setText("")
        self.folder_panel.hide()
        self.panel.show_new(target)
        self.panel.show()
        self.panel_scroll.show()
        self.panel.name_input.setFocus()

    def add_folder(self) -> None:
        """Open the folder panel in create mode for the target folder."""
        target = self._target_folder_id()
        self._selected = None
        self.tree.setCurrentItem(None)
        self.error_label.setText("")
        self.panel.hide()
        self.folder_panel.show_new(target)
        self.folder_panel.show()
        self.panel_scroll.show()
        self.folder_panel.name_input.setFocus()

    def _add_subproject(self) -> None:
        """Open the subproject dialog for the shown project; create on accept."""
        if self.panel.project_id is None:
            self.error_label.setText(tr("select a project first"))
            return
        self.error_label.setText("")
        dialog = SubprojectDialog(self.storage, self.panel.project_id, self)
        if dialog.exec():
            self.panel.refresh_subprojects()

    def _edit_subproject(self) -> None:
        """Open the subproject dialog in edit mode for the selected row; update on accept."""
        subproject_id = self.panel.selected_subproject_id()
        if subproject_id is None or self.panel.project_id is None:
            self.error_label.setText(tr("select a subproject first"))
            return
        subproject = next(
            (
                sub
                for sub in self.storage.list_subprojects(self.panel.project_id)
                if sub.id == subproject_id
            ),
            None,
        )
        if subproject is None:
            self.error_label.setText(tr("select a subproject first"))
            return
        self.error_label.setText("")
        dialog = SubprojectDialog(
            self.storage, self.panel.project_id, self, subproject=subproject
        )
        if dialog.exec():
            self.panel.refresh_subprojects()

    def _delete_subproject(self) -> None:
        """Delete the selected subproject after confirmation; renumber the list."""
        subproject_id = self.panel.selected_subproject_id()
        if subproject_id is None or self.panel.project_id is None:
            self.error_label.setText(tr("select a subproject first"))
            return
        subproject = next(
            (
                sub
                for sub in self.storage.list_subprojects(self.panel.project_id)
                if sub.id == subproject_id
            ),
            None,
        )
        if subproject is None:
            self.error_label.setText(tr("select a subproject first"))
            return
        if not confirm_yes_no(
            self,
            tr("Delete subproject"),
            trf('Delete the subproject "{label}"?', label=subproject.name),
        ):
            return
        self.storage.delete_subproject(subproject.id)
        self.error_label.setText("")
        self.panel.refresh_subprojects()

    def _add_phase(self) -> None:
        """Open the phase dialog for the shown project; create on accept."""
        if self.panel.project_id is None:
            self.error_label.setText(tr("select a project first"))
            return
        self.error_label.setText("")
        dialog = PhaseDialog(self.storage, self.panel.project_id, self)
        if dialog.exec():
            self.panel.refresh_phases()

    def _edit_phase(self) -> None:
        """Open the phase dialog in edit mode for the selected row; update on accept."""
        phase_id = self.panel.selected_phase_id()
        if phase_id is None or self.panel.project_id is None:
            self.error_label.setText(tr("select a phase first"))
            return
        phase = next(
            (
                ph
                for ph in self.storage.list_phases(self.panel.project_id)
                if ph.id == phase_id
            ),
            None,
        )
        if phase is None:
            self.error_label.setText(tr("select a phase first"))
            return
        self.error_label.setText("")
        dialog = PhaseDialog(self.storage, self.panel.project_id, self, phase=phase)
        if dialog.exec():
            self.panel.refresh_phases()

    def _delete_phase(self) -> None:
        """Delete the selected phase after confirmation; renumber the list."""
        phase_id = self.panel.selected_phase_id()
        if phase_id is None or self.panel.project_id is None:
            self.error_label.setText(tr("select a phase first"))
            return
        phase = next(
            (
                ph
                for ph in self.storage.list_phases(self.panel.project_id)
                if ph.id == phase_id
            ),
            None,
        )
        if phase is None:
            self.error_label.setText(tr("select a phase first"))
            return
        if not confirm_yes_no(
            self,
            tr("Delete phase"),
            trf('Delete the phase "{label}"?', label=phase.name),
        ):
            return
        self.storage.delete_phase(phase.id)
        self.error_label.setText("")
        self.panel.refresh_phases()

    def _save_panel(self) -> None:
        """Create or update the project from the panel's fields.

        The folder picker decides the containing folder: a new project is
        created inside the picked folder; an edited project is moved into it
        (via ``move_project``, appended at the end) when the picked folder
        differs from its current one.
        """
        # subproject changes (the drag'n'drop order) are stored first,
        # before the project data itself
        pending_order = self.panel.pending_subproject_order()
        if pending_order and self.panel.project_id is not None:
            try:
                self.storage.reorder_subprojects(self.panel.project_id, pending_order)
            except ValidationError as exc:
                self.panel.set_error(str(exc))
                return
            self.panel.clear_pending_subproject_order()
        pending_phase_order = self.panel.pending_phase_order()
        if pending_phase_order and self.panel.project_id is not None:
            try:
                self.storage.reorder_phases(self.panel.project_id, pending_phase_order)
            except ValidationError as exc:
                self.panel.set_error(str(exc))
                return
            self.panel.clear_pending_phase_order()
        values = self.panel.field_values()
        folder_id = self.panel.selected_folder_id()
        moved = False
        try:
            if self.panel.creating:
                project = self.storage.create_project(
                    folder_id=folder_id, **values
                )
            else:
                project = self.storage.update_project(self.panel.project_id, **values)
                if project is not None and folder_id != project.folder_id:
                    project = self.storage.move_project(project.id, folder_id)
                    moved = True
        except ValidationError as exc:
            self.panel.set_error(str(exc))
            return
        if project is None:
            self.panel.set_error(tr("project does not exist"))
            return
        self.panel.set_error("")
        self.error_label.setText("")
        if folder_id is not None and (self.panel.creating or moved):
            self.collapse_tracker.collapsed.discard(folder_id)  # reveal the saved project
        self.refresh()
        self._select_entry("project", project.id)

    def _save_folder_panel(self) -> None:
        """Create or update the folder from the folder panel's fields."""
        values = self.folder_panel.field_values()
        try:
            if self.folder_panel.creating:
                folder = self.storage.create_folder(
                    parent_id=self.folder_panel.parent_id, **values
                )
            else:
                folder = self.storage.update_folder(
                    self.folder_panel.folder_id, **values
                )
        except ValidationError as exc:
            self.folder_panel.set_error(str(exc))
            return
        if folder is None:
            self.folder_panel.set_error(tr("folder does not exist"))
            return
        self.folder_panel.set_error("")
        self.error_label.setText("")
        if self.folder_panel.creating and self.folder_panel.parent_id is not None:
            self.collapse_tracker.collapsed.discard(self.folder_panel.parent_id)
        self.refresh()
        self._select_entry("folder", folder.id)

    def _delete_panel_project(self) -> None:
        """Delete the panel's project after confirmation (hides via refresh)."""
        if self.panel.creating or self.panel.project_id is None:
            return
        project = self.storage.get_project(self.panel.project_id)
        if project is not None:
            self._confirm_delete(project)

    def _delete_panel_folder(self) -> None:
        """Delete the folder panel's folder after confirmation."""
        if self.folder_panel.creating or self.folder_panel.folder_id is None:
            return
        folder = self.storage.get_folder(self.folder_panel.folder_id)
        if folder is not None:
            self._confirm_delete_folder(folder)

    def _confirm_delete(self, project: Project) -> bool:
        """Delete the project after confirmation; return True when deleted."""
        if not confirm_yes_no(
            self,
            tr("Delete project"),
            trf('Delete "{name}" and all its line items?', name=project.name),
        ):
            return False
        self.storage.delete_project(project.id)
        self.window.close_project_tab(project.id)
        self._selected = None
        self.error_label.setText("")
        self.refresh()
        return True

    def _confirm_delete_folder(self, folder: Folder) -> bool:
        """Delete the folder after confirmation; return True when deleted.

        Subfolders are removed recursively; the contained projects move to
        the deleted folder's parent instead of being deleted.
        """
        if not confirm_yes_no(
            self,
            tr("Delete folder"),
            trf(
                'Delete "{name}" and all its subfolders? '
                "The projects inside move to the parent folder.",
                name=folder.name,
            ),
        ):
            return False
        self.storage.delete_folder(folder.id)
        self._selected = None
        self.error_label.setText("")
        self.refresh()
        return True

    def delete_selected(self) -> None:
        """Delete the selected project or folder after confirmation."""
        if self._selected is None:
            self.error_label.setText(tr("select a project or folder first"))
            return
        kind, row_id = self._selected
        if kind == "folder":
            folder = self.storage.get_folder(row_id)
            if folder is not None:
                self._confirm_delete_folder(folder)
            return
        project = self.storage.get_project(row_id)
        if project is None:
            self.error_label.setText(tr("select a project or folder first"))
            return
        self._confirm_delete(project)

    def copy_selected(self) -> None:
        """Place the selected entry on the clipboard as a copy."""
        if self._selected is None:
            self.error_label.setText(tr("select a project or folder first"))
            return
        kind, row_id = self._selected
        self._clipboard = (kind, row_id, "copy")
        self.error_label.setText("")

    def cut_selected(self) -> None:
        """Place the selected entry on the clipboard as a cut (move on paste)."""
        if self._selected is None:
            self.error_label.setText(tr("select a project or folder first"))
            return
        kind, row_id = self._selected
        self._clipboard = (kind, row_id, "cut")
        self.error_label.setText("")

    def paste_clipboard(self) -> None:
        """Insert the clipboard content into the target folder.

        A cut moves the element and clears the clipboard; a copy deep-copies
        it and keeps the clipboard. Validation errors (e.g. moving a folder
        into its own descendant) are shown in the error label.
        """
        if self._clipboard is None:
            self.error_label.setText(tr("clipboard is empty"))
            return
        kind, row_id, operation = self._clipboard
        target = self._target_folder_id()
        try:
            if operation == "cut":
                if kind == "folder":
                    moved = self.storage.move_folder(row_id, target)
                else:
                    moved = self.storage.move_project(row_id, target)
            elif kind == "folder":
                moved = self.storage.copy_folder(row_id, target)
            else:
                moved = self.storage.copy_project(row_id, target)
        except ValidationError as exc:
            self.error_label.setText(str(exc))
            return
        if moved is None:
            self.error_label.setText(
                tr("folder does not exist")
                if kind == "folder"
                else tr("project does not exist")
            )
            return
        if operation == "cut":
            self._clipboard = None
        if target is not None:
            self.collapse_tracker.collapsed.discard(target)  # reveal the pasted element
        self.error_label.setText("")
        self.refresh()
        self._select_entry(kind, moved.id)

    def duplicate_selected(self) -> None:
        """Copy the selected entry into its own parent folder."""
        if self._selected is None:
            self.error_label.setText(tr("select a project or folder first"))
            return
        kind, row_id = self._selected
        try:
            if kind == "folder":
                folder = self.storage.get_folder(row_id)
                if folder is None:
                    self.error_label.setText(tr("folder does not exist"))
                    return
                duplicate = self.storage.copy_folder(row_id, folder.parent_id)
            else:
                project = self.storage.get_project(row_id)
                if project is None:
                    self.error_label.setText(tr("project does not exist"))
                    return
                duplicate = self.storage.copy_project(row_id, project.folder_id)
        except ValidationError as exc:
            self.error_label.setText(str(exc))
            return
        self.error_label.setText("")
        self.refresh()
        self._select_entry(kind, duplicate.id)

    def _manual_siblings(self, kind: str, parent_id, exclude_id=None) -> list:
        """The storage rows of a group in manual order (position, name, id)."""
        if kind == "folder":
            rows = [f for f in self.storage.list_folders() if f.parent_id == parent_id]
        else:
            rows = [p for p in self.storage.list_projects() if p.folder_id == parent_id]
        rows = [row for row in rows if row.id != exclude_id]
        return sorted(rows, key=manual_order_key)

    def _is_self_or_descendant(self, folder_id: int, candidate_id: int) -> bool:
        """Whether candidate_id is folder_id itself or one of its descendants."""
        folders = {f.id: f for f in self.storage.list_folders()}
        current = folders.get(candidate_id)
        while current is not None:
            if current.id == folder_id:
                return True
            current = folders.get(current.parent_id)
        return False

    def drop_target(self, dragged, target_item, indicator):
        """The ``(parent_id, index)`` of a drop, or None when it is invalid.

        ``dragged`` is the ``(kind, id)`` recorded at drag start,
        ``target_item`` the item under the cursor (None over the empty
        viewport), and ``indicator`` the drop indicator position. Indices
        are manual-order indices within the target group; None appends at
        the end. Computed in manual order, so it is correct even while a
        header-click sort is active.
        """
        if dragged is None:
            return None
        kind, row_id = dragged
        if target_item is None or indicator == QAbstractItemView.OnViewport:
            return (None, None)  # top level, appended
        target_kind, target_id = target_item.data(0, Qt.ItemDataRole.UserRole)
        if indicator == QAbstractItemView.OnItem:
            if target_kind == "folder":
                if kind == "folder" and self._is_self_or_descendant(row_id, target_id):
                    return None
                return (target_id, None)  # into the folder, appended
            if kind != "project":  # folder onto a project: invalid
                return None
            project = self.storage.get_project(target_id)
            if project is None:
                return None
            siblings = self._manual_siblings("project", project.folder_id, row_id)
            index = next(
                (i for i, p in enumerate(siblings) if p.id == target_id), len(siblings)
            )
            return (project.folder_id, index + 1)  # after that project
        # AboveItem / BelowItem: reorder at the anchor within its group
        if target_kind != kind:
            return None
        if kind == "folder":
            target = self.storage.get_folder(target_id)
            parent_id = target.parent_id if target is not None else None
        else:
            target = self.storage.get_project(target_id)
            parent_id = target.folder_id if target is not None else None
        if target is None:
            return None
        siblings = self._manual_siblings(kind, parent_id, row_id)
        index = next(
            (i for i, row in enumerate(siblings) if row.id == target_id), len(siblings)
        )
        if indicator == QAbstractItemView.BelowItem:
            index += 1
        return (parent_id, index)

    def handle_drop(self, dragged, target_item, indicator) -> None:
        """Execute a drop resolved by ``drop_target``; show errors in the label."""
        target = self.drop_target(dragged, target_item, indicator)
        if dragged is None or target is None:
            return
        kind, row_id = dragged
        parent_id, index = target
        try:
            if kind == "folder":
                moved = self.storage.move_folder(row_id, parent_id, index)
            else:
                moved = self.storage.move_project(row_id, parent_id, index)
        except ValidationError as exc:
            self.error_label.setText(str(exc))
            return
        if moved is None:
            return
        self.sort.clear()  # show the manual order
        self.error_label.setText("")
        if parent_id is not None:
            self.collapse_tracker.collapsed.discard(parent_id)  # reveal the moved item
        self.refresh()
        self._select_entry(kind, row_id)
