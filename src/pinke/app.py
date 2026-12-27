"""PySide6 (Qt) user interface for pinke.

The window follows MVC: models in ``pinke.models``/``pinke.cbs``, shared rules
in ``pinke.validation``, controller in ``pinke.storage``, and this module holds
the Qt views. The main window has a native menu bar (File/CBS/Help), one icon
toolbar rebuilt for the active tab, and a tab widget as the central workspace:
a permanent project overview tab plus one closable tab per open project or CBS
template. The project overview is a ``QTreeWidget`` grouping projects in
folders; the other tables are ``QTableWidget`` with whole-row selection and
stretched columns. Toolbar actions act on the selected row. Projects,
folders, and line items are created and edited in detail panels next to
their tables; the modal dialogs (currencies, columns, preferences) live in
``pinke.dialogs``.
"""
from __future__ import annotations

import os
import sys
from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import (
    QEvent,
    QLocale,
    QObject,
    QRectF,
    QSettings,
    Qt,
    QTimer,
    Signal,
)
from PySide6.QtGui import (
    QAction,
    QActionGroup,
    QIcon,
    QKeySequence,
    QPainter,
    QPen,
    QPixmap,
)
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QComboBox,
    QDialog,
    QFormLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSplitter,
    QStyle,
    QTabBar,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QToolButton,
    QTreeWidget,
    QTreeWidgetItem,
    QTreeWidgetItemIterator,
    QVBoxLayout,
    QWidget,
)

from pinke.cbs import (
    INDENT,
    CostNode,
    cost_tree,
    entry_depths,
    leaf_entry_codes,
    localized_entry_label,
    localized_entry_title,
)
from pinke.dialogs import ColumnsDialog, PreferencesDialog
from pinke.i18n import (
    LANGUAGE_SETTING_KEY,
    SYSTEM,
    current_language,
    language_choices,
    resolve_language,
    set_language,
    tr,
    trf,
)
from pinke.models import Currency, Folder, LineItem, Project, format_amount, line_total
from pinke.uistyle import apply_title_role, make_error_label
from pinke.storage import DatabaseState, Storage
from pinke.undo import (
    DEFAULT_MAX_UNDO_STEPS,
    UNDO_STEPS_SETTING_KEY,
    UndoableStorage,
    UndoStack,
)
from pinke.validation import ValidationError, parse_number

DB_FILENAME = "pinke.db"
TOP_LEVEL_LABEL = "top level"
DEFAULT_WINDOW_WIDTH = 1280
DEFAULT_WINDOW_HEIGHT = 800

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


def _default_data_dir() -> str:
    """Per-user application data directory (QStandardPaths when a QCoreApplication exists)."""
    from PySide6.QtCore import QCoreApplication, QStandardPaths

    if QCoreApplication.instance() is not None:
        location = QStandardPaths.writableLocation(QStandardPaths.AppDataLocation)
        if location:
            return location
    return str(Path.home() / ".local" / "share" / "pinke")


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


def _folder_picker_entries(folders: list[Folder]) -> list[tuple[Folder, int]]:
    """Folders in hierarchical order (parents first, siblings by name) with depths.

    The project panel's folder picker lists the folders this way, indented
    by depth, so the hierarchy is visible without opening the overview tree.
    """
    children: dict[int | None, list[Folder]] = {}
    for folder in folders:
        children.setdefault(folder.parent_id, []).append(folder)
    for siblings in children.values():
        siblings.sort(key=lambda folder: (folder.name, folder.id or 0))
    entries: list[tuple[Folder, int]] = []

    def walk(parent_id: int | None, depth: int) -> None:
        for folder in children.get(parent_id, []):
            entries.append((folder, depth))
            walk(folder.id, depth + 1)

    walk(None, 0)
    return entries


