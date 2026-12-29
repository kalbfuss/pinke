"""Project detail tab: line items as a hierarchical CBS tree plus a panel.
"""
from __future__ import annotations
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont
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
    GroupHeaderBand,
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

    The tree shows the project itself as the root row (CBS code "Project",
    project total in the "Grand total" cell); below it the template's CBS
    entries that carry costs (plus their ancestors) with the subtree costs
    aggregated on the entry rows; line
    items are child rows of their entry, numbered when an entry has
    several. Selecting an item row opens the editable line-item panel
    right of the tree; the toolbar expands or collapses all entry nodes.
    The tree's columns are fixed: only the CBS code and the Description are
    visible next to the dynamic group cost columns (no configuration button).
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
        self._collapsed_phases: set[int] = set()  # phase ids with collapsed columns
        self.title_label = QLabel("")
        apply_title_role(self.title_label)
        header = QHBoxLayout()
        header.addWidget(self.title_label)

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
        )
        # alias kept for call sites and tests
        self.column_widths = self.column_config.column_widths
        bold = self.items_tree.font()
        bold.setBold(True)
        self._grand_total_font = bold  # "Grand total" column: bold
        phase_total_font = QFont(bold)
        phase_total_font.setItalic(True)
        self._phase_total_font = phase_total_font  # phase "Total" columns: bold+italic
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

        # the tree sits in a container with the phase group band above its header
        self.tree_container = QWidget()
        tree_layout = QVBoxLayout(self.tree_container)
        tree_layout.setContentsMargins(0, 0, 0, 0)
        tree_layout.setSpacing(0)
        self.group_band = GroupHeaderBand(self.items_tree, self.tree_container)
        self.group_band.hide()
        self.group_band.group_clicked.connect(self._on_group_clicked)
        tree_layout.addWidget(self.group_band)
        tree_layout.addWidget(self.items_tree, 1)

        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        self.splitter.addWidget(self.tree_container)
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
        layout.addWidget(self.splitter, 1)
        layout.addWidget(self.error_label)

        self.retranslate()

    def retranslate(self) -> None:
        """Re-apply the active language to all visible texts of this screen."""
        retranslate_tree(self.items_tree)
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
        self._collapsed_phases.clear()
        self._close_panel()
        self.title_label.setText(project.name)
        self.error_label.setText("")
        self.title_changed.emit(project.name)
        self.refresh()

    def selected_project_id(self) -> int | None:
        """Return the open detail project's ID when a project is bound."""
        return self.project.id if self.project is not None else None

    def refresh(self) -> None:
        """Rebuild the cost tree (project root row plus CBS entries) from storage.

        Entry rows show the aggregated subtree total as a raw float;
        line-item rows show their own values. The localized entry titles
        come from the project's template. The previous selection is
        restored when its row still exists.
        """
        if self.project is None:
            return
        self.project = self.storage.get_project(self.project.id)
        if self.project is None:
            return
        self.title_label.setText(self.project.name)
        self.title_changed.emit(self.project.name)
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

        # the project itself is the tree's root row; all entry rows are its children
        project_row = QTreeWidgetItem()
        set_tree_cells(
            self.items_tree,
            project_row,
            (tr("Project"), "", "", "", "-", ""),
            currency,
        )
        project_row.setData(0, Qt.ItemDataRole.UserRole, ("project", self.project.id))
        self.items_tree.addTopLevelItem(project_row)
        self._row_items[("project", self.project.id)] = project_row
        self._rows.append(("project", self.project.id))

        def build(nodes: list[CostNode], parent: QTreeWidgetItem | None) -> None:
            for node in nodes:
                entry_row = QTreeWidgetItem()
                set_tree_cells(
                    self.items_tree,
                    entry_row,
                    # entry rows aggregate exclusively in the "Grand total" column
                    (node.code, titles.get(node.code, ""), "", "", "-", ""),
                    currency,
                )
                entry_row.setData(0, Qt.ItemDataRole.UserRole, ("entry", node.code))
                if parent is None:
                    self.items_tree.addTopLevelItem(entry_row)
                else:
                    parent.addChild(entry_row)
                self._row_items[("entry", node.code)] = entry_row
                self._rows.append(("entry", node.code))
                entry_combo_sums: dict[tuple[int | None, int | None], float] = {}
                entry_phase_sums: dict[int | None, float] = {}
                entry_grand = 0.0

                def accumulate(
                    combo_sums: dict, phase_sums: dict, grand: float
                ) -> None:
                    for key, amount in combo_sums.items():
                        entry_combo_sums[key] = entry_combo_sums.get(key, 0.0) + amount
                    for phase_id, amount in phase_sums.items():
                        entry_phase_sums[phase_id] = (
                            entry_phase_sums.get(phase_id, 0.0) + amount
                        )
                    nonlocal entry_grand
                    entry_grand += grand

                for line_item, display_code in node.items:
                    item_row = QTreeWidgetItem()
                    item_currency = (
                        currencies.get(line_item.currency_code) if line_item.currency_code else None
                    ) or currency
                    total_local = line_total(line_item)
                    if line_item.use_unit:
                        qty_cell: object = f"{line_item.quantity:g}"
                        price_cell: object = (line_item.unit_price, item_currency)
                    else:
                        # direct-cost item: no quantity and no unit price apply
                        qty_cell = "-"
                        price_cell = "-"
                    set_tree_cells(
                        self.items_tree,
                        item_row,
                        (
                            display_code,
                            line_item.description,
                            qty_cell,
                            price_cell,
                            "-" if total_local == 0 else (total_local, item_currency),
                            line_item.currency_code or "",
                        ),
                        currency,
                    )
                    combo_sums, phase_sums, grand = self._alloc_sums(
                        line_item, self._item_allocations(allocations, line_item)
                    )
                    self._set_group_cells(item_row, combo_sums, phase_sums, grand, currency)
                    accumulate(combo_sums, phase_sums, grand)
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
                        combo_sums, phase_sums, grand = self._alloc_sums(
                            line_item, self._item_allocations(allocations, line_item)
                        )
                        accumulate(combo_sums, phase_sums, grand)
                self._set_group_cells(
                    entry_row, entry_combo_sums, entry_phase_sums, entry_grand, currency
                )
                entry_row.setExpanded(node.code not in self.collapse_tracker.collapsed)
                build(node.children, entry_row)

        build(cost_tree(entries, items), project_row)
        # the project root aggregates every line item into its group and grand-total cells
        project_combo_sums: dict[tuple[int | None, int | None], float] = {}
        project_phase_sums: dict[int | None, float] = {}
        project_grand = 0.0
        for line_item in items:
            combo_sums, phase_sums, grand = self._alloc_sums(
                line_item, self._item_allocations(allocations, line_item)
            )
            for key, amount in combo_sums.items():
                project_combo_sums[key] = project_combo_sums.get(key, 0.0) + amount
            for phase_id, amount in phase_sums.items():
                project_phase_sums[phase_id] = project_phase_sums.get(phase_id, 0.0) + amount
            project_grand += grand
        self._set_group_cells(
            project_row, project_combo_sums, project_phase_sums, project_grand, currency
        )
        # the root row always shows the project total, even when zero (no "-")
        if self._grand_total_column is not None:
            project_row.setText(
                self._grand_total_column, format_amount(project_grand, currency)
            )
        project_row.setExpanded(True)
        self._restore_selection()
        self._syncing = False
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
        """Append the two-level phase/subproject column groups after the static columns.

        First level: one group per configured phase, shown as a labeled span
        in the band above the header. Second level: inside each phase group,
        one column per configured subproject headed with the subproject's
        name, followed by a bold+italic "Total" column for the phase. The last
        column on the far right is always the bold "Grand total" (even without
        phases/subprojects — it carries the row's project-currency total).
        With subprojects but no phases, a single unnamed group holds the
        subproject columns. A phase in ``_collapsed_phases`` gets no
        subproject columns at all — only its "Total" column is created —
        so collapsing leaves no gap (no hidden sections) in the table.
        """
        base = len(ITEM_COLUMNS)
        self._combo_columns: dict[tuple[int | None, int], int] = {}
        self._phase_total_columns: dict[int, int] = {}
        self._band_phase_ids: list[int | None] = []
        self._grand_total_column: int | None = None
        col = base
        right = Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        header = self.items_tree.header()
        header_item = self.items_tree.headerItem()
        groups = [(phase.id, phase.name) for phase in phases]
        if not groups and subprojects:
            groups = [(None, "")]  # one unnamed group so the subproject columns show
        band_groups: list[tuple[str, int, int]] = []
        for phase_id, phase_name in groups:
            first = col
            if phase_id is None or phase_id not in self._collapsed_phases:
                for sub in subprojects:
                    self._combo_columns[(phase_id, sub.id)] = col
                    header_item.setText(col, sub.name)
                    col += 1
            if phase_id is not None:
                self._phase_total_columns[phase_id] = col
                header_item.setText(col, tr("Total"))
                header_item.setFont(col, self._phase_total_font)
                col += 1
            band_groups.append((phase_name, first, col - 1))
            self._band_phase_ids.append(phase_id)
        # the "Grand total" is always the last column, also without groups
        self._grand_total_column = col
        header_item.setText(col, tr("Grand total"))
        header_item.setFont(col, self._grand_total_font)
        col += 1
        # programmatic section setup: not user drags, so the width machinery
        # must not record the initial 110 px as dragged widths
        widths = self.column_config.column_widths
        widths.begin_update()
        try:
            self.items_tree.setColumnCount(col)
            for c in range(base, col):
                header_item.setTextAlignment(c, right)
                header.resizeSection(c, 110)
        finally:
            widths.end_update()
        self.group_band.set_groups(
            band_groups,
            collapsed={
                index
                for index, phase_id in enumerate(self._band_phase_ids)
                if phase_id is not None and phase_id in self._collapsed_phases
            },
        )
        self.group_band.setVisible(any(label for label, _f, _l in band_groups))
        self.column_config.column_widths.refresh_layout()

    def _on_group_clicked(self, index: int) -> None:
        """Toggle the clicked phase group and rebuild the tree.

        A collapsed phase shows only its "Total" column; the columns are
        rebuilt (not hidden), so no gap appears in the table.
        """
        if index >= len(self._band_phase_ids):
            return
        phase_id = self._band_phase_ids[index]
        if phase_id is None:
            return
        if phase_id in self._collapsed_phases:
            self._collapsed_phases.discard(phase_id)
        else:
            self._collapsed_phases.add(phase_id)
        self.refresh()

    def _item_allocations(
        self, allocations: dict[int, list[LineItemAllocation]], item: LineItem
    ) -> list[LineItemAllocation]:
        """The item's allocation rows; a legacy item without rows counts as one
        unassigned allocation of its whole quantity (as in the editor panel)."""
        rows = allocations.get(item.id)
        if rows:
            return rows
        return [LineItemAllocation(line_item_id=item.id, quantity=item.quantity)]

    def _alloc_sums(
        self, item: LineItem, allocations: list[LineItemAllocation]
    ) -> tuple[dict[tuple[int | None, int | None], float], dict[int | None, float], float]:
        """Per-combination sums, per-phase sums, and the grand total of the item.

        All amounts are converted into the project's primary currency.
        """
        combo_sums: dict[tuple[int | None, int | None], float] = {}
        phase_sums: dict[int | None, float] = {}
        grand = 0.0
        for alloc in allocations:
            # with use_unit the allocation holds a quantity, without it a direct cost
            local_amount = (
                alloc.quantity * item.unit_price if item.use_unit else alloc.quantity
            )
            amount = self.storage.convert_amount(
                self.project.id, item.currency_code, local_amount
            )
            key = (alloc.phase_id, alloc.subproject_id)
            combo_sums[key] = combo_sums.get(key, 0.0) + amount
            phase_sums[alloc.phase_id] = phase_sums.get(alloc.phase_id, 0.0) + amount
            grand += amount
        return combo_sums, phase_sums, grand

    def _set_group_cells(
        self,
        row: QTreeWidgetItem,
        combo_sums: dict[tuple[int | None, int | None], float],
        phase_sums: dict[int | None, float],
        grand: float,
        currency: Currency | None,
    ) -> None:
        """Write the grouped project-currency amounts into a row.

        Each (phase, subproject) column shows the converted total for exactly
        that combination; each phase "Total" column and the "Grand total"
        column show their sum. Missing or zero amounts are shown as "-".
        The phase "Total" and "Grand total" cells are bold (the phase "Total"
        additionally italic).
        """
        right = Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter

        def money(amount: float) -> str:
            return format_amount(amount, currency) if amount else "-"

        for (phase_id, sub_id), col in self._combo_columns.items():
            row.setText(col, money(combo_sums.get((phase_id, sub_id), 0.0)))
            row.setTextAlignment(col, right)
        for phase_id, col in self._phase_total_columns.items():
            row.setText(col, money(phase_sums.get(phase_id, 0.0)))
            row.setTextAlignment(col, right)
            row.setFont(col, self._phase_total_font)
        if self._grand_total_column is not None:
            row.setText(self._grand_total_column, money(grand))
            row.setTextAlignment(self._grand_total_column, right)
            row.setFont(self._grand_total_column, self._grand_total_font)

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
                # every node follows the same rule — including the project
                # root, so a manually collapsed root is re-expanded and cannot
                # hide the deeper levels from this action
                expanded = item_level < level
                item.setExpanded(expanded)
                if key[0] == "entry":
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
        panel itself is pure presentation. Allocation rows without both a
        phase and a subproject are dropped (deleted) on save. Validation
        errors show in the panel's error label and keep it open.
        """
        if self.project is None:
            return
        values = self.panel.field_values()
        try:
            use_unit = bool(values.get("use_unit", True))
            price_text = str(values["unit_price"])
            if use_unit or price_text.strip():
                price = parse_number(price_text, "unit price")
            else:
                price = 0.0  # unit mode off with an empty locked price field
            parsed: list[tuple[int | None, int | None, float]] = []
            for phase_id, subproject_id, qty_text in self.panel.allocations():
                # rows without both a phase and a subproject are dropped on save
                if phase_id is None or subproject_id is None:
                    continue
                if qty_text.strip():
                    parsed.append(
                        (phase_id, subproject_id, parse_number(qty_text, "quantity"))
                    )
            require_unique_allocation_keys([(p, s) for p, s, _q in parsed])
            # the item's quantity is the sum of its allocation quantities
            quantity = sum(q for _p, _s, q in parsed)
            currency_code = values.get("currency_code") or None
            unit_code = values.get("unit_code")
            unit_code = str(unit_code) if unit_code is not None else None
            if self.panel.creating:
                item = self.storage.add_line_item(
                    self.project.id,
                    str(values["description"]),
                    quantity,
                    price,
                    str(values["cbs_code"]),
                    currency_code=currency_code,
                    notes=str(values["notes"]),
                    unit_code=unit_code,
                    use_unit=use_unit,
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
                    unit_code=unit_code,
                    use_unit=use_unit,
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
