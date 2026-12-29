"""CBS template overview and entry editor tabs.
"""
from __future__ import annotations
from typing import TYPE_CHECKING

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QLabel,
    QSplitter,
    QTableWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from pinke.cbs import localized_entry_label, localized_entry_title
from pinke.i18n import tr, trf
from pinke.panels import CbsEntryEditorPanel
from pinke.uistyle import apply_title_role, make_error_label
from pinke.validation import ValidationError
from pinke.ui_columns import ColumnConfig, ColumnWidths
from pinke.ui_helpers import (
    DEFAULT_PANEL_WIDTH,
    PANEL_MINIMUM_WIDTH,
    SPLITTER_HANDLE_WIDTH,
    PanelWidthController,
    confirm_yes_no,
    make_line_edit,
)
from pinke.ui_tables import TableSort, make_table, retranslate_table, set_table_rows
from pinke.ui_trees import (
    CollapseTracker,
    ConfiguredTree,
    retranslate_tree,
    set_tree_cells,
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


def _entry_collapse_key(item: QTreeWidgetItem):
    """The collapse-tracking key of an entry-tree node: the entry id, else None."""
    return item.data(0, Qt.ItemDataRole.UserRole)


class SelectableTableScreen(QWidget):
    """Base of the CBS table screens: a selectable table with a kept selection.

    Subclasses set the ``table`` property (the QTableWidget) and implement
    ``select_row``; the base owns the ``_syncing`` guard, the
    ``itemSelectionChanged`` handler, and ``_set_table_rows``, which
    replaces the rows and ids and restores the selection afterwards: the
    stored id's row is reselected and ``select_row`` re-applies the side
    effects; when the id no longer exists, ``on_selection_lost`` runs.
    """

    def __init__(self, window: "MainWindow", **kwargs) -> None:
        super().__init__(**kwargs)
        self.window = window
        self.storage = window.storage
        self._selected_id: int | None = None
        self._ids: list[int] = []  # row ids in display order
        self._syncing = False  # True while the table is rebuilt programmatically

    @property
    def table(self) -> QTableWidget:
        """The screen's table widget (implemented by the subclass)."""
        raise NotImplementedError

    def select_row(self, row_index: int) -> None:
        """Apply the selection side effects of the row at ``row_index``."""
        raise NotImplementedError

    def on_selection_lost(self) -> None:
        """Hook run when the selected row no longer exists after a rebuild."""

    def _on_selection(self) -> None:
        if self._syncing:
            return
        selected = self.table.selectedItems()
        if selected:
            self.select_row(selected[0].row())

    def _set_table_rows(self, rows: list[tuple], ids: list[int]) -> None:
        """Replace the table rows and ids, then restore the selection."""
        self._ids = ids
        self._syncing = True
        set_table_rows(self.table, rows)
        self._syncing = False
        if self._selected_id not in self._ids:
            self._selected_id = None
            self.on_selection_lost()
            return
        row = self._ids.index(self._selected_id)
        self._syncing = True
        self.table.selectRow(row)
        self._syncing = False
        self.select_row(row)  # re-apply the selection side effects


class CbsManagerScreen(SelectableTableScreen):
    """CBS overview tab: templates as a selectable table, actions in the toolbar.

    Double-clicking a template row opens its entry editor tab; the name input
    below the table is used for New and Rename.
    """

    def __init__(self, window: "MainWindow", **kwargs) -> None:
        super().__init__(window, **kwargs)
        self.title_label = QLabel()
        apply_title_role(self.title_label)
        self.templates_table = make_table(["Template", "Kind"])
        self.column_widths = ColumnWidths(
            self.templates_table, window.settings, "cbs-templates"
        )
        self.templates_table.itemSelectionChanged.connect(self._on_selection)
        self.templates_table.cellDoubleClicked.connect(self._on_double_click)
        self.sort = TableSort(self.templates_table, on_change=self.refresh)

        self.name_input = make_line_edit("")
        self.error_label = make_error_label()

        layout = QVBoxLayout(self)
        layout.addWidget(self.title_label)
        layout.addWidget(self.templates_table)
        layout.addWidget(self.error_label)
        layout.addWidget(self.name_input)

        self.retranslate()

    @property
    def table(self) -> QTableWidget:
        """The templates table."""
        return self.templates_table

    def retranslate(self) -> None:
        """Re-apply the active language to all visible texts of this screen."""
        self.title_label.setText(tr("CBS templates"))
        retranslate_table(self.templates_table)
        self.name_input.setPlaceholderText(tr("Template name"))
        self.refresh()

    def refresh(self) -> None:
        """Rebuild the template table, keeping the selection if possible."""
        templates = self.storage.list_templates()
        rows = [
            (
                trf("{name} (built-in)", name=template.name)
                if template.is_builtin
                else template.name,
                tr("built-in") if template.is_builtin else tr("user"),
            )
            for template in templates
        ]
        rows, ids = self.sort.apply(rows, [template.id for template in templates])
        self._set_table_rows(rows, ids)

    def _on_double_click(self, row: int, column: int) -> None:
        """Open the double-clicked template in its own editor tab."""
        if 0 <= row < len(self._ids):
            template = self.storage.get_template(self._ids[row])
            if template is not None:
                self.open_template(template)

    def select_row(self, row_index: int) -> None:
        """Select a template row by its index in the table."""
        if 0 <= row_index < len(self._ids):
            template = self.storage.get_template(self._ids[row_index])
            if template is not None:
                self.select_template(template)

    def select_template(self, template) -> None:
        """Select a template row and show its name in the input."""
        self._selected_id = template.id
        self.name_input.setText(template.name)
        self.error_label.setText("")

    def _selected_template(self):
        if self._selected_id is None:
            return None
        return self.storage.get_template(self._selected_id)

    def selected_template_id(self) -> int | None:
        """Return the selected overview template's ID when it still exists."""
        template = self._selected_template()
        return template.id if template is not None else None

    def new_template(self) -> None:
        """Create a template from the name input and select it."""
        try:
            template = self.storage.create_template(self.name_input.text())
        except ValidationError as exc:
            self.error_label.setText(str(exc))
            return
        self.name_input.clear()
        self.error_label.setText("")
        self._selected_id = template.id
        self.refresh()

    def rename_selected(self) -> None:
        """Rename the selected template to the name input's text."""
        template = self._selected_template()
        if template is None:
            self.error_label.setText(tr("select a template first"))
            return
        try:
            updated = self.storage.rename_template(template.id, self.name_input.text())
        except ValidationError as exc:
            self.error_label.setText(str(exc))
            return
        if updated is None:
            return
        self._selected_id = updated.id
        self.name_input.setText(updated.name)
        self.error_label.setText("")
        self.refresh()

    def delete_selected(self) -> None:
        """Delete the selected user template, closing its editor tab."""
        template = self._selected_template()
        if template is None:
            self.error_label.setText(tr("select a template first"))
            return
        try:
            self.storage.delete_template(template.id)
        except ValidationError as exc:
            self.error_label.setText(str(exc))
            return
        self.window.close_template_tab(template.id)
        self._selected_id = None
        self.name_input.clear()
        self.error_label.setText("")
        self.refresh()

    def open_selected(self) -> None:
        """Open the selected template's entry editor tab."""
        template = self._selected_template()
        if template is None:
            self.error_label.setText(tr("select a template first"))
            return
        self.open_template(template)

    def open_template(self, template) -> None:
        """Ask the main window to open the template's editor tab."""
        self.window.open_template(template)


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
                )
            else:
                entry = self.storage.update_entry(
                    self.panel.entry_id,
                    self.panel.code_input.text(),
                    self.panel.edited_description(),
                    self.panel.selected_parent_id(),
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