class ProjectEditorPanel(QWidget):
    """Editable detail panel right of the project tree: all data + actions.

    Two modes: editing an existing project (``show_project``) and creating a
    new one (``show_new``). The panel is pure presentation and user input;
    the owning ``ProjectListScreen`` reads ``field_values()`` and calls the
    storage. A folder picker below the name field chooses the containing
    folder (top level when none is picked), complementing drag'n'drop; the
    screen reads ``selected_folder_id()`` on Save. The short description is a
    ``DescriptionField`` whose height
    the user drags at the field's bottom edge; an adjusted height is
    persisted in QSettings and restored on the next start. All texts go
    through ``tr()`` and follow the active language.
    """

    shown = Signal()
    """Emitted from showEvent; the screen uses it to restore the panel width."""

    def __init__(
        self, storage: Storage, settings: QSettings, parent: QWidget | None = None
    ) -> None:
        super().__init__(parent)
        self.storage = storage
        self.settings = settings
        self.creating = True
        """True in create mode, False when editing an existing project."""
        self.project_id: int | None = None
        """The edited project's id in edit mode, None in create mode."""
        self.folder_id: int | None = None
        """The target folder in create mode (None = top level)."""

        # Created first so the default tab order (creation order) matches the
        # visual order: the close symbol sits topmost in the panel.
        self.close_button = QToolButton()
        self.close_button.setText("×")
        self.close_button.setAutoRaise(True)
        self.close_button.setMinimumSize(24, 24)  # WCAG 2.5.8 minimum target

        self.name_label = QLabel()
        self.folder_label = QLabel()
        self.template_label = QLabel()
        self.currency_label = QLabel()
        self.sponsor_label = QLabel()
        self.manager_label = QLabel()
        self.location_label = QLabel()
        for label in (
            self.name_label,
            self.folder_label,
            self.template_label,
            self.currency_label,
            self.sponsor_label,
            self.manager_label,
            self.location_label,
        ):
            label.setWordWrap(True)  # longer translations wrap, not clip
        self.name_input = QLineEdit()
        self.folder_combo = QComboBox()
        self.template_combo = QComboBox()
        self.currency_combo = QComboBox()
        self.sponsor_input = QLineEdit()
        self.manager_input = QLineEdit()
        self.location_input = QLineEdit()
        self.error_label = make_error_label()

        self.save_button = QPushButton()
        self.delete_button = QPushButton()
        buttons = QHBoxLayout()
        buttons.addWidget(self.save_button)
        buttons.addWidget(self.delete_button)
        buttons.addStretch(1)

        form_widget = QWidget()
        form = QFormLayout(form_widget)
        form.addRow(self.name_label, self.name_input)
        form.addRow(self.folder_label, self.folder_combo)
        form.addRow(self.template_label, self.template_combo)
        form.addRow(self.currency_label, self.currency_combo)
        form.addRow(self.sponsor_label, self.sponsor_input)
        form.addRow(self.manager_label, self.manager_input)
        form.addRow(self.location_label, self.location_input)

        self.description = DescriptionField(
            settings, DESCRIPTION_HEIGHT_SETTING_KEY, DEFAULT_DESCRIPTION_HEIGHT, self
        )
        # aliases kept for call sites and tests
        self.description_label = self.description.label
        self.description_edit = self.description.edit
        self.splitter = self.description.splitter

        layout = QVBoxLayout(self)
        layout.addWidget(self.close_button, 0, Qt.AlignmentFlag.AlignRight)
        layout.addWidget(form_widget)
        layout.addWidget(self.description, 1)
        layout.addWidget(self.error_label)
        layout.addLayout(buttons)

        self._load_templates()
        self._load_currencies()
        self._load_folders()
        self.retranslate()

    def retranslate(self) -> None:
        """Re-apply the active language to all texts of the panel."""
        self.name_label.setText(tr("Name"))
        self.folder_label.setText(tr("Folder"))
        self.template_label.setText(tr("CBS template"))
        self.currency_label.setText(tr("Currency"))
        self.sponsor_label.setText(tr("Sponsor"))
        self.manager_label.setText(tr("Project manager"))
        self.location_label.setText(tr("Location"))
        self.description_label.setText(tr("Short description"))
        self.name_input.setPlaceholderText(tr("Project name"))
        self.save_button.setText(tr("Save"))
        self.delete_button.setText(tr("Delete"))
        self.close_button.setToolTip(tr("Close"))
        if self.folder_combo.count():
            self.folder_combo.setItemText(0, tr(TOP_LEVEL_LABEL))

    def _load_templates(self) -> None:
        """Fill the template picker; the built-in template is the default."""
        templates = sorted(
            self.storage.list_templates(),
            key=lambda t: (not t.is_builtin, t.name, t.id or 0),
        )
        self.template_combo.clear()
        for template in templates:
            self.template_combo.addItem(template.name, userData=template.id)
        if self.template_combo.count():
            self.template_combo.setCurrentIndex(0)

    def selected_template_id(self) -> int | None:
        """The id of the picked template, or None when the picker is empty."""
        data = self.template_combo.currentData()
        return int(data) if data is not None else None

    def _load_currencies(self) -> None:
        """Fill the currency picker from the configured currencies."""
        self.currency_combo.clear()
        for currency in self.storage.list_currencies():
            label = currency.code
            if currency.symbol:
                label = f"{currency.code} ({currency.symbol})"
            self.currency_combo.addItem(label, userData=currency.code)

    def selected_currency_code(self) -> str | None:
        """The code of the picked currency, or None when the picker is empty."""
        data = self.currency_combo.currentData()
        return str(data) if data is not None else None

    def _load_folders(self) -> None:
        """Fill the folder picker: top level first, then folders by hierarchy."""
        self.folder_combo.clear()
        self.folder_combo.addItem(tr(TOP_LEVEL_LABEL), userData=None)
        for folder, depth in _folder_picker_entries(self.storage.list_folders()):
            self.folder_combo.addItem(
                INDENT * depth + folder.name, userData=folder.id
            )

    def _select_folder(self, folder_id: int | None) -> None:
        """Preselect a folder in the picker; None selects the top-level entry."""
        for index in range(self.folder_combo.count()):
            if self.folder_combo.itemData(index) == folder_id:
                self.folder_combo.setCurrentIndex(index)
                return
        self.folder_combo.setCurrentIndex(0)

    def selected_folder_id(self) -> int | None:
        """The id of the picked folder, or None for the top-level entry."""
        data = self.folder_combo.currentData()
        return int(data) if data is not None else None

    def show_new(self, folder_id: int | None = None) -> None:
        """Switch to create mode: empty fields, built-in template, no Delete.

        ``folder_id`` is the target folder of the new project (None = top
        level); the folder picker preselects it and the owning screen reads
        ``selected_folder_id()`` on Save.
        """
        self.creating = True
        self.project_id = None
        self.folder_id = folder_id
        for field in (
            self.name_input,
            self.sponsor_input,
            self.manager_input,
            self.location_input,
            self.description_edit,
        ):
            field.clear()
        self._load_templates()
        self._load_currencies()
        self._load_folders()
        self._select_folder(folder_id)
        default = self.storage.default_currency_code()
        index = self.currency_combo.findData(default)
        if index >= 0:
            self.currency_combo.setCurrentIndex(index)
        self.delete_button.setVisible(False)
        self.set_error("")

    def show_project(self, project: Project) -> None:
        """Switch to edit mode and fill the fields with the project's data."""
        self.creating = False
        self.project_id = project.id
        self.folder_id = project.folder_id
        self.name_input.setText(project.name)
        self.sponsor_input.setText(project.sponsor)
        self.manager_input.setText(project.project_manager)
        self.location_input.setText(project.location)
        self.description_edit.setPlainText(project.description)
        self._load_templates()
        index = self.template_combo.findData(project.cbs_template_id)
        if index >= 0:
            self.template_combo.setCurrentIndex(index)
        self._load_currencies()
        index = self.currency_combo.findData(project.currency_code)
        if index >= 0:
            self.currency_combo.setCurrentIndex(index)
        self._load_folders()
        self._select_folder(project.folder_id)
        self.delete_button.setVisible(True)
        self.set_error("")

    def field_values(self) -> dict[str, object]:
        """The current field values, matching the storage method signatures."""
        return {
            "name": self.name_input.text(),
            "cbs_template_id": self.selected_template_id(),
            "sponsor": self.sponsor_input.text(),
            "project_manager": self.manager_input.text(),
            "location": self.location_input.text(),
            "description": self.description_edit.toPlainText(),
            "currency_code": self.selected_currency_code(),
        }

    def set_error(self, text: str) -> None:
        """Show a validation message in the panel's error label."""
        self.error_label.setText(text)

    def showEvent(self, event) -> None:
        """Emit ``shown`` so the screen can restore the panel width."""
        super().showEvent(event)
        self.shown.emit()


