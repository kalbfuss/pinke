"""Project detail tab: line items as a hierarchical CBS tree plus a panel.
"""
from __future__ import annotations
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLabel,
    QSplitter,
    QStyle,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)
from pinke.cbs import CostNode, cost_tree, localized_entry_title
from pinke.i18n import tr, trf
from pinke.models import (
    Currency,
    LineItem,
    Project,
    converted_total,
    format_amount,
    line_total,
)
from pinke.uistyle import apply_title_role, make_error_label
from pinke.validation import ValidationError, parse_number
from typing import TYPE_CHECKING
from pinke.panels import LineItemEditorPanel, SubprojectEditorPanel
from pinke.ui_columns import (
    ColumnConfig,
    DEFAULT_ITEM_COLUMNS,
    ITEM_COLUMNS,
    ITEM_COLUMN_INDEX,
    ITEM_PANEL_WIDTH_SETTING_KEY,
)
from pinke.ui_helpers import (
    DEFAULT_PANEL_WIDTH,
    confirm_yes_no,
    PANEL_MINIMUM_WIDTH,
    PanelWidthController,
    SPLITTER_HANDLE_WIDTH,
)
from pinke.ui_trees import (
    CollapseTracker,
    ConfiguredTree,
    ItemsTree,
    retranslate_tree,
    set_tree_cells,
    visible_row_keys,
)

if TYPE_CHECKING:
    from pinke.app import MainWindow


def _collapse_key(item: QTreeWidgetItem):
    """The collapse-tracking key of a cost-tree row: an entry's code, else None."""
    key = item.data(0, Qt.ItemDataRole.UserRole)
    return key[1] if key[0] == "entry" else None


