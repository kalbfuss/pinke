"""Project detail tab: line items as a hierarchical CBS tree plus a panel.
"""
from __future__ import annotations
from PySide6.QtCore import Qt, QTimer, Signal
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
from pinke.models import Currency, LineItem, Project, format_amount, line_total
from pinke.uistyle import apply_title_role, make_error_label
from pinke.validation import ValidationError, parse_number
from typing import TYPE_CHECKING
from pinke.panels import LineItemEditorPanel
from pinke.ui_helpers import (
    ColumnConfig,
    DEFAULT_ITEM_COLUMNS,
    DEFAULT_PANEL_WIDTH,
    ITEM_COLUMNS,
    ITEM_COLUMN_INDEX,
    ITEM_PANEL_WIDTH_SETTING_KEY,
    ItemsTree,
    PANEL_MINIMUM_WIDTH,
    SPLITTER_HANDLE_WIDTH,
    column_alignment,
    retranslate_tree,
)

if TYPE_CHECKING:
    from pinke.app import MainWindow


class ProjectDetailScreen(QWidget):
    """Project detail tab: line items as a hierarchical CBS tree plus a panel.

    The tree lists the template's CBS entries that carry costs (plus their
    ancestors) with the subtree costs aggregated on the entry rows; line
    items are child rows of their entry, numbered when an entry has
    several. Selecting an item row opens the editable line-item panel
    right of the tree; the toolbar expands or collapses all entry nodes.
    The tree's column visibility and order are configurable via the
    header's gear button, like the project overview.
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
        self._collapsed: set[str] = set()  # entry codes the user collapsed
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
        self.items_tree.itemCollapsed.connect(self._on_item_collapsed)
        self.items_tree.itemExpanded.connect(self._on_item_expanded)
        self.error_label = make_error_label()

        self.panel = LineItemEditorPanel(self.storage, self)
        self.panel_container = QWidget()
        container_layout = QVBoxLayout(self.panel_container)
        container_layout.setContentsMargins(0, 0, 0, 0)
        container_layout.addWidget(self.panel)
        self.panel.hide()
        self.panel_container.setMinimumWidth(PANEL_MINIMUM_WIDTH)
        self.panel_container.hide()
        self.panel.save_button.clicked.connect(self._save_item_panel)
        self.panel.delete_button.clicked.connect(self._delete_panel_item)
        self.panel.close_button.clicked.connect(self._close_panel)

        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        self.splitter.addWidget(self.items_tree)
        self.splitter.addWidget(self.panel_container)
        self.splitter.setStretchFactor(0, 1)
        self.splitter.setStretchFactor(1, 0)
        self.splitter.setChildrenCollapsible(False)
        self.splitter.setHandleWidth(SPLITTER_HANDLE_WIDTH)
        self.splitter.splitterMoved.connect(self._on_panel_width_moved)
        self._panel_width_timer = QTimer(self)
        self._panel_width_timer.setSingleShot(True)
        self._panel_width_timer.timeout.connect(self._apply_pending_panel_width)
        self.panel.shown.connect(lambda: self._panel_width_timer.start(0))
        self._pending_panel_width = self._saved_panel_width() or DEFAULT_PANEL_WIDTH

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
        retranslate_tree(self.items_tree)
        self.column_config.retranslate()
        self.panel.retranslate()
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
        self._collapsed.clear()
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
        currency = self._currency()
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

        def fill_cells(row: QTreeWidgetItem, cells: tuple) -> None:
            for column, value in enumerate(cells):
                text = (
                    format_amount(value, currency)
                    if isinstance(value, float)
                    else str(value)
                )
                row.setText(column, text)
                row.setTextAlignment(
                    column, column_alignment(self.items_tree, column)
                )

        def build(nodes: list[CostNode], parent: QTreeWidgetItem | None) -> None:
            for node in nodes:
                entry_row = QTreeWidgetItem()
                fill_cells(
                    entry_row,
                    (node.code, titles.get(node.code, ""), "", "", "", node.total),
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
                    fill_cells(
                        item_row,
                        (
                            display_code,
                            "",
                            line_item.description,
                            f"{line_item.quantity:g}",
                            line_item.unit_price,
                            line_total(line_item),
                        ),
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
                entry_row.setExpanded(node.code not in self._collapsed)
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

    def _on_item_collapsed(self, item: QTreeWidgetItem) -> None:
        """Remember a collapsed entry so refreshes keep it collapsed."""
        if self._syncing:
            return
        key = item.data(0, Qt.ItemDataRole.UserRole)
        if key[0] == "entry":
            self._collapsed.add(key[1])
            self._reindex_rows()

    def _on_item_expanded(self, item: QTreeWidgetItem) -> None:
        """Forget a re-expanded entry so refreshes keep it expanded."""
        if self._syncing:
            return
        key = item.data(0, Qt.ItemDataRole.UserRole)
        if key[0] == "entry":
            self._collapsed.discard(key[1])
            self._reindex_rows()

    def _reindex_rows(self) -> None:
        """Rebuild the visible row list in display order from the tree."""
        self._rows = []

        def walk(item: QTreeWidgetItem) -> None:
            self._rows.append(item.data(0, Qt.ItemDataRole.UserRole))
            if item.isExpanded():
                for index in range(item.childCount()):
                    walk(item.child(index))

        for index in range(self.items_tree.topLevelItemCount()):
            walk(self.items_tree.topLevelItem(index))

    def expand_all(self) -> None:
        """Expand every entry node of the cost tree."""
        self._collapsed.clear()
        self.items_tree.expandAll()
        self._reindex_rows()

    def collapse_all(self) -> None:
        """Collapse every entry node of the cost tree."""
        self._collapsed = {
            key[1] for key in self._row_items if key[0] == "entry"
        }
        self.items_tree.collapseAll()
        self._reindex_rows()

    def expand_selected(self) -> None:
        """Expand only the selected entry node, if it has children."""
        item = self.items_tree.currentItem()
        if item is not None and item.childCount() > 0:
            item.setExpanded(True)

    def collapse_selected(self) -> None:
        """Collapse only the selected entry node, if it has children."""
        item = self.items_tree.currentItem()
        if item is not None and item.childCount() > 0:
            item.setExpanded(False)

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
                        self._collapsed.discard(key[1])
                    else:
                        self._collapsed.add(key[1])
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
        self.panel.show_item(self.project, item)
        self.panel.show()
        self.panel_container.show()

    def _close_panel(self) -> None:
        """Hide the line-item panel and its container."""
        self.panel.hide()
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
        self.panel.show_new(self.project)
        self.panel.show()
        self.panel_container.show()
        self.panel.details_input.setFocus()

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
            if self.panel.creating:
                item = self.storage.add_line_item(
                    self.project.id,
                    str(values["description"]),
                    quantity,
                    price,
                    str(values["cbs_code"]),
                )
            else:
                item = self.storage.update_line_item(
                    self.panel.item_id,
                    str(values["description"]),
                    quantity,
                    price,
                    str(values["cbs_code"]),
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
        """Delete the panel's line item (no confirmation, like the toolbar)."""
        if self.panel.creating or self.panel.item_id is None:
            return
        item = self._find_item(self.panel.item_id)
        if item is None:
            return
        self.storage.delete_line_item(item.id)
        self._set_selected(None)
        self.error_label.setText("")
        self._close_panel()
        self.refresh()

    def delete_line_item(self, item: LineItem) -> None:
        """Delete a line item and refresh the tree and total."""
        self.storage.delete_line_item(item.id)
        self.refresh()

    def delete_selected_item(self) -> None:
        """Delete the line item of the currently selected table row."""
        item = self._selected_item()
        if item is None:
            self.error_label.setText(tr("select a line item first"))
            return
        self.delete_line_item(item)
        self._set_selected(None)
        self._close_panel()

    def showEvent(self, event) -> None:
        """Retry the pending panel-width restore when the screen is shown."""
        super().showEvent(event)
        if self._pending_panel_width is not None:
            self._panel_width_timer.start(0)

    def _saved_panel_width(self) -> int | None:
        """The persisted panel width, or None when absent or invalid."""
        raw = self.window.settings.value(ITEM_PANEL_WIDTH_SETTING_KEY)
        if raw is None:
            return None
        try:
            width = int(str(raw))
        except ValueError:
            return None
        return width if width >= PANEL_MINIMUM_WIDTH else None

    def _on_panel_width_moved(self, pos: int, index: int) -> None:
        """Persist the panel width when the user drags its left edge."""
        width = self.panel_container.width()
        if width > 0:
            self.window.settings.setValue(ITEM_PANEL_WIDTH_SETTING_KEY, width)

    def _apply_pending_panel_width(self) -> None:
        """Apply the saved/default panel width once the layout has settled.

        Runs on a zero timer after the panel's show event: at show time the
        splitter may still carry stale geometry, and ``setSizes`` only scales
        proportionally before it has its real size. Does nothing while the
        panel is hidden; a later show event retries. The splitter itself
        remembers the width across hide/show cycles, so the pending width
        clears after the first successful apply.
        """
        if self._pending_panel_width is None or not self.panel_container.isVisible():
            return
        width = self._pending_panel_width
        self._pending_panel_width = None
        total = self.splitter.width() - self.splitter.handleWidth()
        self.splitter.setSizes([max(0, total - width), width])