class FolderEditorPanel(QWidget):
    """Editable detail panel for a folder: name, short description, actions.

    Analogous to ``ProjectEditorPanel``: pure presentation and user input;
    the owning ``ProjectListScreen`` reads ``field_values()`` and calls the
    storage. Two modes: creating a folder inside a target parent
    (``show_new``) and editing an existing folder (``show_folder``). The
    short description is a ``DescriptionField`` whose height the user drags
    at the field's bottom edge; an adjusted height is persisted under
    ``folderPanel/descriptionHeight``. All texts go through ``tr()`` and
    follow the active language.
    """

    shown = Signal()
    """Emitted from showEvent; the screen uses it to restore the panel width."""

    def __init__(
        self, storage: Storage, settings: QSettings, parent: QWidget | None = None
    ) -> None:
        super().__init__(parent)
        self.storage = storage
        self.settings = settings
        self.creating = True
        """True in create mode, False when editing an existing folder."""
        self.folder_id: int | None = None
        """The edited folder's id in edit mode, None in create mode."""
        self.parent_id: int | None = None
        """The target parent folder in create mode (None = top level)."""

        # Created first so the default tab order (creation order) matches the
        # visual order: the close symbol sits topmost in the panel.
        self.close_button = QToolButton()
        self.close_button.setText("×")
        self.close_button.setAutoRaise(True)
        self.close_button.setMinimumSize(24, 24)  # WCAG 2.5.8 minimum target

        self.name_label = QLabel()
        self.name_label.setWordWrap(True)  # longer translations wrap, not clip
        self.name_input = QLineEdit()
        self.error_label = make_error_label()

        self.save_button = QPushButton()
        self.delete_button = QPushButton()
        buttons = QHBoxLayout()
        buttons.addWidget(self.save_button)
        buttons.addWidget(self.delete_button)
        buttons.addStretch(1)

        form_widget = QWidget()
        form = QFormLayout(form_widget)
        form.addRow(self.name_label, self.name_input)

        self.description = DescriptionField(
            settings,
            FOLDER_DESCRIPTION_HEIGHT_SETTING_KEY,
            DEFAULT_FOLDER_DESCRIPTION_HEIGHT,
            self,
        )
        # aliases kept for call sites and tests
        self.description_label = self.description.label
        self.description_edit = self.description.edit
        self.splitter = self.description.splitter

        layout = QVBoxLayout(self)
        layout.addWidget(self.close_button, 0, Qt.AlignmentFlag.AlignRight)
        layout.addWidget(form_widget)
        layout.addWidget(self.description, 1)
        layout.addWidget(self.error_label)
        layout.addLayout(buttons)

        self.retranslate()

    def retranslate(self) -> None:
        """Re-apply the active language to all texts of the panel."""
        self.name_label.setText(tr("Name"))
        self.description_label.setText(tr("Short description"))
        self.name_input.setPlaceholderText(tr("Folder name"))
        self.save_button.setText(tr("Save"))
        self.delete_button.setText(tr("Delete"))
        self.close_button.setToolTip(tr("Close"))

    def show_new(self, parent_id: int | None = None) -> None:
        """Switch to create mode: empty fields, no Delete button."""
        self.creating = True
        self.folder_id = None
        self.parent_id = parent_id
        self.name_input.clear()
        self.description_edit.clear()
        self.delete_button.setVisible(False)
        self.set_error("")

    def show_folder(self, folder: Folder) -> None:
        """Switch to edit mode and fill the fields with the folder's data."""
        self.creating = False
        self.folder_id = folder.id
        self.parent_id = folder.parent_id
        self.name_input.setText(folder.name)
        self.description_edit.setPlainText(folder.description)
        self.delete_button.setVisible(True)
        self.set_error("")

    def field_values(self) -> dict[str, object]:
        """The current field values, matching the storage method signatures."""
        return {
            "name": self.name_input.text(),
            "description": self.description_edit.toPlainText(),
        }

    def set_error(self, text: str) -> None:
        """Show a validation message in the panel's error label."""
        self.error_label.setText(text)

    def showEvent(self, event) -> None:
        """Emit ``shown`` so the screen can restore the panel width."""
        super().showEvent(event)
        self.shown.emit()


