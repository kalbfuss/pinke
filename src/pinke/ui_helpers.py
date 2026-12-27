"""Shared Qt view building blocks for pinke: tables, trees, column
configuration, sorting, icons, and the description field.
"""
from __future__ import annotations
from collections.abc import Callable
from PySide6.QtCore import QEvent, QObject, QRectF, QSettings, Qt, QTimer
from PySide6.QtGui import QIcon, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QComboBox,
    QDialog,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QSplitter,
    QStyle,
    QTableWidget,
    QTableWidgetItem,
    QToolButton,
    QTreeWidget,
    QTreeWidgetItemIterator,
    QVBoxLayout,
    QWidget,
)
from pinke.dialogs import ColumnsDialog
from pinke.i18n import tr
from pinke.models import Currency, format_amount

TOP_LEVEL_LABEL = "top level"
"""Message key of the top-level entry in pickers."""


OVERVIEW_COLUMNS: list[tuple[str, str, bool]] = [
    ("name", "Name", True),
    ("cbs", "CBS", False),
    ("sponsor", "Sponsor", False),
    ("manager", "Project manager", False),
    ("location", "Location", False),
    ("total", "Total", False),
]
"""Overview tree columns as (key, header msgid, locked) in display order.

The tree always has all columns with stable indices; visibility is pure
header state. Locked columns (Name) are always visible.
"""

DEFAULT_OVERVIEW_COLUMNS = ("name", "sponsor", "manager", "location", "total")
"""Column keys visible when no configuration is stored."""

OVERVIEW_COLUMN_INDEX = {
    key: index for index, (key, _label, _locked) in enumerate(OVERVIEW_COLUMNS)
}
"""Map of overview column key to its stable logical index."""

TOTAL_COLUMN_INDEX = OVERVIEW_COLUMN_INDEX["total"]
"""Fixed index of the Total column in the overview tree."""

COLUMNS_BUTTON_STRIP = 26
"""Pixel strip reserved at the header's right end for the columns button."""

ITEM_COLUMNS: list[tuple[str, str, bool]] = [
    ("code", "CBS code", True),
    ("description", "Description", False),
    ("details", "Details", False),
    ("qty", "Qty", False),
    ("price", "Unit price", False),
    ("total", "Total", False),
]
"""Line-item table columns as (key, header msgid, locked) in display order.

The table always has all columns with stable indices; visibility is pure
header state. The locked CBS-code column is always visible and first (the
analog of the overview's Name). ``description`` is the CBS entry's title
from the project's template; ``details`` is the line item's own text.
"""

DEFAULT_ITEM_COLUMNS = ("code", "description", "details", "qty", "price", "total")
"""Column keys visible when no configuration is stored."""

ITEM_COLUMN_INDEX = {
    key: index for index, (key, _label, _locked) in enumerate(ITEM_COLUMNS)
}
"""Map of line-item column key to its stable logical index."""