class ProjectDetailScreen(QWidget):
    """Project detail tab: line items as a hierarchical CBS tree plus a panel.

    The tree lists the template's CBS entries that carry costs (plus their
    ancestors) with the subtree costs aggregated on the entry rows; line
    items are child rows of their entry, numbered when an entry has
    several. Selecting an item row opens the editable line-item panel
    right of the tree; the toolbar expands or collapses all entry nodes.
    The tree's column visibility and order are configurable via the
    header's gear button, like the project overview. Above the items tree
    the screen lists the project's subprojects (numbered "01", "02", … in
    creation order) in a read-only tree; the toolbar's "Add subproject"
    action opens a create panel (name, description) on the right.
    """

    title_changed = Signal(str)

    def __init__(self, window: "MainWindow", **kwargs) -> None:
        super().__init__(**kwargs)
        self.window = window
        self.storage = window.storage
        self.project: Project | None = None
        self._selected: tuple[str, object] | None = None
        """The selected row's identity: ("entry", code) or ("item", item_id)."""
        self._selected_item_id: int | None = None
        self._row_items: dict[tuple[str, object], QTreeWidgetItem] = {}
        self._rows: list[tuple[str, object]] = []  # visible rows in display order
        self.collapse_tracker = CollapseTracker()  # entry codes the user collapsed
        self._syncing = False  # True while the tree is rebuilt programmatically

        self.title_label = QLabel("")
        apply_title_role(self.title_label)
        self.template_label = QLabel("")
        header = QHBoxLayout()
        header.addWidget(self.title_label)
        header.addWidget(self.template_label)

        self.total_label = QLabel("")
        self.items_tree = ItemsTree(
            [label for _key, label, _locked in ITEM_COLUMNS],
            numeric_columns=(
                ITEM_COLUMN_INDEX["qty"],
                ITEM_COLUMN_INDEX["price"],
                ITEM_COLUMN_INDEX["total"],
                ITEM_COLUMN_INDEX["total_default"],
            ),
        )
        self.column_config = ColumnConfig(
            self.items_tree,
            window.settings,
            "project-items",
            ITEM_COLUMNS,
            default_visible=DEFAULT_ITEM_COLUMNS,
            on_change=self.refresh,
        )
        # alias kept for call sites and tests
        self.column_widths = self.column_config.column_widths
        self.items_tree.itemSelectionChanged.connect(self._on_selection)
        self.items_tree.itemClicked.connect(self._on_item_clicked)
        self.collapse_tracker.attach(
            self.items_tree, _collapse_key, lambda: self._syncing, self._reindex_rows
        )
        self.error_label = make_error_label()

        self.subprojects_label = QLabel("")
        self.subprojects_tree = ConfiguredTree(
            ["No.", "Name", "Description"], numeric_columns=(0,)
        )
        self.subprojects_tree.setRootIsDecorated(False)
        self.subprojects_tree.setMinimumHeight(80)
        subprojects_pane = QWidget()
        subprojects_layout = QVBoxLayout(subprojects_pane)
        subprojects_layout.setContentsMargins(0, 0, 0, 0)
        subprojects_layout.addWidget(self.subprojects_label)
        subprojects_layout.addWidget(self.subprojects_tree, 1)

        self.panel = LineItemEditorPanel(self.storage, window.settings, self)
        self.subproject_panel = SubprojectEditorPanel(self.storage, window.settings, self)
        self.panel_container = QWidget()
        container_layout = QVBoxLayout(self.panel_container)
        container_layout.setContentsMargins(0, 0, 0, 0)
        container_layout.addWidget(self.panel)
        container_layout.addWidget(self.subproject_panel)
        self.panel.hide()
        self.subproject_panel.hide()
        self.panel_container.setMinimumWidth(PANEL_MINIMUM_WIDTH)
        self.panel_container.hide()
        self.panel.save_button.clicked.connect(self._save_item_panel)
        self.panel.delete_button.clicked.connect(self._delete_panel_item)
        self.panel.close_button.clicked.connect(self._close_panel)
        self.subproject_panel.save_button.clicked.connect(self._save_subproject_panel)
        self.subproject_panel.close_button.clicked.connect(self._close_panel)

        self.left_splitter = QSplitter(Qt.Orientation.Vertical)
        self.left_splitter.addWidget(subprojects_pane)
        self.left_splitter.addWidget(self.items_tree)
        self.left_splitter.setStretchFactor(0, 0)
        self.left_splitter.setStretchFactor(1, 1)
        self.left_splitter.setChildrenCollapsible(False)

        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        self.splitter.addWidget(self.left_splitter)
        self.splitter.addWidget(self.panel_container)
        self.splitter.setStretchFactor(0, 1)
        self.splitter.setStretchFactor(1, 0)
        self.splitter.setChildrenCollapsible(False)
        self.splitter.setHandleWidth(SPLITTER_HANDLE_WIDTH)
        self.panel_width = PanelWidthController(
            self.splitter,
            self.panel_container,
            window.settings,
            ITEM_PANEL_WIDTH_SETTING_KEY,
            DEFAULT_PANEL_WIDTH,
            PANEL_MINIMUM_WIDTH,
            parent=self,
        )
        self.panel_width.watch_panel(self.panel)
        self.panel_width.watch_panel(self.subproject_panel)

        layout = QVBoxLayout(self)
        layout.addLayout(header)
        layout.addWidget(self.total_label)
        layout.addWidget(self.splitter, 1)
        layout.addWidget(self.error_label)

        self.retranslate()

    def retranslate(self) -> None:
        """Re-apply the active language to all visible texts of this screen."""
        self.total_label.setText(
            trf("Total: {amount}", amount=format_amount(0, self._currency()))
        )
        self.subprojects_label.setText(tr("Subprojects"))
        retranslate_tree(self.subprojects_tree)
        retranslate_tree(self.items_tree)
        self.column_config.retranslate()
        self.panel.retranslate()
        self.subproject_panel.retranslate()
        self.refresh()

    def _currency(self) -> Currency | None:
        """The bound project's primary currency, or None when unbound/unset."""
        if self.project is None or not self.project.currency_code:
            return None
        return self.storage.get_currency(self.project.currency_code)

    def open_project(self, project: Project) -> None:
        """Bind this tab to a project and show its line items."""
        self.project = project
        self._selected = None
        self._selected_item_id = None
        self.collapse_tracker.collapsed.clear()
        self._close_panel()
        self.title_label.setText(project.name)
        template = self.storage.get_template(project.cbs_template_id)
        self.template_label.setText(template.name if template else "")
        self.error_label.setText("")
        self.title_changed.emit(project.name)
        self.refresh()

    def refresh(self) -> None:
        """Rebuild the cost tree and the total from storage.

        Entry rows show the aggregated subtree total as a raw float;
        line-item rows show their own values. The localized entry titles
        come from the project's template. The previous selection is
        restored when its row still exists.
        """
        if self.project is None:
            return
        self._refresh_subprojects()
        currency = self._currency()
        currencies = {c.code: c for c in self.storage.list_currencies()}
        template = self.storage.get_template(self.project.cbs_template_id)
        entries = (
            self.storage.entries_for_template(template.id) if template else []
        )
        items = self.storage.line_items_for_project(self.project.id)
        titles = (
            {entry.code: localized_entry_title(template, entry) for entry in entries}
            if template
            else {}
        )
        warning = QApplication.style().standardIcon(
            QStyle.StandardPixmap.SP_MessageBoxWarning
        )

        self._syncing = True
        self.items_tree.clear()
        self._row_items = {}
        self._rows = []

        def build(nodes: list[CostNode], parent: QTreeWidgetItem | None) -> None:
            for node in nodes:
                entry_row = QTreeWidgetItem()
                set_tree_cells(
                    self.items_tree,
                    entry_row,
                    # entry rows aggregate exclusively in the default currency
                    (node.code, titles.get(node.code, ""), "", "", "", "", node.total),
                    currency,
                )
                entry_row.setData(0, Qt.ItemDataRole.UserRole, ("entry", node.code))
                if parent is None:
                    self.items_tree.addTopLevelItem(entry_row)
                else:
                    parent.addChild(entry_row)
                self._row_items[("entry", node.code)] = entry_row
                self._rows.append(("entry", node.code))
                for line_item, display_code in node.items:
                    item_row = QTreeWidgetItem()
                    item_currency = (
                        currencies.get(line_item.currency_code) if line_item.currency_code else None
                    ) or currency
                    set_tree_cells(
                        self.items_tree,
                        item_row,
                        (
                            display_code,
                            line_item.description,
                            f"{line_item.quantity:g}",
                            (line_item.unit_price, item_currency),
                            (line_total(line_item), item_currency),
                            line_item.currency_code or "",
                            (converted_total(line_item), currency),
                        ),
                        currency,
                    )
                    item_row.setData(
                        0, Qt.ItemDataRole.UserRole, ("item", line_item.id)
                    )
                    if node.legacy:
                        item_row.setIcon(0, warning)
                        item_row.setToolTip(
                            0, tr("CBS code is not a lowest-level entry")
                        )
                    entry_row.addChild(item_row)
                    self._row_items[("item", line_item.id)] = item_row
                    self._rows.append(("item", line_item.id))
                entry_row.setExpanded(node.code not in self.collapse_tracker.collapsed)
                build(node.children, entry_row)

        build(cost_tree(entries, items), None)
        self._restore_selection()
        self._syncing = False
        self.total_label.setText(
            trf(
                "Total: {amount}",
                amount=format_amount(
                    self.storage.project_total(self.project.id), currency
                ),
            )
        )
        if (
            not self.panel.creating
            and self.panel.item_id is not None
            and self._find_item(self.panel.item_id) is None
        ):
            self._close_panel()  # the panel's line item no longer exists
        # exchange-rate changes (via refresh_project_tabs) must also reach
        # the read-only total fields of an open line-item panel
        self.panel.update_totals()

    def _refresh_subprojects(self) -> None:
        """Rebuild the subprojects tree from storage, numbered in order."""
        self.subprojects_tree.clear()
        if self.project is None:
            return
        for index, subproject in enumerate(
            self.storage.list_subprojects(self.project.id), start=1
        ):
            row = QTreeWidgetItem()
            set_tree_cells(
                self.subprojects_tree,
                row,
                (f"{index:02d}", subproject.name, subproject.description),
            )
            row.setData(0, Qt.ItemDataRole.UserRole, ("subproject", subproject.id))
            self.subprojects_tree.addTopLevelItem(row)

    def add_subproject(self) -> None:
        """Open the subproject panel in create mode for this project."""
        if self.project is None:
            return
        self._set_selected(None)
        self.items_tree.setCurrentItem(None)
        self.error_label.setText("")
        self.panel.hide()
        self.subproject_panel.show_new()
        self.subproject_panel.show()
        self.panel_container.show()
        self.subproject_panel.name_input.setFocus()

    def _save_subproject_panel(self) -> None:
        """Create the subproject from the panel's fields, then close the panel.

        Validation errors show in the panel's error label and keep it open.
        """
        if self.project is None:
            return
        values = self.subproject_panel.field_values()
        try:
            self.storage.create_subproject(
                self.project.id,
                str(values["name"]),
                str(values["description"]),
            )
        except ValidationError as exc:
            self.subproject_panel.set_error(str(exc))
            return
        self.subproject_panel.set_error("")
        self.error_label.setText("")
        self._close_panel()
        self.refresh()

    def _restore_selection(self) -> None:
        """Reselect the previous row, expanding its ancestors to reveal it."""
        if self._selected is not None and self._selected in self._row_items:
            row = self._row_items[self._selected]
            parent = row.parent()
            while parent is not None:
                parent.setExpanded(True)
                parent = parent.parent()
            self.items_tree.setCurrentItem(row)
        else:
            self._selected = None
            self._selected_item_id = None

    def _set_selected(self, key: tuple[str, object] | None) -> None:
        """Record the selected row and keep the item-id view in sync."""
        self._selected = key
        self._selected_item_id = key[1] if key is not None and key[0] == "item" else None

    def _on_selection(self) -> None:
        if self._syncing:
            return
        current = self.items_tree.currentItem()
        if current is None:
            return
        key = current.data(0, Qt.ItemDataRole.UserRole)
        self._set_selected(key)
        self.error_label.setText("")
        if key[0] == "item":
            self._show_panel_for(key[1])

    def _on_item_clicked(self, item: QTreeWidgetItem, column: int) -> None:
        """Show the detail panel for the clicked item row, even if selected."""
        key = item.data(0, Qt.ItemDataRole.UserRole)
        self._set_selected(key)
        if key[0] == "item":
            self._show_panel_for(key[1])

    def _reindex_rows(self) -> None:
        """Rebuild the visible row list in display order from the tree."""
        self._rows = visible_row_keys(self.items_tree)

    def expand_all(self) -> None:
        """Expand every entry node of the cost tree."""
        self.collapse_tracker.expand_all(self.items_tree, self._reindex_rows)

    def collapse_all(self) -> None:
        """Collapse every entry node of the cost tree."""
        self.collapse_tracker.collapse_all(
            self.items_tree,
            {key[1] for key in self._row_items if key[0] == "entry"},
            self._reindex_rows,
        )

    def expand_to_level(self, level: int) -> None:
        """Show exactly the rows up to the given 1-based level.

        Entry nodes above the level are expanded, entry nodes at or below
        it are collapsed; the expansion state is kept for the session.
        """
        level = max(1, level)
        self._syncing = True
        try:

            def apply(item: QTreeWidgetItem, item_level: int) -> None:
                key = item.data(0, Qt.ItemDataRole.UserRole)
                if key[0] == "entry":
                    expanded = item_level < level
                    item.setExpanded(expanded)
                    if expanded:
                        self.collapse_tracker.collapsed.discard(key[1])
                    else:
                        self.collapse_tracker.collapsed.add(key[1])
                for index in range(item.childCount()):
                    apply(item.child(index), item_level + 1)

            for index in range(self.items_tree.topLevelItemCount()):
                apply(self.items_tree.topLevelItem(index), 1)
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
                depth(self.items_tree.topLevelItem(index))
                for index in range(self.items_tree.topLevelItemCount())
            ),
            default=1,
        )

    def _show_panel_for(self, item_id: int) -> None:
        """Open the line-item panel in edit mode for the given item."""
        item = self._find_item(item_id)
        if item is None or self.project is None:
            return
        self.subproject_panel.hide()
        self.panel.show_item(self.project, item)
        self.panel.show()
        self.panel_container.show()

    def _close_panel(self) -> None:
        """Hide the editor panels and their container."""
        self.panel.hide()
        self.subproject_panel.hide()
        self.panel_container.hide()

    def select_row(self, row_index: int) -> None:
        """Select a visible row by its index in display order."""
        if 0 <= row_index < len(self._rows):
            self._set_selected(self._rows[row_index])
            self.error_label.setText("")

    def _find_item(self, item_id: int) -> LineItem | None:
        """The line item with the given id in this project, if it still exists."""
        if self.project is None:
            return None
        for item in self.storage.line_items_for_project(self.project.id):
            if item.id == item_id:
                return item
        return None

    def _selected_item(self) -> LineItem | None:
        if self._selected_item_id is None:
            return None
        return self._find_item(self._selected_item_id)

    def add_item(self) -> None:
        """Open the line-item panel in create mode for this project."""
        if self.project is None:
            return
        self._set_selected(None)
        self.items_tree.setCurrentItem(None)
        self.error_label.setText("")
        self.subproject_panel.hide()
        self.panel.show_new(self.project)
        self.panel.show()
        self.panel_container.show()
        self.panel.description_input.setFocus()

    def _save_item_panel(self) -> None:
        """Create or update the line item from the panel's fields.

        The numeric texts are parsed here (controller coordination); the
        panel itself is pure presentation. Validation errors show in the
        panel's error label and keep it open.
        """
        if self.project is None:
            return
        values = self.panel.field_values()
        try:
            quantity = parse_number(str(values["quantity"]), "quantity")
            price = parse_number(str(values["unit_price"]), "unit price")
            currency_code = values.get("currency_code") or None
            if self.panel.creating:
                item = self.storage.add_line_item(
                    self.project.id,
                    str(values["description"]),
                    quantity,
                    price,
                    str(values["cbs_code"]),
                    currency_code=currency_code,
                    notes=str(values["notes"]),
                )
            else:
                item = self.storage.update_line_item(
                    self.panel.item_id,
                    str(values["description"]),
                    quantity,
                    price,
                    str(values["cbs_code"]),
                    currency_code=currency_code,
                    notes=str(values["notes"]),
                )
        except ValidationError as exc:
            self.panel.set_error(str(exc))
            return
        if item is None:
            self.panel.set_error(tr("line item does not exist"))
            return
        self.panel.set_error("")
        self.error_label.setText("")
        self._set_selected(("item", item.id))
        self.refresh()
        self._show_panel_for(item.id)

    def _delete_panel_item(self) -> None:
        """Delete the panel's line item after confirmation, then close the panel."""
        if self.panel.creating or self.panel.item_id is None:
            return
        item = self._find_item(self.panel.item_id)
        if item is None:
            return
        if not self._confirm_delete_item(item):
            return
        self.storage.delete_line_item(item.id)
        self._set_selected(None)
        self.error_label.setText("")
        self._close_panel()
        self.refresh()

    def _confirm_delete_item(self, item: LineItem) -> bool:
        """Ask whether the line item really should be deleted."""
        label = item.description or item.cbs_code
        return confirm_yes_no(
            self,
            tr("Delete line item"),
            trf('Delete the line item "{label}"?', label=label),
        )

    def delete_line_item(self, item: LineItem) -> bool:
        """Delete a line item after confirmation; return True when deleted."""
        if not self._confirm_delete_item(item):
            return False
        self.storage.delete_line_item(item.id)
        self.refresh()
        return True

    def delete_selected_item(self) -> None:
        """Delete the line item of the currently selected table row."""
        item = self._selected_item()
        if item is None:
            self.error_label.setText(tr("select a line item first"))
            return
        if self.delete_line_item(item):
            self._set_selected(None)
            self._close_panel()

    def showEvent(self, event) -> None:
        """Retry the pending panel-width restore when the screen is shown."""
        super().showEvent(event)
        self.panel_width.retry_on_show()
