"""Table view building blocks for pinke: the table factory, column
alignment, row rendering, and clickable column sorting.

Split out of ``ui_helpers`` (change ``ui-code-reuse``); the tree building
blocks live in ``ui_trees``, the column machinery in ``ui_columns``, the
generic widgets in ``ui_helpers``.
"""
from __future__ import annotations
from collections.abc import Callable
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHeaderView,
    QTableWidget,
    QTableWidgetItem,
)
from pinke.i18n import tr
from pinke.models import Currency, format_amount
from pinke.uistyle import apply_table_padding

def _set_header_labels(view, headers: list[str], set_labels, set_alignment) -> None:
    """Store the English header keys on the view, translate, align columns.

    ``set_labels`` sets the translated labels on the view's header;
    ``set_alignment(column, alignment)`` sets one header section's alignment
    per column type (right for numeric columns, left for text).
    """
    view.header_keys = list(headers)
    set_labels([tr(header) for header in headers])
    for column in range(len(view.header_keys)):
        set_alignment(column, column_alignment(view, column))


def make_table(
    headers: list[str],
    numeric_columns: tuple[int, ...] = (),
    sortable: bool = True,
) -> QTableWidget:
    """Read-only table with a header row and whole-row selection.

    ``headers`` are English source texts; they are translated via ``tr()`` and
    kept on the table as ``header_keys`` so ``retranslate_table`` can re-apply
    the active language later. Columns whose index is in ``numeric_columns``
    are right-aligned (cells and header); all other columns are left-aligned.
    When ``sortable`` is false, the header sections are not clickable (the CBS
    entry table stays in tree order). Column widths are managed per screen by
    ``ColumnWidths`` (user-resizable and persisted), not here. Every table
    gets the uniform padding (``apply_table_padding``): cells and header.
    """
    table = QTableWidget(0, len(headers))
    apply_table_padding(table)
    table.numeric_columns = frozenset(numeric_columns)
    _set_header_labels(
        table,
        headers,
        table.setHorizontalHeaderLabels,
        lambda column, alignment: table.horizontalHeaderItem(column).setTextAlignment(
            alignment
        ),
    )
    table.horizontalHeader().setSectionsClickable(sortable)
    table.setSelectionBehavior(QAbstractItemView.SelectRows)
    table.setSelectionMode(QAbstractItemView.SingleSelection)
    table.setEditTriggers(QAbstractItemView.NoEditTriggers)
    table.verticalHeader().setVisible(False)
    return table


def column_alignment(table: QTableWidget, column: int) -> Qt.AlignmentFlag:
    """Alignment of a column's cells and header: right for numeric, left for text."""
    if column in table.numeric_columns:
        return Qt.AlignRight | Qt.AlignVCenter
    return Qt.AlignLeft | Qt.AlignVCenter


def retranslate_table(table: QTableWidget) -> None:
    """Re-apply the active language to a table's header labels and alignment."""
    _set_header_labels(
        table,
        table.header_keys,
        table.setHorizontalHeaderLabels,
        lambda column, alignment: table.horizontalHeaderItem(column).setTextAlignment(
            alignment
        ),
    )


def set_table_rows(
    table: QTableWidget, rows: list[tuple], currency: Currency | None = None
) -> None:
    """Replace all rows of a table widget; cells aligned per column type.

    Float cells are money amounts and are rendered with ``format_amount``
    (with the given currency when provided); all other values are shown as
    their string form. Keeping raw floats in the rows lets the clickable
    column sorting order by the numeric value instead of parsing the
    formatted text.
    """
    table.setUpdatesEnabled(False)
    table.setRowCount(len(rows))
    for row_index, row in enumerate(rows):
        for column, value in enumerate(row):
            if isinstance(value, float):
                text = format_amount(value, currency)
            else:
                text = str(value)
            cell = QTableWidgetItem(text)
            cell.setTextAlignment(column_alignment(table, column))
            table.setItem(row_index, column, cell)
    table.setUpdatesEnabled(True)


def _sort_key(value: str, numeric: bool) -> float | str:
    """Sort key of a cell value: numeric value for numeric columns, text else."""
    return float(value) if numeric else str(value)



class SortController:
    """Clickable column sorting state shared by tables and trees.

    Owns the sort state (column, direction) and toggles it on header
    clicks: a new column sorts ascending, clicking the same column
    reverses. ``clear`` resets to the natural order. Subclasses bind their
    header via ``_bind_header`` and apply the header's native sort indicator
    via ``_apply_indicator``.
    """

    def __init__(self, on_change: Callable[[], None]) -> None:
        self.column: int | None = None
        self.descending = False
        self._on_change = on_change

    def _bind_header(self, header: QHeaderView) -> None:
        """Connect the header's sectionClicked to the toggle handler."""
        header.sectionClicked.connect(self._on_section_clicked)

    def _on_section_clicked(self, column: int) -> None:
        """Sort by a new column ascending; clicking the same column reverses."""
        if self.column == column:
            self.descending = not self.descending
        else:
            self.column = column
            self.descending = False
        self._on_change()

    def _apply_indicator(self, header: QHeaderView) -> None:
        """Update the header's sort indicator from the current sort state."""
        if self.column is None:
            header.setSortIndicatorShown(False)
            return
        header.setSortIndicator(
            self.column, Qt.DescendingOrder if self.descending else Qt.AscendingOrder
        )
        header.setSortIndicatorShown(True)

    def clear(self) -> None:
        """Reset to the natural order and hide the sort indicator."""
        self.column = None
        self.descending = False


class TableSort(SortController):
    """Clickable column sorting for one table.

    Reorders rows and their row-id list together in ``apply`` so the
    screens' ``ids[row]`` mapping always matches the visible row. The sort
    is stable: equal keys keep their natural order.
    """

    def __init__(self, table: QTableWidget, on_change: Callable[[], None]) -> None:
        super().__init__(on_change)
        self.table = table
        self._bind_header(table.horizontalHeader())

    def apply(self, rows: list[tuple], ids: list[int]) -> tuple[list[tuple], list[int]]:
        """Return rows and ids in display order and update the sort indicator."""
        header = self.table.horizontalHeader()
        if self.column is None:
            self._apply_indicator(header)
            return rows, ids
        numeric = self.column in self.table.numeric_columns
        order = sorted(
            range(len(rows)),
            key=lambda i: _sort_key(rows[i][self.column], numeric),
            reverse=self.descending,
        )
        self._apply_indicator(header)
        return [rows[i] for i in order], [ids[i] for i in order]