ITEM_PANEL_WIDTH_SETTING_KEY = "itemPanel/width"
"""QSettings key of the persisted line-item detail panel width."""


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
    ``ColumnWidths`` (user-resizable and persisted), not here.
    """
    table = QTableWidget(0, len(headers))
    table.header_keys = list(headers)
    table.setHorizontalHeaderLabels([tr(header) for header in headers])
    table.horizontalHeader().setSectionsClickable(sortable)
    table.numeric_columns = frozenset(numeric_columns)
    for column in range(len(headers)):
        table.horizontalHeaderItem(column).setTextAlignment(
            column_alignment(table, column)
        )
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


def kind_icon(kind: str) -> QIcon:
    """The standard icon for an overview entry kind ("folder" or "project").

    Native style icons keep the platform look and feel on every OS, adapt to
    light and dark themes automatically, and need no bundled assets. Requires
    a running QApplication (for ``QApplication.style()``), which always
    exists when the UI builds the overview tree.
    """
    style = QApplication.style()
    if kind == "folder":
        return style.standardIcon(QStyle.StandardPixmap.SP_DirIcon)
    return style.standardIcon(QStyle.StandardPixmap.SP_FileIcon)


def retranslate_table(table: QTableWidget) -> None:
    """Re-apply the active language to a table's header labels and alignment."""
    table.setHorizontalHeaderLabels([tr(header) for header in table.header_keys])
    for column in range(len(table.header_keys)):
        table.horizontalHeaderItem(column).setTextAlignment(
            column_alignment(table, column)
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


class OverviewTree(QTreeWidget):
    """Overview tree with manual drag'n'drop ordering via the screen.

    Set up like the former ``make_tree`` helper: English header keys kept
    as ``header_keys``, numeric columns right-aligned, single whole-row
    selection, no edit triggers, native disclosure triangles. Drag start
    records the dragged ``(kind, id)``; ``dragMoveEvent`` asks the screen's
    ``drop_target`` whether the current target is valid (invalid targets
    show a forbidden cursor and no indicator); ``dropEvent`` delegates to
    the screen's ``handle_drop`` and accepts the event without calling
    super, because the screen rebuilds the tree from storage.

    The drag only ever reports ``CopyAction``, never ``MoveAction``: after
    a drop that ``QAbstractItemView.startDrag`` sees completed with
    ``MoveAction`` on the view itself, Qt removes the dragged rows from
    the view (``clearOrRemove``) — which would delete the just-rebuilt,
    freshly selected row and make the moved entry disappear from the
    tree until the next restart. All move semantics live in the screen
    (storage plus rebuild), so the view-level drag is a pure gesture.

    The drop indicator position is computed here (``_indicator_position``)
    and painted here (``paintEvent``): Qt only recomputes its own
    indicator inside the base ``dragMoveEvent``, which this subclass
    replaces, so relying on ``dropIndicatorPosition()`` would freeze it
    at its initial value and misread edge drops (above/below a row)
    as drops onto the row.
    """

    def __init__(self, screen, headers: list[str], numeric_columns: tuple[int, ...] = ()):
        super().__init__()
        self.screen = screen
        self._dragged: tuple[str, int] | None = None
        self._drop_indicator: tuple[object, object] = (None, None)
        self.header_keys = list(headers)
        self.setColumnCount(len(headers))
        self.setHeaderLabels([tr(header) for header in headers])
        self.numeric_columns = frozenset(numeric_columns)
        for column in range(len(headers)):
            self.headerItem().setTextAlignment(column, column_alignment(self, column))
        self.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.setSelectionMode(QAbstractItemView.SingleSelection)
        self.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.setUniformRowHeights(True)
        # QTreeView stretches the last section by default; ColumnWidths
        # manages the last column itself (same layout as the tables).
        self.header().setStretchLastSection(False)
        self.setDragEnabled(True)
        self.setAcceptDrops(True)
        self.setDropIndicatorShown(True)
        self.setDragDropMode(QAbstractItemView.DragDrop)
        self.setDefaultDropAction(Qt.DropAction.CopyAction)

    def startDrag(self, supportedActions) -> None:
        """Record the dragged entry, then let Qt run the drag.

        The supported actions are restricted to ``CopyAction`` so the drag
        can never complete as a move (see the class docstring).
        """
        item = self.currentItem()
        self._dragged = (
            item.data(0, Qt.ItemDataRole.UserRole) if item is not None else None
        )
        super().startDrag(Qt.DropAction.CopyAction)

    def _indicator_position(self, pos) -> QAbstractItemView.DropIndicatorPosition:
        """The drop indicator position at a viewport position.

        The top and bottom edge zones of a row (a quarter of its height)
        mean above/below that row, the middle means onto the item, and
        empty space means the viewport. Computed here because Qt never
        updates ``dropIndicatorPosition()`` while this subclass replaces
        the base ``dragMoveEvent`` (see the class docstring).
        """
        item = self.itemAt(pos)
        if item is None:
            return QAbstractItemView.DropIndicatorPosition.OnViewport
        rect = self.visualItemRect(item)
        margin = max(2, rect.height() // 4)
        if pos.y() - rect.top() < margin:
            return QAbstractItemView.DropIndicatorPosition.AboveItem
        if rect.bottom() - pos.y() < margin:
            return QAbstractItemView.DropIndicatorPosition.BelowItem
        return QAbstractItemView.DropIndicatorPosition.OnItem

    def _show_drop_indicator(self, item, indicator) -> None:
        """Remember the current drop indicator and repaint if it changed."""
        state = (item, indicator)
        if state != self._drop_indicator:
            self._drop_indicator = state
            self.viewport().update()

    def dragMoveEvent(self, event) -> None:
        """Show the drop indicator only over valid targets."""
        pos = event.position().toPoint()
        item = self.itemAt(pos)
        indicator = self._indicator_position(pos)
        target = self.screen.drop_target(self._dragged, item, indicator)
        if self._dragged is None or target is None:
            self._show_drop_indicator(None, None)
            event.ignore()
            return
        self._show_drop_indicator(item, indicator)
        # never let the drag report a move, not even with Shift held
        event.setDropAction(Qt.DropAction.CopyAction)
        event.accept()

    def dragLeaveEvent(self, event) -> None:
        """Clear the drop indicator when the drag leaves the tree."""
        self._show_drop_indicator(None, None)
        super().dragLeaveEvent(event)

    def dropEvent(self, event) -> None:
        """Execute the drop via the screen; the tree is rebuilt from storage."""
        if self._dragged is None:
            event.ignore()
            return
        pos = event.position().toPoint()
        dragged = self._dragged
        item = self.itemAt(pos)
        indicator = self._indicator_position(pos)
        # clear before handle_drop rebuilds the tree and deletes the items
        self._dragged = None
        self._drop_indicator = (None, None)
        self.screen.handle_drop(dragged, item, indicator)
        # accept as a copy so Qt does not remove the rebuilt row (see class)
        event.setDropAction(Qt.DropAction.CopyAction)
        event.accept()

    def paintEvent(self, event) -> None:
        """Paint the tree and the drop indicator of an ongoing drag."""
        super().paintEvent(event)
        item, indicator = self._drop_indicator
        if item is None or indicator is None:
            return
        if indicator == QAbstractItemView.DropIndicatorPosition.OnViewport:
            return
        painter = QPainter(self.viewport())
        painter.setPen(QPen(self.palette().highlight().color(), 2))
        rect = self.visualItemRect(item)
        if indicator == QAbstractItemView.DropIndicatorPosition.OnItem:
            painter.drawRect(rect.adjusted(0, 0, -1, -1))
        elif indicator == QAbstractItemView.DropIndicatorPosition.AboveItem:
            painter.drawLine(rect.topLeft(), rect.topRight())
        else:  # BelowItem
            painter.drawLine(rect.bottomLeft(), rect.bottomRight())


class ItemsTree(QTreeWidget):
    """Hierarchical line-item tree of a project's cost estimation.

    Set up like ``OverviewTree`` without drag'n'drop: English header keys
    kept as ``header_keys``, numeric columns right-aligned, single
    whole-row selection, no edit triggers, native disclosure triangles.
    Each row carries its identity as UserRole data on column 0:
    ``("entry", code)`` for CBS entry nodes and ``("item", item_id)`` for
    line-item rows, so the screen can tell entry rows from item rows.
    """

    def __init__(self, headers: list[str], numeric_columns: tuple[int, ...] = ()):
        super().__init__()
        self.header_keys = list(headers)
        self.setColumnCount(len(headers))
        self.setHeaderLabels([tr(header) for header in headers])
        self.numeric_columns = frozenset(numeric_columns)
        for column in range(len(headers)):
            self.headerItem().setTextAlignment(column, column_alignment(self, column))
        self.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.setSelectionMode(QAbstractItemView.SingleSelection)
        self.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.setUniformRowHeights(True)
        # QTreeView stretches the last section by default; ColumnWidths
        # manages the last column itself (same layout as the tables).
        self.header().setStretchLastSection(False)


def retranslate_tree(tree: QTreeWidget) -> None:
    """Re-apply the active language to a tree's header labels and alignment."""
    tree.setHeaderLabels([tr(header) for header in tree.header_keys])
    for column in range(len(tree.header_keys)):
        tree.headerItem().setTextAlignment(column, column_alignment(tree, column))


def _sort_key(value: str, numeric: bool) -> float | str:
    """Sort key of a cell value: numeric value for numeric columns, text else."""
    return float(value) if numeric else str(value)


class TableSort:
    """Clickable column sorting for one table.

    Owns the sort state (column, direction), toggles it on header clicks, and
    reorders rows and their row-id list together in ``apply`` so the screens'
    ``ids[row]`` mapping always matches the visible row. The header arrow is
    rendered natively via the sort indicator. The sort is stable: equal keys
    keep their natural order.
    """

    def __init__(self, table: QTableWidget, on_change: Callable[[], None]) -> None:
        self.table = table
        self.column: int | None = None
        self.descending = False
        self._on_change = on_change
        table.horizontalHeader().sectionClicked.connect(self._on_section_clicked)

    def _on_section_clicked(self, column: int) -> None:
        """Sort by a new column ascending; clicking the same column reverses."""
        if self.column == column:
            self.descending = not self.descending
        else:
            self.column = column
            self.descending = False
        self._on_change()

    def apply(self, rows: list[tuple], ids: list[int]) -> tuple[list[tuple], list[int]]:
        """Return rows and ids in display order and update the sort indicator."""
        header = self.table.horizontalHeader()
        if self.column is None:
            header.setSortIndicatorShown(False)
            return rows, ids
        numeric = self.column in self.table.numeric_columns
        order = sorted(
            range(len(rows)),
            key=lambda i: _sort_key(rows[i][self.column], numeric),
            reverse=self.descending,
        )
        header.setSortIndicator(
            self.column, Qt.DescendingOrder if self.descending else Qt.AscendingOrder
        )
        header.setSortIndicatorShown(True)
        return [rows[i] for i in order], [ids[i] for i in order]


class TreeSort:
    """Clickable column sorting state for the overview tree.

    Owns the sort column and direction, toggles them on header clicks like
    ``TableSort``, and orders one sibling group in ``ordered``: folders
    before projects, each group by the active column (folders always by
    name — their other cells are empty; the default is name ascending).
    The header arrow is rendered natively via the sort indicator.
    """

    def __init__(self, tree: QTreeWidget, on_change: Callable[[], None]) -> None:
        self.tree = tree
        self.column: int | None = None
        self.descending = False
        self._on_change = on_change
        tree.header().sectionClicked.connect(self._on_section_clicked)

    def _on_section_clicked(self, column: int) -> None:
        """Sort by a new column ascending; clicking the same column reverses."""
        if self.column == column:
            self.descending = not self.descending
        else:
            self.column = column
            self.descending = False
        self._on_change()

    def ordered(self, entries: list[tuple]) -> list[tuple]:
        """Order one sibling group of ``(kind, name, cells, obj)`` entries.

        Without an active header sort the manual order (``position``)
        applies; with one, folders sort by name and projects by the column
        value. Folders always sort before projects.
        """
        def key(entry: tuple) -> tuple:
            kind, name, cells, obj = entry
            if self.column is None:
                position = obj.position
                return (
                    position is None,
                    position if position is not None else 0,
                    str(name),
                )
            if kind == "folder":
                return (str(name),)
            numeric = self.column in self.tree.numeric_columns
            return (_sort_key(cells[self.column], numeric),)

        folders = sorted(
            (entry for entry in entries if entry[0] == "folder"),
            key=key,
            reverse=self.descending,
        )
        projects = sorted(
            (entry for entry in entries if entry[0] == "project"),
            key=key,
            reverse=self.descending,
        )
        return folders + projects

    def apply_indicator(self) -> None:
        """Update the header's sort indicator from the current sort state."""
        header = self.tree.header()
        if self.column is None:
            header.setSortIndicatorShown(False)
            return
        header.setSortIndicator(
            self.column, Qt.DescendingOrder if self.descending else Qt.AscendingOrder
        )
        header.setSortIndicatorShown(True)

    def clear(self) -> None:
        """Reset to the manual order and hide the sort indicator."""
        self.column = None
        self.descending = False


class ColumnWidths(QObject):
    """User-resizable, persisted column widths with content-based minimums.

    Every column has a minimum width derived from its content (translated
    header label and cell texts, measured with the table's font metrics).
    Dragging a boundary never narrows a column below its minimum, and the
    automatic layout lets the last column absorb or yield space — but never
    below its minimum either: when space runs out, the columns overflow past
    the window edge and the table's horizontal scrollbar appears instead.

    Without saved widths the header starts in stretch mode; on the first
    header resize the stretch sizes are captured (clamped at the content
    minimums) and the header switches to interactive mode. Saved widths
    (QSettings key ``columns/<key>``, non-last columns only) are applied at
    construction as saved. Minimums are cached and invalidated by model and
    header data changes. Column widths are UI state, not data — they are not
    part of undo/redo.

    Hidden header sections are skipped everywhere: widths are persisted for
    the visible columns only, the last VISIBLE column in visual order
    absorbs or yields space, and user resizes of hidden columns are ignored.
    ``right_strip`` reserves pixels at the header's right end (for a corner
    button) that the absorbing column never fills.

    With ``column_keys`` the widths are persisted by column identity as
    "key:width" pairs, so a width stays with its column across reordering
    and restarts; without them the legacy positional format (aligned with
    the visible columns in visual order) is kept.
    """

    CELL_PADDING = 12  # pixels around the measured text width

    def __init__(
        self,
        table: QTableWidget | QTreeWidget,
        settings: QSettings,
        key: str,
        right_strip: int = 0,
        column_keys: list[str] | None = None,
    ) -> None:
        super().__init__(table)
        self.table = table
        self.settings = settings
        self.key = key
        self._right_strip = right_strip
        self._column_keys = column_keys
        self._header = (
            table.header()
            if isinstance(table, QTreeWidget)
            else table.horizontalHeader()
        )
        self._applying = False
        self._captured = False
        self._capture_requested = False
        self._minimums: list[int] | None = None
        self._layout_timer = QTimer(self)
        self._layout_timer.setSingleShot(True)
        self._layout_timer.timeout.connect(self._run_scheduled_layout)
        self._header.sectionResized.connect(self._on_section_resized)
        model = table.model()
        model.dataChanged.connect(self._invalidate_minimums)
        model.rowsInserted.connect(self._invalidate_minimums)
        model.rowsRemoved.connect(self._invalidate_minimums)
        model.modelReset.connect(self._invalidate_minimums)
        model.headerDataChanged.connect(self._invalidate_minimums)
        self._header.installEventFilter(self)
        saved = self._saved_widths()
        if saved is not None:
            self._captured = True
            self._switch_and_apply(saved)
        else:
            self._header.setSectionResizeMode(QHeaderView.Stretch)

    def _settings_key(self) -> str:
        """The QSettings key of this table's persisted widths."""
        return f"columns/{self.key}"

    def _visible_columns(self) -> list[int]:
        """The visible column indices in visual order (left to right)."""
        header = self._header
        columns = [
            column
            for column in range(header.count())
            if not header.isSectionHidden(column)
        ]
        return sorted(columns, key=lambda column: header.visualIndex(column))

    def begin_update(self) -> None:
        """Pause resize handling while the view reconfigures its sections."""
        self._applying = True

    def end_update(self) -> None:
        """Resume resize handling and schedule a fresh layout pass."""
        self._applying = False
        self._invalidate_minimums()

    def refresh_layout(self) -> None:
        """Invalidate the cached minimums and schedule a layout pass."""
        self._invalidate_minimums()

    def _saved_widths(self) -> list[int] | dict[str, int] | None:
        """The persisted column widths, or None when absent/invalid.

        With ``column_keys`` the widths are stored by column identity as
        "key:width" pairs; otherwise positionally, aligned with the visible
        columns in visual order (the last visible column is not persisted).
        """
        raw = self.settings.value(self._settings_key())
        if raw is None:
            return None
        if isinstance(raw, (list, tuple)):
            text = ",".join(str(part) for part in raw)
        else:
            text = str(raw)
        if self._column_keys is not None:
            return self._parse_keyed_widths(text)
        try:
            widths = [int(part.strip()) for part in text.split(",") if part.strip()]
        except ValueError:
            return None
        expected = max(0, len(self._visible_columns()) - 1)  # last not persisted
        if len(widths) != expected or any(width <= 0 for width in widths):
            return None
        return widths

    def _parse_keyed_widths(self, text: str) -> dict[str, int] | None:
        """Parse "key:width" pairs; None when any pair is malformed."""
        widths: dict[str, int] = {}
        for part in text.split(","):
            part = part.strip()
            if not part:
                continue
            key, sep, value = part.partition(":")
            if not sep or key not in self._column_keys:
                return None
            try:
                width = int(value.strip())
            except ValueError:
                return None
            if width <= 0:
                return None
            widths[key] = width
        return widths or None

    def _switch_and_apply(self, widths: list[int] | dict[str, int]) -> None:
        """Switch to interactive mode, apply widths, lay out — without a save.

        Keyed widths apply to their column's logical index (a hidden column
        keeps the width for when it is shown); a positional list aligns with
        the visible columns in visual order, a shorter list leaving the last
        visible column to the layout.
        """
        self._applying = True
        try:
            self._header.setSectionResizeMode(QHeaderView.Interactive)
            if isinstance(widths, dict):
                for key, width in widths.items():
                    self._header.resizeSection(self._column_keys.index(key), width)
            else:
                for column, width in zip(self._visible_columns(), widths):
                    self._header.resizeSection(column, width)
        finally:
            self._applying = False
        self._relayout()

    # -- content-based minimum widths -----------------------------------

    def _invalidate_minimums(self, *args: object) -> None:
        """Drop the cached minimums and schedule a layout pass."""
        self._minimums = None
        self._schedule_layout()

    def _minimum(self, column: int) -> int:
        """The content-based minimum width of a column, computed lazily."""
        if self._minimums is None:
            self._minimums = self._compute_minimums()
        return self._minimums[column]

    def _compute_minimums(self) -> list[int]:
        """Minimum widths from the translated header labels and cell texts."""
        metrics = self.table.fontMetrics()
        minimums = []
        for column in range(self._header.count()):
            label = self._header.model().headerData(
                column, Qt.Orientation.Horizontal
            )
            width = metrics.horizontalAdvance(str(label)) if label else 0
            for cell_width in self._cell_widths(column, metrics):
                width = max(width, cell_width)
            minimums.append(width + self.CELL_PADDING)
        return minimums

    def _cell_widths(self, column: int, metrics) -> list[int]:
        """Pixel widths of all cell texts of a column (table rows or tree items).

        Tree items in column 0 additionally need room for their indentation
        and the disclosure triangle, so their depth is added.
        """
        if isinstance(self.table, QTreeWidget):
            widths = []
            iterator = QTreeWidgetItemIterator(self.table)
            while iterator.value() is not None:
                item = iterator.value()
                width = metrics.horizontalAdvance(item.text(column))
                if column == 0:
                    depth = 0
                    parent = item.parent()
                    while parent is not None:
                        depth += 1
                        parent = parent.parent()
                    width += self.table.indentation() * (depth + 1)
                widths.append(width)
                iterator += 1
            return widths
        return [
            metrics.horizontalAdvance(item.text())
            for row in range(self.table.rowCount())
            if (item := self.table.item(row, column)) is not None
        ]

    # -- automatic layout: the last column absorbs or yields space ------

    def _relayout(self) -> None:
        """Set the last visible column to absorb or yield space, never below its minimum.

        target = max(content minimum, header width - right strip - sum of
        the other visible columns): extra space fills the last visible
        column, widening another column shrinks it down to its minimum, and
        beyond that the columns overflow past the window edge (the table's
        horizontal scrollbar appears).
        """
        visible = self._visible_columns()
        if not visible:
            return
        last = visible[-1]
        fixed = sum(self._header.sectionSize(c) for c in visible[:-1])
        target = max(
            self._minimum(last),
            self._header.width() - self._right_strip - fixed,
        )
        if self._header.sectionSize(last) != target:
            self._applying = True
            try:
                self._header.resizeSection(last, target)
            finally:
                self._applying = False

    def _schedule_layout(self) -> None:
        """(Re)start the debounced layout pass; the child timer dies with the table."""
        self._layout_timer.start(0)

    def _run_scheduled_layout(self) -> None:
        """Capture the stretch sizes on the first header resize, else re-lay out.

        Model changes only ever schedule a re-layout: a table that has never
        been laid out keeps its stretch mode until its first real resize.
        """
        if not self._captured:
            if not self._capture_requested:
                return
            self._capture_requested = False
            self._captured = True
            self._switch_and_apply(self._capture_widths())
        else:
            self._relayout()

    def _capture_widths(self) -> list[int] | dict[str, int]:
        """The current visible column widths, clamped at the content minimums."""
        visible = self._visible_columns()
        if self._column_keys is not None:
            return {
                self._column_keys[column]: max(
                    self._header.sectionSize(column), self._minimum(column)
                )
                for column in visible
            }
        return [
            max(self._header.sectionSize(column), self._minimum(column))
            for column in visible
        ]

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        """Request the initial capture and a layout pass on header resizes.

        Only header resizes (first show, window resizes, scrollbar changes)
        may trigger the capture of the stretch sizes; later passes just re-run
        the automatic layout. Returns False so events proceed normally.
        """
        if event.type() == QEvent.Type.Resize:
            self._capture_requested = True
            self._schedule_layout()
        return False

    # -- user drags -------------------------------------------------------

    def _on_section_resized(self, column: int, old_size: int, new_size: int) -> None:
        """Clamp at the content minimum, re-lay out, and persist the widths.

        Only interactive-mode resizes of visible, non-last columns are user
        drags: the last visible column is an output of the layout pass,
        hidden columns cannot be dragged, and stretch-mode layout passes
        (before the capture) are not user input.
        """
        if self._applying:
            return
        visible = self._visible_columns()
        if column not in visible or column == visible[-1]:
            return
        if self._header.sectionResizeMode(column) != QHeaderView.Interactive:
            return
        minimum = self._minimum(column)
        if new_size < minimum:
            self._applying = True
            try:
                self._header.resizeSection(column, minimum)
            finally:
                self._applying = False
        self._relayout()
        self._save()

    def _save(self) -> None:
        """Write the visible non-last column widths to the settings.

        The last column in visual order is layout-controlled and not
        persisted. With ``column_keys`` the widths are stored by column
        identity as "key:width" pairs.
        """
        visible = self._visible_columns()
        if self._column_keys is not None:
            pairs = [
                f"{self._column_keys[column]}:{self._header.sectionSize(column)}"
                for column in visible[:-1]
            ]
            self.settings.setValue(self._settings_key(), ",".join(pairs))
            return
        widths = [self._header.sectionSize(column) for column in visible[:-1]]
        self.settings.setValue(self._settings_key(), widths)


class ColumnConfig(QObject):
    """Configurable column visibility and order for one table or tree.

    Generalizes the overview's column machinery for reuse on any
    ``QTableWidget``/``QTreeWidget`` with a registry of
    ``(key, header msgid, locked)`` columns. The visible keys persist
    under ``columns/<key>Visible``, the visual order of all keys under
    ``columns/<key>Order``; the column widths live in a ``ColumnWidths``
    under ``columns/<key>``, persisted by column identity. A gear button
    at the header's right end opens the ``ColumnsDialog``; dragging header
    sections reorders the columns, with the locked column (e.g. Name)
    always kept first. Hiding the sorted column clears the passed
    ``sort`` (a ``TableSort``/``TreeSort``). ``on_change`` runs after a
    dialog application so the owning screen can rebuild its rows.
    """

    def __init__(
        self,
        table: QTableWidget | QTreeWidget,
        settings: QSettings,
        key: str,
        columns: list[tuple[str, str, bool]],
        sort: TableSort | TreeSort | None = None,
        default_visible: tuple[str, ...] | None = None,
        on_change: Callable[[], None] | None = None,
    ) -> None:
        super().__init__(table)
        self.table = table
        self.settings = settings
        self.key = key
        self.columns = columns
        self.sort = sort
        self._on_change = on_change
        self._default_visible = tuple(
            default_visible or [column_key for column_key, _label, _locked in columns]
        )
        self._index = {
            column_key: index
            for index, (column_key, _label, _locked) in enumerate(columns)
        }
        self._locked_key = next(
            (column_key for column_key, _label, locked in columns if locked), None
        )
        self._moving_locked = False
        self._applying = False
        header = self._header()
        header.setSectionsMovable(True)
        # order and visibility before ColumnWidths validates the saved widths
        self._apply_column_order()
        self._apply_column_visibility()
        self.column_widths = ColumnWidths(
            table,
            settings,
            key,
            right_strip=COLUMNS_BUTTON_STRIP,
            column_keys=[column_key for column_key, _label, _locked in columns],
        )
        header.sectionMoved.connect(self._on_section_moved)
        self.button = QToolButton(table)
        self.button.setIcon(make_glyph_icon("⚙", 16))
        self.button.clicked.connect(self.open_dialog)
        table.installEventFilter(self)
        self._place_button()

    def _header(self) -> QHeaderView:
        """The header view of the table or tree."""
        if isinstance(self.table, QTreeWidget):
            return self.table.header()
        return self.table.horizontalHeader()

    def _visible_setting_key(self) -> str:
        """The QSettings key of the configured visible column keys."""
        return f"columns/{self.key}Visible"

    def _order_setting_key(self) -> str:
        """The QSettings key of the configured column order (visual, all keys)."""
        return f"columns/{self.key}Order"

    def _setting_parts(self, raw: object) -> list[str]:
        """Normalize a QSettings value to a list of strings."""
        if isinstance(raw, (list, tuple)):
            return [str(part) for part in raw]
        return str(raw).split(",")

    def visible_keys(self) -> list[str]:
        """The configured visible column keys; the locked key is always included.

        Unknown keys are dropped; an absent or unusable setting falls back
        to the default column set.
        """
        raw = self.settings.value(self._visible_setting_key())
        if raw is None:
            return list(self._default_visible)
        parts = self._setting_parts(raw)
        keys = [
            column_key
            for column_key, _label, _locked in self.columns
            if column_key in parts
        ]
        if self._locked_key is not None and self._locked_key not in keys:
            keys.insert(0, self._locked_key)
        return keys or list(self._default_visible)

    def order_keys(self) -> list[str]:
        """The persisted column order: known keys, deduplicated, locked first.

        Missing keys append in registry order; an absent setting yields the
        registry order.
        """
        known = [column_key for column_key, _label, _locked in self.columns]
        raw = self.settings.value(self._order_setting_key())
        if raw is None:
            return known
        keys: list[str] = []
        for part in self._setting_parts(raw):
            column_key = part.strip()
            if column_key in known and column_key not in keys:
                keys.append(column_key)
        keys += [column_key for column_key in known if column_key not in keys]
        if self._locked_key is not None:
            keys.remove(self._locked_key)
            keys.insert(0, self._locked_key)
        return keys

    def _apply_column_order(self) -> None:
        """Move the header sections into the persisted visual order.

        Sections are placed left to right; already-placed sections are not
        disturbed. Runs at construction before the ``sectionMoved`` listener
        is connected.
        """
        header = self._header()
        for visual, column_key in enumerate(self.order_keys()):
            logical = self._index[column_key]
            header.moveSection(header.visualIndex(logical), visual)

    def _apply_column_visibility(self) -> None:
        """Show/hide the header sections per the configured visible columns.

        Runs inside the ``ColumnWidths`` update pause when it exists, so
        the transient section resize signals of ``setSectionHidden`` are
        never treated as user drags. Hiding the sorted column resets the
        sorting to the manual order.
        """
        visible = set(self.visible_keys())
        header = self._header()
        widths = getattr(self, "column_widths", None)
        if widths is not None:
            widths.begin_update()
        try:
            for index, (column_key, _label, _locked) in enumerate(self.columns):
                header.setSectionHidden(index, column_key not in visible)
        finally:
            if widths is not None:
                widths.end_update()
        if (
            self.sort is not None
            and self.sort.column is not None
            and header.isSectionHidden(self.sort.column)
        ):
            self.sort.clear()  # a hidden sort column resets to manual order

    def _save_column_order(self) -> None:
        """Persist the visual order of all columns, including hidden ones."""
        header = self._header()
        logicals = sorted(
            range(header.count()), key=lambda column: header.visualIndex(column)
        )
        keys = [self.columns[column][0] for column in logicals]
        self.settings.setValue(self._order_setting_key(), ",".join(keys))

    def _on_section_moved(
        self, logical: int, old_visual: int, new_visual: int
    ) -> None:
        """Keep the locked column first, persist the order, re-lay out widths.

        When the locked column is not first (dragged away, or another column
        dragged to the front), it is moved back to visual position 0; the
        ``_moving_locked`` guard ignores the nested ``sectionMoved`` emission
        of that correction move, and ``_applying`` ignores the programmatic
        moves of a dialog application.
        """
        if self._moving_locked or self._applying:
            return
        header = self._header()
        if self._locked_key is not None:
            locked = self._index[self._locked_key]
            if header.visualIndex(locked) != 0:
                self._moving_locked = True
                try:
                    header.moveSection(header.visualIndex(locked), 0)
                finally:
                    self._moving_locked = False
        self._save_column_order()
        self.column_widths.refresh_layout()

    def open_dialog(self) -> None:
        """Open the column dialog, persist visibility and order, and apply both."""
        dialog = ColumnsDialog(
            self.columns,
            self.visible_keys(),
            self.order_keys(),
            self.table,
        )
        if dialog.exec() != QDialog.Accepted:
            return
        self.settings.setValue(
            self._visible_setting_key(), ",".join(dialog.visible_keys())
        )
        self.settings.setValue(
            self._order_setting_key(), ",".join(dialog.ordered_keys())
        )
        self._apply_column_configuration()

    def _apply_column_configuration(self) -> None:
        """Apply the persisted order and visibility after a dialog change.

        The ``_applying`` guard keeps the programmatic section moves from
        triggering the ``sectionMoved`` handler (which would re-save
        intermediate orders); the layout is refreshed once at the end.
        """
        self._applying = True
        try:
            self._apply_column_order()
            self._apply_column_visibility()
        finally:
            self._applying = False
        self.column_widths.refresh_layout()
        if self._on_change is not None:
            self._on_change()

    def _place_button(self) -> None:
        """Keep the columns button at the right end of the header row."""
        self.button.setFixedSize(
            COLUMNS_BUTTON_STRIP - 2, max(18, self._header().height())
        )
        self.button.move(self.table.width() - self.button.width() - 2, 0)

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        """Reposition the columns button when the table is resized."""
        if watched is self.table and event.type() == QEvent.Type.Resize:
            self._place_button()
        return super().eventFilter(watched, event)

    def retranslate(self) -> None:
        """Re-apply the active language to the button tooltip."""
        self.button.setToolTip(tr("Configure columns"))


def make_glyph_icon(glyph: str, size: int = 32) -> QIcon:
    """Icon rendering a single Unicode glyph into a pixmap.

    Used for the Undo/Redo buttons: QStyle has no undo/redo standard icons
    and icon themes do not always provide them, so the usual curved-arrow
    symbols are rendered directly — identical on every platform and
    independent of the desktop icon theme.
    """
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    font = painter.font()
    font.setPixelSize(round(size * 0.85))
    painter.setFont(font)
    painter.drawText(pixmap.rect(), Qt.AlignmentFlag.AlignCenter, glyph)
    painter.end()
    return QIcon(pixmap)


def make_pages_icon(with_plus: bool = False, size: int = 32) -> QIcon:
    """Icon of two overlapping pages; ``with_plus`` adds a plus badge.

    Used for the Copy button (two pages) and the Duplicate button (two
    pages with a plus badge). QStyle has no copy/duplicate standard icons
    and the candidate Unicode glyphs do not render on every platform, so
    the shapes are drawn directly — identical everywhere, the same
    rationale as ``make_glyph_icon``.
    """
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setBrush(Qt.GlobalColor.white)
    margin = size // 8
    offset = size // 4
    page_width = size - 2 * margin - offset
    page_height = size - 2 * margin - offset
    painter.drawRect(margin + offset, margin, page_width, page_height)  # back page
    painter.drawRect(margin, margin + offset, page_width, page_height)  # front page
    if with_plus:
        badge = size // 2
        left = size - badge - margin // 2
        top = size - badge - margin // 2
        painter.drawRect(left, top, badge, badge)
        center_x = left + badge // 2
        center_y = top + badge // 2
        painter.drawLine(center_x - badge // 4, center_y, center_x + badge // 4, center_y)
        painter.drawLine(center_x, center_y - badge // 4, center_x, center_y + badge // 4)
    painter.end()
    return QIcon(pixmap)


def make_clipboard_icon(size: int = 32) -> QIcon:
    """Icon of a clipboard with two text lines, used for the Paste button.

    Drawn with QPainter like ``make_pages_icon``: no standard icon and no
    reliably rendering Unicode glyph exists for a clipboard.
    """
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setBrush(Qt.GlobalColor.white)
    margin = size // 8
    body = QRectF(margin, margin + size // 8, size - 2 * margin, size - 2 * margin - size // 8)
    painter.drawRoundedRect(body, 4, 4)
    clamp = QRectF(size / 2 - size / 8, margin, size / 4, size // 6)
    painter.drawRect(clamp)
    line_left = margin + size // 8
    line_right = size - margin - size // 8
    for row in (size // 2, size // 2 + size // 6):
        painter.drawLine(line_left, row, line_right, row)
    painter.end()
    return QIcon(pixmap)


def make_line_edit(hint: str, width: int | None = None) -> QLineEdit:
    """Single-line text input with a placeholder."""
    field = QLineEdit()
    field.setPlaceholderText(hint)
    if width is not None:
        field.setFixedWidth(width)
    return field


def make_combo(width: int = 170) -> QComboBox:
    """Dropdown picker; items carry their model id as user data."""
    combo = QComboBox()
    combo.setFixedWidth(width)
    return combo


DESCRIPTION_HEIGHT_SETTING_KEY = "projectPanel/descriptionHeight"
"""QSettings key of the persisted description pane height (panel UI state)."""

DEFAULT_DESCRIPTION_HEIGHT = 320
"""Description field height when the user never adjusted it."""

PANEL_WIDTH_SETTING_KEY = "projectPanel/width"
"""QSettings key of the persisted detail panel width (panel UI state)."""

DEFAULT_PANEL_WIDTH = 320
"""Detail panel width when the user never adjusted it."""

PANEL_MINIMUM_WIDTH = 240
"""Minimum detail panel width (the qt-ui-design skill's minimum layout width)."""

SPLITTER_HANDLE_WIDTH = 6
"""Explicit splitter handle width so the drag targets are easy to hit."""

FOLDER_DESCRIPTION_HEIGHT_SETTING_KEY = "folderPanel/descriptionHeight"
"""QSettings key of the persisted folder description field height."""

DEFAULT_FOLDER_DESCRIPTION_HEIGHT = 240
"""Folder description field height when the user never adjusted it."""


class DescriptionField(QWidget):
    """Short-description field whose height the user drags at the bottom edge.

    The multi-line edit sits in a vertical splitter with an empty buffer
    pane below it, so the handle at the field's bottom edge resizes the
    field gradually in both directions and no pane can collapse. An
    adjusted height is persisted under ``settings_key`` and restored —
    deferred via a zero timer after the field is shown, because ``setSizes``
    only scales proportionally before the splitter has its real geometry.
    """

    def __init__(
        self,
        settings: QSettings,
        settings_key: str,
        default_height: int,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.settings = settings
        self.settings_key = settings_key
        self._pending_height = self._saved_height() or default_height

        self.label = QLabel()
        self.label.setWordWrap(True)  # longer translations wrap, not clip
        self.edit = QPlainTextEdit()

        pane = QWidget()
        pane_layout = QVBoxLayout(pane)
        pane_layout.setContentsMargins(0, 0, 0, 0)
        pane_layout.addWidget(self.label)
        pane_layout.addWidget(self.edit)

        self.splitter = QSplitter(Qt.Orientation.Vertical)
        self.splitter.addWidget(pane)
        self.splitter.addWidget(QWidget())  # buffer absorbing leftover space
        self.splitter.setStretchFactor(0, 0)
        self.splitter.setStretchFactor(1, 1)
        self.splitter.setChildrenCollapsible(False)
        self.splitter.setHandleWidth(SPLITTER_HANDLE_WIDTH)
        self.splitter.splitterMoved.connect(self._on_splitter_moved)
        self._height_timer = QTimer(self)
        self._height_timer.setSingleShot(True)
        self._height_timer.timeout.connect(self._apply_pending_height)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.splitter)

    def _saved_height(self) -> int | None:
        """The persisted field height, or None when absent or invalid."""
        raw = self.settings.value(self.settings_key)
        if raw is None:
            return None
        try:
            height = int(str(raw))
        except ValueError:
            return None
        return height if height > 0 else None

    def _on_splitter_moved(self, pos: int, index: int) -> None:
        """Persist the field height when the user drags the handle."""
        height = self.splitter.widget(0).height()
        if height > 0:
            self.settings.setValue(self.settings_key, height)

    def showEvent(self, event) -> None:
        """Defer the saved-height restore until the layout has settled."""
        super().showEvent(event)
        if self._pending_height is not None:
            self._height_timer.start(0)

    def _apply_pending_height(self) -> None:
        """Apply the pending (saved or default) height once the layout settled.

        Does nothing while the field is not visible; a later show event
        retries.
        """
        if self._pending_height is None or not self.isVisible():
            return
        height = self._pending_height
        self._pending_height = None
        total = self.splitter.height() - self.splitter.handleWidth()
        self.splitter.setSizes([height, max(0, total - height)])