class LineItemEditorPanel(QWidget):
    """Editable detail panel for a line item: CBS code, details, quantity, price.

    Oriented at ``ProjectEditorPanel``: pure presentation and user input;
    the owning ``ProjectDetailScreen`` reads ``field_values()``, parses the
    numeric texts, and calls the storage. Two modes: creating a new line
    item (``show_new``) and editing an existing one (``show_item``). The
    CBS code picker lists the project template's entries with indented
    labels. All texts go through ``tr()`` and follow the active language.
    """

    shown = Signal()
    """Emitted from showEvent; the screen uses it to restore the panel width."""

    def __init__(self, storage: Storage, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.storage = storage
        self.project: Project | None = None
        """The bound project; combo entries retranslate while it is set."""
        self.creating = True
        """True in create mode, False when editing an existing line item."""
        self.item_id: int | None = None
        """The edited line item's id in edit mode, None in create mode."""

        # Created first so the default tab order (creation order) matches the
        # visual order: the close symbol sits topmost in the panel.
        self.close_button = QToolButton()
        self.close_button.setText("×")
        self.close_button.setAutoRaise(True)
        self.close_button.setMinimumSize(24, 24)  # WCAG 2.5.8 minimum target

        self.code_label = QLabel()
        self.details_label = QLabel()
        self.qty_label = QLabel()
        self.price_label = QLabel()
        for label in (
            self.code_label,
            self.details_label,
            self.qty_label,
            self.price_label,
        ):
            label.setWordWrap(True)  # longer translations wrap, not clip
        self.code_combo = QComboBox()
        self.details_input = QLineEdit()
        self.qty_input = QLineEdit()
        self.price_input = QLineEdit()
        self.error_label = make_error_label()

        self.save_button = QPushButton()
        self.delete_button = QPushButton()
        buttons = QHBoxLayout()
        buttons.addWidget(self.save_button)
        buttons.addWidget(self.delete_button)
        buttons.addStretch(1)

        form_widget = QWidget()
        form = QFormLayout(form_widget)
        form.addRow(self.code_label, self.code_combo)
        form.addRow(self.details_label, self.details_input)
        form.addRow(self.qty_label, self.qty_input)
        form.addRow(self.price_label, self.price_input)

        layout = QVBoxLayout(self)
        layout.addWidget(self.close_button, 0, Qt.AlignmentFlag.AlignRight)
        layout.addWidget(form_widget)
        layout.addWidget(self.error_label)
        layout.addLayout(buttons)
        layout.addStretch(1)

        self.retranslate()

    def retranslate(self) -> None:
        """Re-apply the active language to all texts of the panel."""
        self.code_label.setText(tr("CBS code"))
        self.details_label.setText(tr("Details"))
        self.qty_label.setText(tr("Qty"))
        self.price_label.setText(tr("Unit price"))
        self.save_button.setText(tr("Save"))
        self.delete_button.setText(tr("Delete"))
        self.close_button.setToolTip(tr("Close"))
        if self.project is not None:
            # the combo entries are translated entry labels: refill them
            selected = self.selected_code()
            self._load_codes(self.project)
            self._select_code(selected)

    def _load_codes(self, project: Project) -> None:
        """Fill the CBS code picker with the template's lowest-level entries."""
        template = self.storage.get_template(project.cbs_template_id)
        entries = self.storage.entries_for_template(template.id) if template else []
        leaves = leaf_entry_codes(entries)
        depths = entry_depths(entries)
        self.code_combo.clear()
        for entry in entries:
            if entry.code not in leaves:
                continue
            self.code_combo.addItem(
                INDENT * depths.get(entry.id, 0)
                + localized_entry_label(template, entry),
                userData=entry.code,
            )
        if self.code_combo.count():
            self.code_combo.setCurrentIndex(0)

    def selected_code(self) -> str:
        """The CBS code of the picked entry, or "" when the picker is empty."""
        data = self.code_combo.currentData()
        return str(data) if data is not None else ""

    def _select_code(self, code: str) -> None:
        """Select a code in the picker, adding it as an extra entry if missing.

        A legacy code outside the lowest-level picker stays selected so
        saving without reassignment fails validation with the leaf-rule
        error and prompts the user to pick a lowest-level entry.
        """
        index = self.code_combo.findData(code)
        if index < 0:
            template = (
                self.storage.get_template(self.project.cbs_template_id)
                if self.project is not None
                else None
            )
            entries = (
                self.storage.entries_for_template(template.id) if template else []
            )
            entry = next((e for e in entries if e.code == code), None)
            label = (
                localized_entry_label(template, entry)
                if entry is not None
                else code
            )
            self.code_combo.addItem(label, userData=code)
            index = self.code_combo.count() - 1
        self.code_combo.setCurrentIndex(index)

    def show_new(self, project: Project) -> None:
        """Switch to create mode: empty fields, first CBS code, no Delete."""
        self.project = project
        self.creating = True
        self.item_id = None
        self.details_input.clear()
        self.qty_input.clear()
        self.price_input.clear()
        self._load_codes(project)
        self.delete_button.setVisible(False)
        self.set_error("")

    def show_item(self, project: Project, item: LineItem) -> None:
        """Switch to edit mode and fill the fields with the item's data.

        A legacy item whose code is not a lowest-level entry keeps that
        code as an extra picker entry, so it stays selected and saving
        without reassignment fails validation with the leaf-rule error.
        """
        self.project = project
        self.creating = False
        self.item_id = item.id
        self.details_input.setText(item.description)
        self.qty_input.setText(f"{item.quantity:g}")
        self.price_input.setText(format_amount(item.unit_price))
        self._load_codes(project)
        self._select_code(item.cbs_code)
        self.delete_button.setVisible(True)
        self.set_error("")

    def field_values(self) -> dict[str, object]:
        """The raw field texts plus the selected CBS code.

        The numeric texts are parsed by the owning screen (controller
        coordination), not here.
        """
        return {
            "description": self.details_input.text(),
            "quantity": self.qty_input.text(),
            "unit_price": self.price_input.text(),
            "cbs_code": self.selected_code(),
        }

    def set_error(self, text: str) -> None:
        """Show a validation message in the panel's error label."""
        self.error_label.setText(text)

    def showEvent(self, event) -> None:
        """Emit ``shown`` so the screen can restore the panel width."""
        super().showEvent(event)
        self.shown.emit()


class ProjectListScreen(QWidget):
    """Project overview tab: folders and projects as a tree, panels right.

    Clicking a row shows the editable detail panel (project or folder) right
    of the tree; the toolbar actions act on the selected row. A horizontal
    splitter lets the user drag the panel's left edge to adjust its width;
    an adjusted width is persisted and restored. Copy/Cut/Paste/Duplicate
    work on a session clipboard; folder contents expand and collapse.
    """

    def __init__(self, window: "MainWindow", **kwargs) -> None:
        super().__init__(**kwargs)
        self.window = window
        self.storage = window.storage
        self._rows: list[tuple[str, int]] = []  # visible (kind, id), display order
        self._items: dict[tuple[str, int], QTreeWidgetItem] = {}
        self._selected: tuple[str, int] | None = None
        self._collapsed: set[int] = set()  # folder ids the user collapsed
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
        self.tree.itemCollapsed.connect(self._on_item_collapsed)
        self.tree.itemExpanded.connect(self._on_item_expanded)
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
        self.panel_container.setMinimumWidth(PANEL_MINIMUM_WIDTH)
        self.panel_container.hide()
        self.panel.save_button.clicked.connect(self._save_panel)
        self.panel.delete_button.clicked.connect(self._delete_panel_project)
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
        self.splitter.splitterMoved.connect(self._on_panel_width_moved)
        self._panel_width_timer = QTimer(self)
        self._panel_width_timer.setSingleShot(True)
        self._panel_width_timer.timeout.connect(self._apply_pending_panel_width)
        self.panel.shown.connect(lambda: self._panel_width_timer.start(0))
        self.folder_panel.shown.connect(lambda: self._panel_width_timer.start(0))
        self._pending_panel_width = self._saved_panel_width() or DEFAULT_PANEL_WIDTH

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
                for column, value in enumerate(cells):
                    if isinstance(value, float):
                        text = format_amount(value, currency)
                    else:
                        text = str(value)
                    item.setText(column, text)
                    item.setTextAlignment(column, column_alignment(self.tree, column))
                item.setData(0, Qt.ItemDataRole.UserRole, (kind, obj.id))
                if parent_item is None:
                    self.tree.addTopLevelItem(item)
                else:
                    parent_item.addChild(item)
                self._items[(kind, obj.id)] = item
                if kind == "folder":
                    build(item, obj.id)
                    item.setExpanded(obj.id not in self._collapsed)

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
        self._rows = []

        def walk(item: QTreeWidgetItem) -> None:
            self._rows.append(item.data(0, Qt.ItemDataRole.UserRole))
            if item.isExpanded():
                for index in range(item.childCount()):
                    walk(item.child(index))

        for index in range(self.tree.topLevelItemCount()):
            walk(self.tree.topLevelItem(index))

    def _on_item_collapsed(self, item: QTreeWidgetItem) -> None:
        """Remember a collapsed folder so refreshes keep it collapsed."""
        if self._syncing:
            return
        kind, row_id = item.data(0, Qt.ItemDataRole.UserRole)
        if kind == "folder":
            self._collapsed.add(row_id)
            self._reindex_rows()

    def _on_item_expanded(self, item: QTreeWidgetItem) -> None:
        """Forget a re-expanded folder so refreshes keep it expanded."""
        if self._syncing:
            return
        kind, row_id = item.data(0, Qt.ItemDataRole.UserRole)
        if kind == "folder":
            self._collapsed.discard(row_id)
            self._reindex_rows()

    def expand_all(self) -> None:
        """Expand every folder in the tree."""
        self._collapsed.clear()
        self.tree.expandAll()
        self._reindex_rows()

    def collapse_all(self) -> None:
        """Collapse every folder in the tree."""
        self._collapsed = {
            row_id for (kind, row_id) in self._items if kind == "folder"
        }
        self.tree.collapseAll()
        self._reindex_rows()

    def showEvent(self, event) -> None:
        """Retry the pending panel-width restore when the screen is shown."""
        super().showEvent(event)
        if self._pending_panel_width is not None:
            self._panel_width_timer.start(0)

    def _saved_panel_width(self) -> int | None:
        """The persisted panel width, or None when absent or invalid."""
        raw = self.window.settings.value(PANEL_WIDTH_SETTING_KEY)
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
            self.window.settings.setValue(PANEL_WIDTH_SETTING_KEY, width)

    def _apply_pending_panel_width(self) -> None:
        """Apply the saved/default panel width once the layout has settled.

        Runs on a zero timer after a panel's show event: at show time the
        splitter may still carry stale geometry, and ``setSizes`` only scales
        proportionally before it has its real size. Does nothing while no
        panel is visible; a later show event retries. The splitter itself
        remembers the width across hide/show cycles, so the pending width
        clears after the first successful apply.
        """
        if self._pending_panel_width is None or not self.panel_container.isVisible():
            return
        width = self._pending_panel_width
        self._pending_panel_width = None
        total = self.splitter.width() - self.splitter.handleWidth()
        self.splitter.setSizes([max(0, total - width), width])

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
                self.panel_container.show()
        else:
            project = self.storage.get_project(row_id)
            if project is not None:
                self.folder_panel.hide()
                self.panel.show_project(project)
                self.panel.show()
                self.panel_container.show()

    def _close_panels(self) -> None:
        """Hide both detail panels and their container."""
        self.panel.hide()
        self.folder_panel.hide()
        self.panel_container.hide()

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
        """Create or update the project from the panel's fields.

        The folder picker decides the containing folder: a new project is
        created inside the picked folder; an edited project is moved into it
        (via ``move_project``, appended at the end) when the picked folder
        differs from its current one.
        """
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
            self._collapsed.discard(folder_id)  # reveal the saved project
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
            self._collapsed.discard(self.folder_panel.parent_id)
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
        answer = QMessageBox.question(
            self,
            tr("Delete project"),
            trf('Delete "{name}" and all its line items?', name=project.name),
            QMessageBox.Yes | QMessageBox.Cancel,
        )
        if answer != QMessageBox.Yes:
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
        answer = QMessageBox.question(
            self,
            tr("Delete folder"),
            trf(
                'Delete "{name}" and all its subfolders? '
                "The projects inside move to the parent folder.",
                name=folder.name,
            ),
            QMessageBox.Yes | QMessageBox.Cancel,
        )
        if answer != QMessageBox.Yes:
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
            self._collapsed.discard(target)  # reveal the pasted element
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
        return sorted(
            rows, key=lambda row: (row.position is None, row.position, row.name, row.id)
        )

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
            self._collapsed.discard(parent_id)  # reveal the moved item
        self.refresh()
        self._select_entry(kind, row_id)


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


class CbsManagerScreen(QWidget):
    """CBS overview tab: templates as a selectable table, actions in the toolbar.

    Double-clicking a template row opens its entry editor tab; the name input
    below the table is used for New and Rename.
    """

    def __init__(self, window: "MainWindow", **kwargs) -> None:
        super().__init__(**kwargs)
        self.window = window
        self.storage = window.storage
        self._selected_id: int | None = None
        self._template_ids: list[int] = []
        self._syncing = False  # True while the table is rebuilt programmatically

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
        rows, self._template_ids = self.sort.apply(
            rows, [template.id for template in templates]
        )
        self._syncing = True
        set_table_rows(self.templates_table, rows)
        self._syncing = False
        if self._selected_id not in self._template_ids:
            self._selected_id = None
        else:
            row = self._template_ids.index(self._selected_id)
            self._syncing = True
            self.templates_table.selectRow(row)
            self._syncing = False
            self.select_row(row)  # re-apply the selection side effects

    def _on_selection(self) -> None:
        if self._syncing:
            return
        selected = self.templates_table.selectedItems()
        if selected:
            self.select_row(selected[0].row())

    def _on_double_click(self, row: int, column: int) -> None:
        """Open the double-clicked template in its own editor tab."""
        if 0 <= row < len(self._template_ids):
            template = self.storage.get_template(self._template_ids[row])
            if template is not None:
                self.open_template(template)

    def select_row(self, row_index: int) -> None:
        """Select a template row by its index in the table."""
        if 0 <= row_index < len(self._template_ids):
            template = self.storage.get_template(self._template_ids[row_index])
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
    """Entry editor tab for one CBS template.

    The entries are a selectable table; the selected entry's details appear in
    the form below the list, and the toolbar actions (Add, Save, Up, Down, In,
    Out, Delete) apply to the selection.
    """

    title_changed = Signal(str)

    def __init__(self, window: "MainWindow", **kwargs) -> None:
        super().__init__(**kwargs)
        self.window = window
        self.storage = window.storage
        self.template = None
        self._selected_id: int | None = None
        self._entry_ids: list[int] = []
        self._syncing = False  # True while the table is rebuilt programmatically

        self.title_label = QLabel("")
        apply_title_role(self.title_label)
        self.entries_table = make_table(["Code", "Description"], sortable=False)
        self.column_widths = ColumnWidths(
            self.entries_table, window.settings, "cbs-entries"
        )
        self.entries_table.itemSelectionChanged.connect(self._on_selection)

        self.error_label = make_error_label()

        # detail form below the list: shows the selected entry (blank for a new one)
        self.code_input = make_line_edit("", 100)
        self.desc_input = make_line_edit("")
        self.parent_combo = make_combo(200)

        form = QHBoxLayout()
        form.addWidget(self.code_input)
        form.addWidget(self.desc_input)
        form.addWidget(self.parent_combo)

        layout = QVBoxLayout(self)
        layout.addWidget(self.title_label)
        layout.addWidget(self.entries_table)
        layout.addWidget(self.error_label)
        layout.addLayout(form)

        self.retranslate()

    def retranslate(self) -> None:
        """Re-apply the active language to all visible texts of this screen."""
        retranslate_table(self.entries_table)
        self.code_input.setPlaceholderText(tr("Code"))
        self.desc_input.setPlaceholderText(tr("Description"))
        self.refresh()

    def open_template(self, template) -> None:
        """Bind this tab to a template and show its entries."""
        self.template = template
        self._selected_id = None
        self.title_label.setText(template.name)
        self.error_label.setText("")
        self.refresh()

    def refresh(self) -> None:
        """Rebuild the entry table and parent picker from storage."""
        if self.template is None:
            return
        self.template = self.storage.get_template(self.template.id)
        if self.template is None:
            return
        self.title_label.setText(self.template.name)
        self.title_changed.emit(self.template.name)
        entries = self.storage.entries_for_template(self.template.id)
        depths = entry_depths(entries)
        self._entry_ids = [entry.id for entry in entries]
        self.parent_combo.clear()
        self.parent_combo.addItem(tr(TOP_LEVEL_LABEL), userData=None)
        for entry in entries:
            self.parent_combo.addItem(
                localized_entry_label(self.template, entry), userData=entry.id
            )
        self.parent_combo.setCurrentIndex(0)
        if self._selected_id not in {entry.id for entry in entries}:
            self._selected_id = None
            self.clear_form()
        self._syncing = True
        set_table_rows(
            self.entries_table,
            [
                (
                    INDENT * depths.get(entry.id, 0) + entry.code,
                    localized_entry_title(self.template, entry),
                )
                for entry in entries
            ],
        )
        self._syncing = False
        if self._selected_id in self._entry_ids:
            row = self._entry_ids.index(self._selected_id)
            self._syncing = True
            self.entries_table.selectRow(row)
            self._syncing = False
            self.select_row(row)  # re-apply the selection side effects

    def _on_selection(self) -> None:
        if self._syncing:
            return
        selected = self.entries_table.selectedItems()
        if selected:
            self.select_row(selected[0].row())

    def select_row(self, row_index: int) -> None:
        """Select an entry row by its index in the table."""
        if 0 <= row_index < len(self._entry_ids):
            for entry in self.storage.entries_for_template(self.template.id):
                if entry.id == self._entry_ids[row_index]:
                    self.select_entry(entry)
                    return

    def select_entry(self, entry) -> None:
        """Select an entry row and show its details in the form below the list."""
        self._selected_id = entry.id
        self._fill_form(entry)
        self.error_label.setText("")

    def _selected_entry(self):
        if self._selected_id is None or self.template is None:
            return None
        for entry in self.storage.entries_for_template(self.template.id):
            if entry.id == self._selected_id:
                return entry
        return None

    def _require_selection(self):
        entry = self._selected_entry()
        if entry is None:
            self.error_label.setText(tr("select an entry first"))
        return entry

    def _fill_form(self, entry) -> None:
        """Load an entry's code, description, and parent into the detail form."""
        self.code_input.setText(entry.code)
        self.desc_input.setText(entry.description)
        parent_id = entry.parent_id
        index = 0
        for i in range(self.parent_combo.count()):
            if self.parent_combo.itemData(i) == parent_id:
                index = i
                break
        self.parent_combo.setCurrentIndex(index)

    def clear_form(self) -> None:
        """Reset the detail form to blank (new entry) values."""
        self.code_input.clear()
        self.desc_input.clear()
        self.parent_combo.setCurrentIndex(0)

    def selected_parent_id(self) -> int | None:
        """The id of the picked parent entry, or None for top level."""
        data = self.parent_combo.currentData()
        return int(data) if data is not None else None

    def add_entry(self) -> None:
        """Insert a new entry from the detail form, then select it."""
        if self.template is None:
            return
        try:
            entry = self.storage.add_entry(
                self.template.id,
                self.code_input.text(),
                self.desc_input.text(),
                self.selected_parent_id(),
            )
        except ValidationError as exc:
            self.error_label.setText(str(exc))
            return
        self.error_label.setText("")
        self._selected_id = entry.id
        self.refresh()
        self._fill_form(entry)

    def save_entry(self) -> None:
        """Apply the detail form to the selected entry."""
        entry = self._require_selection()
        if entry is None:
            return
        try:
            updated = self.storage.update_entry(
                entry.id,
                self.code_input.text(),
                self.desc_input.text(),
                self.selected_parent_id(),
            )
        except ValidationError as exc:
            self.error_label.setText(str(exc))
            return
        self.error_label.setText("")
        self._selected_id = updated.id
        self.refresh()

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
        """Delete the selected entry and clear the form."""
        entry = self._require_selection()
        if entry is None:
            return
        self.storage.delete_entry(entry.id)
        self._selected_id = None
        self.error_label.setText("")
        self.refresh()


class MainWindow(QMainWindow):
    """Main window: native menu bar, icon toolbar, and the tabbed workspace.

    The central widget is a ``QTabWidget``: a permanent project overview tab
    plus one closable tab per open project or CBS template. The toolbar is
    rebuilt with the active tab's icon actions on every tab change, followed
    by the universal Undo/Redo actions. The status bar's right edge holds a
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
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self.settings = settings if settings is not None else QSettings("pinke", "pinke")
        self._resolve_language()
        self.undo_stack = UndoStack(
            self._settings_int(UNDO_STEPS_SETTING_KEY, DEFAULT_MAX_UNDO_STEPS)
        )
        # the facade records every data change made through this object
        self.storage = UndoableStorage(
            Storage(str(db_path)), self.undo_stack, on_record=self._update_undo_actions
        )
        self._build_undo_actions()

        self.overview = ProjectListScreen(self, objectName="overview")
        self.cbs_overview = CbsManagerScreen(self, objectName="cbs")
        self._project_tabs: dict[int, QWidget] = {}
        self._template_tabs: dict[int, QWidget] = {}

        self.tabs = QTabWidget()
        self.tabs.setTabsClosable(True)
        self.tabs.setMovable(True)
        self.tabs.tabCloseRequested.connect(self.close_tab)
        self.tabs.currentChanged.connect(self._on_tab_changed)
        self.setCentralWidget(self.tabs)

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
        self._close_stale_tabs()
        for screen in (
            self.overview,
            self.cbs_overview,
            *self._project_tabs.values(),
            *self._template_tabs.values(),
        ):
            screen.refresh()
        self._update_undo_actions()

    def _close_stale_tabs(self) -> None:
        """Close tabs whose project or template no longer exists."""
        for project_id in [
            pid for pid in self._project_tabs if self.storage.get_project(pid) is None
        ]:
            self.close_project_tab(project_id)
        for template_id in [
            tid
            for tid in self._template_tabs
            if self.storage.get_template(tid) is None
        ]:
            self.close_template_tab(template_id)

    def _build_menus(self) -> None:
        """Native menu bar: File (New project, Preferences, Quit), CBS, Help.

        The menus and actions are created without texts; ``retranslate`` sets
        all visible texts from the active language.
        """
        menu_bar = self.menuBar()
        self.menu_file = menu_bar.addMenu("")
        self.action_new_project = self.menu_file.addAction("")
        self.action_new_project.triggered.connect(self._new_project)
        self.action_preferences = self.menu_file.addAction("")
        self.action_preferences.triggered.connect(self._open_preferences)
        self.action_quit = self.menu_file.addAction("")
        self.action_quit.triggered.connect(self.close)
        self.menu_cbs = menu_bar.addMenu("")
        self.action_cbs_templates = self.menu_cbs.addAction("")
        self.action_cbs_templates.triggered.connect(self.open_cbs_overview)
        self.menu_help = menu_bar.addMenu("")
        self.action_about = self.menu_help.addAction("")
        self.action_about.triggered.connect(self._about)
        # internal keys are the English source names, independent of the UI language
        self.menus = {"File": self.menu_file, "CBS": self.menu_cbs, "Help": self.menu_help}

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
        self.action_preferences.setText(tr("Preferences…"))
        self.action_quit.setText(tr("Quit"))
        self.menu_cbs.setTitle(tr("CBS"))
        self.action_cbs_templates.setText(tr("CBS templates"))
        self.menu_help.setTitle(tr("Help"))
        self.action_about.setText(tr("About"))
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
        ):
            screen.retranslate()

    def _open_preferences(self) -> None:
        """Open the Preferences dialog; apply language and undo limit at once."""
        dialog = PreferencesDialog(self.settings, self.storage, self)
        if dialog.exec() == QDialog.Accepted:
            self.undo_stack.set_max_steps(
                self._settings_int(UNDO_STEPS_SETTING_KEY, DEFAULT_MAX_UNDO_STEPS)
            )
            self._update_undo_actions()
            self._resolve_language()
            self.apply_language()

    def _new_project(self) -> None:
        """Show the overview and open the project panel in create mode."""
        self.show_overview()
        self.overview.add_project()

    def _about(self) -> None:
        """Show the About dialog."""
        QMessageBox.about(
            self,
            tr("About pinke"),
            f"pinke 0.1.0\n{tr('Project cost estimation software')}",
        )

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
        for registry in (self._project_tabs, self._template_tabs):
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
        """Rebuild the toolbar with the active view's icon actions.

        The Undo/Redo actions follow on every tab after a separator, so they
        are available universally, independent of the active view.
        """
        self.toolbar.clear()
        for label, icon, handler in self._toolbar_actions(self.tabs.currentWidget()):
            if isinstance(icon, QIcon):
                action = self.toolbar.addAction(icon, label)
            else:
                action = self.toolbar.addAction(self.style().standardIcon(icon), label)
            action.setToolTip(label)
            action.triggered.connect(lambda _checked=False, cb=handler: cb())
        self.toolbar.addSeparator()
        self.toolbar.addAction(self.action_undo)
        self.toolbar.addAction(self.action_redo)

    def _toolbar_actions(self, widget: QWidget | None) -> list[tuple]:
        """The active view's primary actions as (label, icon, handler).

        ``icon`` is either a QStyle standard icon enum or a ready QIcon
        (the drawn/glyph icons for Copy, Cut, Paste, Duplicate, Expand all,
        Collapse all).
        """
        if widget is self.overview:
            return [
                (tr("Add project"), QStyle.SP_FileIcon, self.overview.add_project),
                (tr("New folder"), QStyle.SP_FileDialogNewFolder, self.overview.add_folder),
                (tr("Delete"), QStyle.SP_TrashIcon, self.overview.delete_selected),
                (tr("Copy"), make_pages_icon(), self.overview.copy_selected),
                (tr("Cut"), make_glyph_icon(CUT_GLYPH), self.overview.cut_selected),
                (tr("Paste"), make_clipboard_icon(), self.overview.paste_clipboard),
                (
                    tr("Duplicate"),
                    make_pages_icon(with_plus=True),
                    self.overview.duplicate_selected,
                ),
                (tr("Expand all"), make_glyph_icon(EXPAND_GLYPH), self.overview.expand_all),
                (
                    tr("Collapse all"),
                    make_glyph_icon(COLLAPSE_GLYPH),
                    self.overview.collapse_all,
                ),
                (tr("CBS templates"), QStyle.SP_DirIcon, self.open_cbs_overview),
            ]
        if isinstance(widget, ProjectDetailScreen):
            return [
                (tr("Add item"), QStyle.SP_FileDialogNewFolder, widget.add_item),
                (tr("Delete"), QStyle.SP_TrashIcon, widget.delete_selected_item),
                (tr("Expand all"), make_glyph_icon(EXPAND_GLYPH), widget.expand_all),
                (
                    tr("Collapse all"),
                    make_glyph_icon(COLLAPSE_GLYPH),
                    widget.collapse_all,
                ),
            ]
        if widget is self.cbs_overview:
            return [
                (tr("New"), QStyle.SP_FileDialogNewFolder, widget.new_template),
                (tr("Rename"), QStyle.SP_DialogApplyButton, widget.rename_selected),
                (tr("Open"), QStyle.SP_DialogOpenButton, widget.open_selected),
                (tr("Delete"), QStyle.SP_TrashIcon, widget.delete_selected),
            ]
        if isinstance(widget, CbsEntriesScreen):
            return [
                (tr("Add"), QStyle.SP_FileDialogNewFolder, widget.add_entry),
                (tr("Save"), QStyle.SP_DialogSaveButton, widget.save_entry),
                (tr("Up"), QStyle.SP_ArrowUp, lambda: widget.move_selected(-1)),
                (tr("Down"), QStyle.SP_ArrowDown, lambda: widget.move_selected(1)),
                (tr("In"), QStyle.SP_ArrowForward, widget.indent_selected),
                (tr("Out"), QStyle.SP_ArrowBack, widget.outdent_selected),
                (tr("Delete"), QStyle.SP_TrashIcon, widget.delete_selected),
            ]
        return []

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
    """Application entry point: resolves the database path and runs the Qt event loop."""

    def __init__(self, db_path: str | Path | None = None, **kwargs) -> None:
        if db_path is None:
            db_path = os.path.join(_default_data_dir(), DB_FILENAME)
        self.db_path = str(db_path)
        self.window: MainWindow | None = None

    def run(self) -> int:
        """Create the QApplication and main window, show it, and run the event loop."""
        app = QApplication.instance() or QApplication(sys.argv)
        app.setApplicationName("pinke")
        self.window = MainWindow(self.db_path)
        self.window.show()
        return app.exec()


def main() -> None:
    """Run the pinke application."""
    PinkeApp().run()
