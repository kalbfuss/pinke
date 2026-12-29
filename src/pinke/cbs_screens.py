"""CBS template overview and entry editor tabs."""
from __future__ import annotations
from typing import TYPE_CHECKING

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QAbstractItemView,
    QLabel,
    QSplitter,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from pinke.cbs import localized_entry_label, localized_entry_title
from pinke.i18n import tr, trf
from pinke.models import manual_order_key
from pinke.panels import CbsEntryEditorPanel, CbsTemplateEditorPanel, FolderEditorPanel
from pinke.uistyle import apply_title_role, make_error_label
from pinke.validation import ValidationError
from pinke.ui_columns import ColumnConfig
from pinke.ui_helpers import (
    DEFAULT_PANEL_WIDTH,
    PANEL_MINIMUM_WIDTH,
    SPLITTER_HANDLE_WIDTH,
    PanelWidthController,
    confirm_yes_no,
)
from pinke.ui_trees import (
    CollapseTracker,
    ConfiguredTree,
    OverviewTree,
    TreeSort,
    kind_icon,
    retranslate_tree,
    set_tree_cells,
    visible_row_keys,
)

if TYPE_CHECKING:
    from pinke.app import MainWindow

CBS_ENTRY_COLUMNS: list[tuple[str, str, bool]] = [
    ("code", "Code", True),
    ("description", "Description", False),
]
"""Entry tree columns as (key, header msgid, locked); both are always visible."""

CBS_ENTRY_PANEL_WIDTH_SETTING_KEY = "cbsEntryPanel/width"
"""QSettings key of the persisted CBS entry detail panel width."""

CBS_TEMPLATE_COLUMNS: list[tuple[str, str, bool]] = [
    ("name", "Template", True),
    ("description", "Description", False),
]
"""Template tree columns as (key, header msgid, locked); both are always visible."""

CBS_TEMPLATES_PANEL_WIDTH_SETTING_KEY = "cbsTemplatesPanel/width"
"""QSettings key of the persisted CBS overview detail panel width."""


def _entry_collapse_key(item: QTreeWidgetItem):
    """The collapse-tracking key of an entry-tree node: the entry id, else None."""
    return item.data(0, Qt.ItemDataRole.UserRole)


def _template_collapse_key(item: QTreeWidgetItem):
    """The collapse-tracking key of a template-tree node: a folder's id, else None."""
    kind, row_id = item.data(0, Qt.ItemDataRole.UserRole)
    return row_id if kind == "folder" else None


