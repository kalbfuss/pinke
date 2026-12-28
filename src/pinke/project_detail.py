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
    LineItemAllocation,
    Project,
    converted_total,
    format_amount,
    line_total,
)
from pinke.uistyle import apply_title_role, make_error_label
from pinke.validation import (
    ValidationError,
    parse_number,
    require_unique_allocation_keys,
)
from typing import TYPE_CHECKING
from pinke.panels import LineItemEditorPanel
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
    ItemsTree,
    retranslate_tree,
    set_tree_cells,
    visible_row_keys,
)

if TYPE_CHECKING:
    from pinke.app import MainWindow


def child_items(node: CostNode):
    """All (line item, display code) pairs of a cost node's subtree, in tree order."""
    yield from node.items
    for child in node.children:
        yield from child_items(child)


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

        self.panel = LineItemEditorPanel(self.storage, window.settings, self)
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
        currency = self._currency()
        currencies = {c.code: c for c in self.storage.list_currencies()}
        template = self.storage.get_template(self.project.cbs_template_id)
        entries = (
            self.storage.entries_for_template(template.id) if template else []
        )
        items = self.storage.line_items_for_project(self.project.id)
        allocations = self.storage.allocations_for_project(self.project.id)
        phases = self.storage.list_phases(self.project.id)
        subprojects = self.storage.list_subprojects(self.project.id)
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
        self._apply_group_columns(phases, subprojects)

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
                entry_phase_sums: dict[int, float] = {}
                entry_sub_sums: dict[int, float] = {}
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
                    phase_sums, sub_sums = self._alloc_sums(
                        line_item, allocations.get(line_item.id, [])
                    )
                    self._set_group_cells(item_row, phase_sums, sub_sums, currency)
                    for phase_id, amount in phase_sums.items():
                        entry_phase_sums[phase_id] = entry_phase_sums.get(phase_id, 0.0) + amount
                    for sub_id, amount in sub_sums.items():
                        entry_sub_sums[sub_id] = entry_sub_sums.get(sub_id, 0.0) + amount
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
                for child in node.children:
                    for line_item, _code in child_items(child):
                        phase_sums, sub_sums = self._alloc_sums(
                            line_item, allocations.get(line_item.id, [])
                        )
                        for phase_id, amount in phase_sums.items():
                            entry_phase_sums[phase_id] = entry_phase_sums.get(phase_id, 0.0) + amount
                        for sub_id, amount in sub_sums.items():
                            entry_sub_sums[sub_id] = entry_sub_sums.get(sub_id, 0.0) + amount
                self._set_group_cells(entry_row, entry_phase_sums, entry_sub_sums, currency)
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

    def _apply_group_columns(self, phases: list, subprojects: list) -> None:
        """Append the phase/subproject column groups after the static columns.

        One column per configured phase and per configured subproject (project-
        currency amounts), each non-empty group closed by a "Grand total" column
        with the group's sum. Groups without entries are left out entirely.
        """
        base = len(ITEM_COLUMNS)
        self._phase_columns: dict[int, int] = {}
        self._subproject_columns: dict[int, int] = {}
        self._phase_grand_column: int | None = None
        self._subproject_grand_column: int | None = None
        col = base
        right = Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        header_item = self.items_tree.headerItem()
        if phases:
            for phase in phases:
                self._phase_columns[phase.id] = col
                header_item.setText(col, phase.name)
                header_item.setTextAlignment(col, right)
                self.items_tree.header().resizeSection(col, 110)
                col += 1
            self._phase_grand_column = col
            header_item.setText(col, tr("Grand total"))
            header_item.setTextAlignment(col, right)
            self.items_tree.header().resizeSection(col, 110)
            col += 1
        if subprojects:
            for sub in subprojects:
                self._subproject_columns[sub.id] = col
                header_item.setText(col, sub.name)
                header_item.setTextAlignment(col, right)
                self.items_tree.header().resizeSection(col, 110)
                col += 1
            self._subproject_grand_column = col
            header_item.setText(col, tr("Grand total"))
            header_item.setTextAlignment(col, right)
            self.items_tree.header().resizeSection(col, 110)
            col += 1
        self.items_tree.setColumnCount(col)

    def _alloc_sums(
        self, item: LineItem, allocations: list[LineItemAllocation]
    ) -> tuple[dict[int, float], dict[int, float]]:
        """Per-phase and per-subproject sums of the item's converted allocation amounts."""
        phase_sums: dict[int, float] = {}
        sub_sums: dict[int, float] = {}
        for alloc in allocations:
            amount = self.storage.convert_amount(
                self.project.id, item.currency_code, alloc.quantity * item.unit_price
            )
            if alloc.phase_id is not None:
                phase_sums[alloc.phase_id] = phase_sums.get(alloc.phase_id, 0.0) + amount
            if alloc.subproject_id is not None:
                sub_sums[alloc.subproject_id] = sub_sums.get(alloc.subproject_id, 0.0) + amount
        return phase_sums, sub_sums

    def _set_group_cells(
        self,
        row: QTreeWidgetItem,
        phase_sums: dict[int, float],
        sub_sums: dict[int, float],
        currency: Currency | None,
    ) -> None:
        """Write the grouped project-currency amounts and group grand totals into a row."""
        right = Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        phase_total = 0.0
        for phase_id, col in self._phase_columns.items():
            amount = phase_sums.get(phase_id, 0.0)
            phase_total += amount
            row.setText(col, format_amount(amount, currency) if amount else "")
            row.setTextAlignment(col, right)
        if self._phase_grand_column is not None:
            row.setText(self._phase_grand_column, format_amount(phase_total, currency))
            row.setTextAlignment(self._phase_grand_column, right)
        sub_total = 0.0
        for sub_id, col in self._subproject_columns.items():
            amount = sub_sums.get(sub_id, 0.0)
            sub_total += amount
            row.setText(col, format_amount(amount, currency) if amount else "")
            row.setTextAlignment(col, right)
        if self._subproject_grand_column is not None:
            row.setText(self._subproject_grand_column, format_amount(sub_total, currency))
            row.setTextAlignment(self._subproject_grand_column, right)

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
            price = parse_number(str(values["unit_price"]), "unit price")
            parsed: list[tuple[int | None, int | None, float]] = []
            for phase_id, subproject_id, qty_text in self.panel.allocations():
                if qty_text.strip():
                    parsed.append(
                        (phase_id, subproject_id, parse_number(qty_text, "quantity"))
                    )
            require_unique_allocation_keys([(p, s) for p, s, _q in parsed])
            # the item's quantity is the sum of its allocation quantities
            quantity = sum(q for _p, _s, q in parsed)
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
            if item is not None:
                self.storage.set_allocations(item.id, parsed)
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