class CbsManagerScreen(QWidget):
    """CBS overview tab: template folders and templates as a tree, panels right.

    Like the project overview: clicking a node opens its editable detail
    panel (folder or template) right of the tree; double-clicking a
    template opens its entry editor in its own tab. The toolbar actions act
    on the selected node; drag'n'drop reorders nodes and moves them into
    folders; Copy/Cut/Paste/Duplicate work on a session clipboard; folder
    nodes expand and collapse. Template folders (kind "template") are a
    separate hierarchy from project folders.
    """

    def __init__(self, window: "MainWindow", **kwargs) -> None:
        super().__init__(**kwargs)
        self.window = window
        self.storage = window.storage
        self._rows: list[tuple[str, int]] = []  # visible (kind, id), display order
        self._items: dict[tuple[str, int], QTreeWidgetItem] = {}
        self._selected: tuple[str, int] | None = None
        self.collapse_tracker = CollapseTracker()  # template folder ids the user collapsed
        self._clipboard: tuple[str, int, str] | None = None  # (kind, id, operation)
        self._syncing = False  # True while the tree is rebuilt programmatically

        self.title_label = QLabel()
        apply_title_role(self.title_label)
        self.tree = OverviewTree(
            self, [label for _key, label, _locked in CBS_TEMPLATE_COLUMNS]
        )
        self.sort = TreeSort(self.tree, on_change=self.refresh)
        self.column_config = ColumnConfig(
            self.tree, window.settings, "cbs-templates", CBS_TEMPLATE_COLUMNS
        )
        # alias kept for call sites and tests
        self.column_widths = self.column_config.column_widths
        self.tree.itemSelectionChanged.connect(self._on_selection)
        self.tree.itemClicked.connect(self._on_item_clicked)
        self.tree.itemDoubleClicked.connect(self._on_double_click)
        self.collapse_tracker.attach(
            self.tree, _template_collapse_key, lambda: self._syncing, self._reindex_rows
        )
        self.error_label = make_error_label()

        self.panel = CbsTemplateEditorPanel(self.storage, window.settings, self)
        self.folder_panel = FolderEditorPanel(self.storage, window.settings, self)
        self.panel_container = QWidget()
        container_layout = QVBoxLayout(self.panel_container)
        container_layout.setContentsMargins(0, 0, 0, 0)
        container_layout.addWidget(self.panel)
        container_layout.addWidget(self.folder_panel)
        self.panel.hide()
        self.folder_panel.hide()
        self.panel_container.setMinimumWidth(PANEL_MINIMUM_WIDTH)
        self.panel_container.hide()
        self.panel.save_button.clicked.connect(self._save_panel)
        self.panel.delete_button.clicked.connect(self._delete_panel_template)
        self.panel.close_button.clicked.connect(self._close_panels)
        self.folder_panel.save_button.clicked.connect(self._save_folder_panel)
        self.folder_panel.delete_button.clicked.connect(self._delete_panel_folder)
        self.folder_panel.close_button.clicked.connect(self._close_panels)

        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        self.splitter.addWidget(self.tree)
        self.splitter.addWidget(self.panel_container)
        self.splitter.setStretchFactor(0, 1)
        self.splitter.setStretchFactor(1, 0)
        self.splitter.setChildrenCollapsible(False)
        self.splitter.setHandleWidth(SPLITTER_HANDLE_WIDTH)
        self.panel_width = PanelWidthController(
            self.splitter,
            self.panel_container,
            window.settings,
            CBS_TEMPLATES_PANEL_WIDTH_SETTING_KEY,
            DEFAULT_PANEL_WIDTH,
            PANEL_MINIMUM_WIDTH,
            parent=self,
        )
        self.panel_width.watch_panel(self.panel)
        self.panel_width.watch_panel(self.folder_panel)

        layout = QVBoxLayout(self)
        layout.addWidget(self.title_label)
        layout.addWidget(self.splitter, 1)
        layout.addWidget(self.error_label)

        self.retranslate()

    def retranslate(self) -> None:
        """Re-apply the active language to all visible texts of this screen."""
        self.title_label.setText(tr("CBS templates"))
        retranslate_tree(self.tree)
        self.panel.retranslate()
        self.folder_panel.retranslate()
        self.refresh()

    def refresh(self) -> None:
        """Rebuild the tree from storage, keeping selection and expansion state."""
        folders = self.storage.list_folders("template")
        templates = self.storage.list_templates()
        folder_children: dict[int | None, list] = {}
        for folder in folders:
            folder_children.setdefault(folder.parent_id, []).append(folder)
        template_children: dict[int | None, list] = {}
        for template in templates:
            template_children.setdefault(template.folder_id, []).append(template)

        self._syncing = True
        self.tree.clear()
        self._items = {}

        def build(parent_item: QTreeWidgetItem | None, parent_id: int | None) -> None:
            entries = [
                ("folder", folder.name, (folder.name, folder.description), folder)
                for folder in folder_children.get(parent_id, [])
            ]
            entries += [
                (
                    "template",
                    template.name,
                    (template.name, template.description),
                    template,
                )
                for template in template_children.get(parent_id, [])
            ]
            for kind, _name, cells, obj in self.sort.ordered(entries):
                item = QTreeWidgetItem()
                item.setIcon(0, kind_icon(kind))
                set_tree_cells(self.tree, item, cells)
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
        self._reindex_rows()
        if self._selected not in self._items:
            self._selected = None
        else:
            self._syncing = True
            self.tree.setCurrentItem(self._items[self._selected])
            self._syncing = False
        if (
            not self.panel.creating
            and self.panel.template_id is not None
            and self.storage.get_template(self.panel.template_id) is None
        ):
            self._close_panels()  # the panel's template no longer exists
        if (
            not self.folder_panel.creating
            and self.folder_panel.folder_id is not None
            and self.storage.get_folder(self.folder_panel.folder_id) is None
        ):
            self._close_panels()  # the panel's folder no longer exists

    def _reindex_rows(self) -> None:
        """Rebuild the visible row list in display order from the tree."""
        self._rows = visible_row_keys(self.tree)

    def max_tree_level(self) -> int:
        """The deepest node level in the tree, 1 when the tree is empty."""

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

    # -- selection and the detail panels ------------------------------------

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
        """Show the detail panel for the clicked node, even if already selected."""
        kind, row_id = item.data(0, Qt.ItemDataRole.UserRole)
        self._selected = (kind, row_id)
        self._show_panel_for(kind, row_id)

    def _show_panel_for(self, kind: str, row_id: int) -> None:
        """Open the matching detail panel in edit mode for the given node."""
        if kind == "folder":
            folder = self.storage.get_folder(row_id)
            if folder is not None:
                self.panel.hide()
                self.folder_panel.show_folder(folder)
                self.folder_panel.show()
                self.panel_container.show()
        else:
            template = self.storage.get_template(row_id)
            if template is not None:
                self.folder_panel.hide()
                self.panel.show_template(template)
                self.panel.show()
                self.panel_container.show()

    def _close_panels(self) -> None:
        """Hide both detail panels and their container."""
        self.panel.hide()
        self.folder_panel.hide()
        self.panel_container.hide()

    def _select_entry(self, kind: str, row_id: int) -> None:
        """Select the node's row (expanding its ancestors) and show its panel."""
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

    def _on_double_click(self, item: QTreeWidgetItem, column: int) -> None:
        """Open the double-clicked template in its own editor tab."""
        kind, row_id = item.data(0, Qt.ItemDataRole.UserRole)
        if kind == "template":
            template = self.storage.get_template(row_id)
            if template is not None:
                self.window.open_template(template)

    def selected_template_id(self) -> int | None:
        """Return the selected tree template's ID, excluding folder selections."""
        if self._selected is None:
            return None
        kind, row_id = self._selected
        if kind != "template":
            return None
        template = self.storage.get_template(row_id)
        return template.id if template is not None else None

    def open_template(self, template) -> None:
        """Ask the main window to open the template's editor tab."""
        self.window.open_template(template)

    # -- create / save / delete ----------------------------------------------

    def _target_folder_id(self) -> int | None:
        """The template folder new items and pastes go into.

        The selected folder, else the selected template's folder, else the
        top level (None).
        """
        if self._selected is None:
            return None
        kind, row_id = self._selected
        if kind == "folder":
            return row_id
        template = self.storage.get_template(row_id)
        return template.folder_id if template is not None else None

    def add_template(self) -> None:
        """Open the template panel in create mode for the target folder."""
        target = self._target_folder_id()
        self._selected = None
        self.tree.setCurrentItem(None)
        self.error_label.setText("")
        self.folder_panel.hide()
        self.panel.show_new(target)
        self.panel.show()
        self.panel_container.show()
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
        self.panel_container.show()
        self.folder_panel.name_input.setFocus()

    def _save_panel(self) -> None:
        """Create or update the template from the panel's fields."""
        values = self.panel.field_values()
        try:
            if self.panel.creating:
                template = self.storage.create_template(
                    folder_id=self.panel.folder_id, **values
                )
            else:
                template = self.storage.update_template(
                    self.panel.template_id, **values
                )
        except ValidationError as exc:
            self.panel.set_error(str(exc))
            return
        if template is None:
            self.panel.set_error(tr("template does not exist"))
            return
        self.panel.set_error("")
        self.error_label.setText("")
        folder_id = template.folder_id
        if folder_id is not None:
            self.collapse_tracker.collapsed.discard(folder_id)  # reveal the saved template
        self.refresh()
        self._select_entry("template", template.id)

    def _save_folder_panel(self) -> None:
        """Create or update the template folder from the folder panel's fields."""
        values = self.folder_panel.field_values()
        try:
            if self.folder_panel.creating:
                folder = self.storage.create_folder(
                    parent_id=self.folder_panel.parent_id, kind="template", **values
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

    def _delete_panel_template(self) -> None:
        """Delete the panel's template after confirmation (hides via refresh)."""
        if self.panel.creating or self.panel.template_id is None:
            return
        template = self.storage.get_template(self.panel.template_id)
        if template is not None:
            self._confirm_delete_template(template)

    def _delete_panel_folder(self) -> None:
        """Delete the folder panel's folder after confirmation."""
        if self.folder_panel.creating or self.folder_panel.folder_id is None:
            return
        folder = self.storage.get_folder(self.folder_panel.folder_id)
        if folder is not None:
            self._confirm_delete_folder(folder)

    def _confirm_delete_template(self, template) -> bool:
        """Delete the template after confirmation; return True when deleted."""
        if not confirm_yes_no(
            self,
            tr("Delete template"),
            trf('Delete the template "{name}" and all its entries?', name=template.name),
        ):
            return False
        try:
            self.storage.delete_template(template.id)
        except ValidationError as exc:
            self.error_label.setText(str(exc))
            return False
        self.window.close_template_tab(template.id)
        self._selected = None
        self.error_label.setText("")
        self.refresh()
        return True

    def _confirm_delete_folder(self, folder) -> bool:
        """Delete the template folder after confirmation; return True when deleted.

        Subfolders are removed recursively; the contained templates move to
        the deleted folder's parent instead of being deleted.
        """
        if not confirm_yes_no(
            self,
            tr("Delete folder"),
            trf(
                'Delete "{name}" and all its subfolders? '
                "The templates inside move to the parent folder.",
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
        """Delete the selected template or folder after confirmation."""
        if self._selected is None:
            self.error_label.setText(tr("select a template or folder first"))
            return
        kind, row_id = self._selected
        if kind == "folder":
            folder = self.storage.get_folder(row_id)
            if folder is not None:
                self._confirm_delete_folder(folder)
            return
        template = self.storage.get_template(row_id)
        if template is None:
            self.error_label.setText(tr("select a template or folder first"))
            return
        self._confirm_delete_template(template)

    # -- clipboard -----------------------------------------------------------

    def copy_selected(self) -> None:
        """Place the selected node on the clipboard as a copy."""
        if self._selected is None:
            self.error_label.setText(tr("select a template or folder first"))
            return
        kind, row_id = self._selected
        self._clipboard = (kind, row_id, "copy")
        self.error_label.setText("")

    def cut_selected(self) -> None:
        """Place the selected node on the clipboard as a cut (move on paste)."""
        if self._selected is None:
            self.error_label.setText(tr("select a template or folder first"))
            return
        kind, row_id = self._selected
        self._clipboard = (kind, row_id, "cut")
        self.error_label.setText("")

    def paste_clipboard(self) -> None:
        """Insert the clipboard content into the target folder.

        A cut moves the node and clears the clipboard; a copy deep-copies it
        (a template copy includes all entries and gets a unique name) and
        keeps the clipboard. Validation errors (e.g. moving a folder into
        its own descendant) are shown in the error label.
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
                    moved = self.storage.move_template(row_id, target)
            elif kind == "folder":
                moved = self.storage.copy_folder(row_id, target)
            else:
                moved = self.storage.copy_template(row_id, target)
        except ValidationError as exc:
            self.error_label.setText(str(exc))
            return
        if moved is None:
            self.error_label.setText(
                tr("folder does not exist")
                if kind == "folder"
                else tr("template does not exist")
            )
            return
        if operation == "cut":
            self._clipboard = None
        if target is not None:
            self.collapse_tracker.collapsed.discard(target)  # reveal the pasted node
        self.error_label.setText("")
        self.refresh()
        self._select_entry(kind, moved.id)

    def duplicate_selected(self) -> None:
        """Copy the selected node into its own parent folder."""
        if self._selected is None:
            self.error_label.setText(tr("select a template or folder first"))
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
                template = self.storage.get_template(row_id)
                if template is None:
                    self.error_label.setText(tr("template does not exist"))
                    return
                duplicate = self.storage.copy_template(row_id, template.folder_id)
        except ValidationError as exc:
            self.error_label.setText(str(exc))
            return
        self.error_label.setText("")
        self.refresh()
        self._select_entry(kind, duplicate.id)

    # -- drag'n'drop ---------------------------------------------------------

    def _manual_siblings(self, kind: str, parent_id, exclude_id=None) -> list:
        """The stored nodes of a group in manual order (position, name, id)."""
        if kind == "folder":
            rows = [f for f in self.storage.list_folders("template") if f.parent_id == parent_id]
        else:
            rows = [t for t in self.storage.list_templates() if t.folder_id == parent_id]
        rows = [row for row in rows if row.id != exclude_id]
        return sorted(rows, key=manual_order_key)

    def _is_self_or_descendant(self, folder_id: int, candidate_id: int) -> bool:
        """Whether candidate_id is folder_id itself or one of its descendants."""
        folders = {f.id: f for f in self.storage.list_folders("template")}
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
        the end.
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
            if kind != "template":  # folder onto a template: invalid
                return None
            template = self.storage.get_template(target_id)
            if template is None:
                return None
            siblings = self._manual_siblings("template", template.folder_id, row_id)
            index = next(
                (i for i, t in enumerate(siblings) if t.id == target_id), len(siblings)
            )
            return (template.folder_id, index + 1)  # after that template
        # AboveItem / BelowItem: reorder at the anchor within its group
        if target_kind != kind:
            return None
        if kind == "folder":
            target = self.storage.get_folder(target_id)
            parent_id = target.parent_id if target is not None else None
        else:
            target = self.storage.get_template(target_id)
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
                moved = self.storage.move_template(row_id, parent_id, index)
        except ValidationError as exc:
            self.error_label.setText(str(exc))
            return
        if moved is None:
            return
        self.sort.clear()  # show the manual order
        self.error_label.setText("")
        if parent_id is not None:
            self.collapse_tracker.collapsed.discard(parent_id)  # reveal the moved node
        self.refresh()
        self._select_entry(kind, row_id)

    # -- expand / collapse ----------------------------------------------------

    def expand_all(self) -> None:
        """Expand every folder in the tree."""
        self.collapse_tracker.expand_all(self.tree, self._reindex_rows)

    def collapse_all(self) -> None:
        """Collapse every folder in the tree."""
        self.collapse_tracker.collapse_all(
            self.tree,
            {f.id for f in self.storage.list_folders("template")},
            self._reindex_rows,
        )

    def expand_to_level(self, level: int) -> None:
        """Show exactly the nodes up to the given 1-based level."""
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


class CbsEntriesScreen(QWidget):
    """Entry editor tab for one CBS template: entry tree plus a detail panel.

    The entries render as a tree (columns Code, Description) with native
    expand/collapse of nodes with children — like the cost overview of a
    project. Clicking a node opens the ``CbsEntryEditorPanel`` right of
    the tree in edit mode; the Add action opens it in create mode. The
    toolbar actions apply to the selected node: Add, Up, Down, In, Out,
    Delete, Copy, Cut, Paste, Duplicate, Expand all, Collapse all, Expand
    to level…. Column widths are content-fitted (content plus the spacing
    allowance) via ``ColumnConfig``; the expansion state is kept for the
    session via ``CollapseTracker``.
    """

    title_changed = Signal(str)

    def __init__(self, window: "MainWindow", **kwargs) -> None:
        super().__init__(**kwargs)
        self.window = window
        self.storage = window.storage
        self.template = None
        self._selected_id: int | None = None
        self._syncing = False  # True while the tree is rebuilt programmatically
        self._clipboard: tuple[int, str] | None = None  # (entry id, "copy"/"cut")

        self.title_label = QLabel("")
        apply_title_role(self.title_label)
        self.entries_tree = ConfiguredTree(["Code", "Description"])
        self.column_config = ColumnConfig(
            self.entries_tree, window.settings, "cbs-entries", CBS_ENTRY_COLUMNS
        )
        self.column_widths = self.column_config.column_widths  # alias for tests
        self.collapse_tracker = CollapseTracker()
        self.collapse_tracker.attach(
            self.entries_tree, _entry_collapse_key, lambda: self._syncing, lambda: None
        )
        self.entries_tree.itemSelectionChanged.connect(self._on_selection)
        self.error_label = make_error_label()

        # detail panel right of the tree, like the project/line-item panels
        self.panel = CbsEntryEditorPanel(self)
        self.panel_container = QWidget()
        container_layout = QVBoxLayout(self.panel_container)
        container_layout.setContentsMargins(0, 0, 0, 0)
        container_layout.addWidget(self.panel)
        self.panel.hide()
        self.panel_container.setMinimumWidth(PANEL_MINIMUM_WIDTH)
        self.panel_container.hide()
        self.panel.save_button.clicked.connect(self._save_panel)
        self.panel.delete_button.clicked.connect(self.delete_selected)
        self.panel.close_button.clicked.connect(self._close_panel)

        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        self.splitter.addWidget(self.entries_tree)
        self.splitter.addWidget(self.panel_container)
        self.splitter.setStretchFactor(0, 1)
        self.splitter.setStretchFactor(1, 0)
        self.splitter.setChildrenCollapsible(False)
        self.splitter.setHandleWidth(SPLITTER_HANDLE_WIDTH)
        self.panel_width = PanelWidthController(
            self.splitter,
            self.panel_container,
            window.settings,
            CBS_ENTRY_PANEL_WIDTH_SETTING_KEY,
            DEFAULT_PANEL_WIDTH,
            PANEL_MINIMUM_WIDTH,
            parent=self,
        )
        self.panel_width.watch_panel(self.panel)

        layout = QVBoxLayout(self)
        layout.addWidget(self.title_label)
        layout.addWidget(self.splitter, 1)
        layout.addWidget(self.error_label)

        self.retranslate()

    def retranslate(self) -> None:
        """Re-apply the active language to all visible texts of this screen."""
        retranslate_tree(self.entries_tree)
        self.panel.retranslate()
        self.refresh()

    def open_template(self, template) -> None:
        """Bind this tab to a template and show its entries."""
        self.template = template
        self._selected_id = None
        self._clipboard = None
        self.title_label.setText(template.name)
        self.error_label.setText("")
        self.collapse_tracker.collapsed.clear()
        self.refresh()

    def selected_template_id(self) -> int | None:
        """Return the open editor template's ID when a template is bound."""
        return self.template.id if self.template is not None else None

    def _entries(self) -> list:
        """The template's entries in tree order (empty without a template)."""
        if self.template is None:
            return []
        return self.storage.entries_for_template(self.template.id)

    def _entry_by_id(self, entry_id: int):
        """The entry with the given id in the bound template, if any."""
        if self.template is None:
            return None
        return self.template.entry_by_id(entry_id)

    def refresh(self) -> None:
        """Rebuild the entry tree from storage, keeping selection and expansion."""
        if self.template is None:
            return
        self.template = self.storage.get_template(self.template.id)
        if self.template is None:
            return
        self.title_label.setText(self.template.name)
        self.title_changed.emit(self.template.name)
        entries = self._entries()
        self._syncing = True
        try:
            self.entries_tree.clear()
            by_parent: dict[int | None, list] = {}
            for entry in entries:
                by_parent.setdefault(entry.parent_id, []).append(entry)

            def build(parent_item, parent_id) -> None:
                for entry in by_parent.get(parent_id, []):
                    item = QTreeWidgetItem()
                    set_tree_cells(
                        self.entries_tree,
                        item,
                        (entry.code, localized_entry_title(self.template, entry)),
                    )
                    item.setData(0, Qt.ItemDataRole.UserRole, entry.id)
                    if parent_item is None:
                        self.entries_tree.addTopLevelItem(item)
                    else:
                        parent_item.addChild(item)
                    build(item, entry.id)

            build(None, None)

            def restore(item: QTreeWidgetItem) -> None:
                key = item.data(0, Qt.ItemDataRole.UserRole)
                if item.childCount():
                    item.setExpanded(key not in self.collapse_tracker.collapsed)
                if key == self._selected_id:
                    self.entries_tree.setCurrentItem(item)
                for index in range(item.childCount()):
                    restore(item.child(index))

            for index in range(self.entries_tree.topLevelItemCount()):
                restore(self.entries_tree.topLevelItem(index))
        finally:
            self._syncing = False

    # -- selection and the detail panel -----------------------------------

    def _on_selection(self) -> None:
        """Open the detail panel for the clicked entry node."""
        if self._syncing:
            return
        selected = self.entries_tree.selectedItems()
        if selected:
            self.select_entry(selected[0].data(0, Qt.ItemDataRole.UserRole))

    def select_entry(self, entry_id: int) -> None:
        """Select the entry node and show the entry in the detail panel."""
        entry = self._entry_by_id(entry_id)
        if entry is None:
            return
        self._selected_id = entry_id
        self.panel.show_entry(self.template, self._entries(), entry)
        self.panel_container.show()
        self.panel.show()
        self.error_label.setText("")

    def _selected_entry(self):
        if self._selected_id is None:
            return None
        return self._entry_by_id(self._selected_id)

    def _require_selection(self):
        entry = self._selected_entry()
        if entry is None:
            self.error_label.setText(tr("select an entry first"))
        return entry

    def add_entry(self) -> None:
        """Open the detail panel in create mode (parent picker at top level)."""
        if self.template is None:
            return
        self.panel.show_new(self.template, self._entries(), None)
        self.panel_container.show()
        self.panel.show()
        self.error_label.setText("")

    def _save_panel(self) -> None:
        """Apply the detail panel: create the entry or update the selected one."""
        if self.template is None:
            return
        try:
            if self.panel.creating:
                entry = self.storage.add_entry(
                    self.template.id,
                    self.panel.code_input.text(),
                    self.panel.edited_description(),
                    self.panel.selected_parent_id(),
                    self.panel.selected_entry_type(),
                )
            else:
                entry = self.storage.update_entry(
                    self.panel.entry_id,
                    self.panel.code_input.text(),
                    self.panel.edited_description(),
                    self.panel.selected_parent_id(),
                    self.panel.selected_entry_type(),
                )
        except ValidationError as exc:
            self.panel.set_error(str(exc))
            return
        if entry is None:
            self.panel.set_error(tr("entry does not exist"))
            return
        self.panel.set_error("")
        self.error_label.setText("")
        self._selected_id = entry.id
        self.refresh()
        self.select_entry(entry.id)  # show the saved entry in the panel

    def _close_panel(self) -> None:
        """Hide the detail panel."""
        self.panel_container.hide()

    # -- reorder actions ----------------------------------------------------

    def move_selected(self, direction: int) -> None:
        """Move the selected entry up (direction -1) or down (direction 1)."""
        entry = self._require_selection()
        if entry is None:
            return
        self.storage.move_entry(entry.id, direction)
        self.error_label.setText("")
        self.refresh()

    def indent_selected(self) -> None:
        """Indent the selected entry under its previous sibling."""
        entry = self._require_selection()
        if entry is None:
            return
        self.storage.indent_entry(entry.id)
        self.error_label.setText("")
        self.refresh()

    def outdent_selected(self) -> None:
        """Outdent the selected entry to its parent's level."""
        entry = self._require_selection()
        if entry is None:
            return
        self.storage.outdent_entry(entry.id)
        self.error_label.setText("")
        self.refresh()

    def delete_selected(self) -> None:
        """Delete the selected entry after confirmation; close the detail panel."""
        entry = self._require_selection()
        if entry is None:
            return
        if not self._confirm_delete(entry):
            return
        self.storage.delete_entry(entry.id)
        if self._clipboard is not None and self._clipboard[0] == entry.id:
            self._clipboard = None
        self._selected_id = None
        self.error_label.setText("")
        self._close_panel()
        self.refresh()

    def _confirm_delete(self, entry) -> bool:
        """Ask whether the entry really should be deleted.

        When the entry has children, the dialog says that they become
        top-level entries.
        """
        label = localized_entry_label(self.template, entry)
        if any(e.parent_id == entry.id for e in self._entries()):
            text = trf(
                'Delete the entry "{label}"? Its child entries become top-level entries.',
                label=label,
            )
        else:
            text = trf('Delete the entry "{label}"?', label=label)
        return confirm_yes_no(self, tr("Delete entry"), text)

    # -- clipboard ----------------------------------------------------------

    def copy_selected(self) -> None:
        """Place the selected entry on the clipboard as a copy."""
        entry = self._require_selection()
        if entry is None:
            return
        self._clipboard = (entry.id, "copy")
        self.error_label.setText("")

    def cut_selected(self) -> None:
        """Place the selected entry on the clipboard as a cut (move on paste)."""
        entry = self._require_selection()
        if entry is None:
            return
        self._clipboard = (entry.id, "cut")
        self.error_label.setText("")

    def paste_clipboard(self) -> None:
        """Insert the clipboard entry under the selected entry (or top level).

        A cut moves the whole subtree and clears the clipboard; a copy
        deep-copies it with fresh unique codes and keeps the clipboard.
        Moving an entry under its own descendant is rejected with an error.
        """
        if self._clipboard is None:
            self.error_label.setText(tr("clipboard is empty"))
            return
        entry_id, operation = self._clipboard
        target_parent = self._selected_id
        try:
            if operation == "cut":
                moved = self.storage.move_entry_to(entry_id, target_parent)
            else:
                moved = self.storage.copy_entry(entry_id, target_parent)
        except ValidationError as exc:
            self.error_label.setText(str(exc))
            return
        if moved is None:
            self.error_label.setText(tr("entry does not exist"))
            return
        if operation == "cut":
            self._clipboard = None
        self.error_label.setText("")
        self._selected_id = moved.id
        # reveal the pasted node: expand its ancestors
        entry = self._entry_by_id(moved.id)
        while entry is not None and entry.parent_id is not None:
            self.collapse_tracker.collapsed.discard(entry.parent_id)
            entry = self._entry_by_id(entry.parent_id)
        if target_parent is not None:
            self.collapse_tracker.collapsed.discard(target_parent)
        self.refresh()

    def duplicate_selected(self) -> None:
        """Copy the selected entry (with its subtree) into its own parent."""
        entry = self._require_selection()
        if entry is None:
            return
        try:
            duplicate = self.storage.copy_entry(entry.id, entry.parent_id)
        except ValidationError as exc:
            self.error_label.setText(str(exc))
            return
        self.error_label.setText("")
        self._selected_id = duplicate.id
        self.refresh()

    # -- expand / collapse ----------------------------------------------------

    def expand_all(self) -> None:
        """Expand every node with children in the entry tree."""
        self.collapse_tracker.expand_all(self.entries_tree, lambda: None)

    def collapse_all(self) -> None:
        """Collapse every node with children in the entry tree.

        The collapsible keys come from a single entries query — one query per
        entry would freeze the UI on large templates (e.g. the built-in BKP).
        """
        entries = self._entries()
        parent_ids = {e.parent_id for e in entries if e.parent_id is not None}
        self.collapse_tracker.collapse_all(
            self.entries_tree,
            {e.id for e in entries if e.id in parent_ids},
            lambda: None,
        )

    def expand_to_level(self, level: int) -> None:
        """Show exactly the nodes up to the given 1-based level."""
        level = max(1, level)
        self._syncing = True
        try:

            def apply(item: QTreeWidgetItem, item_level: int) -> None:
                if item.childCount():
                    expanded = item_level < level
                    item.setExpanded(expanded)
                    key = item.data(0, Qt.ItemDataRole.UserRole)
                    if expanded:
                        self.collapse_tracker.collapsed.discard(key)
                    else:
                        self.collapse_tracker.collapsed.add(key)
                for index in range(item.childCount()):
                    apply(item.child(index), item_level + 1)

            for index in range(self.entries_tree.topLevelItemCount()):
                apply(self.entries_tree.topLevelItem(index), 1)
        finally:
            self._syncing = False

    def max_tree_level(self) -> int:
        """The deepest node level in the entry tree, 1 when the tree is empty."""

        def depth(item: QTreeWidgetItem) -> int:
            return 1 + max(
                (depth(item.child(index)) for index in range(item.childCount())),
                default=0,
            )

        return max(
            (
                depth(self.entries_tree.topLevelItem(index))
                for index in range(self.entries_tree.topLevelItemCount())
            ),
            default=1,
        )
