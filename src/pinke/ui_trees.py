"""Tree view building blocks for pinke: the configured tree base, the
overview and line-item trees (with drag'n'drop), tree sorting, cell
rendering, and collapse tracking.

Split out of ``ui_helpers`` (change ``ui-code-reuse``); the table building
blocks live in ``ui_tables``, the column machinery in ``ui_columns``, the
generic widgets in ``ui_helpers``.
"""
from __future__ import annotations
from collections.abc import Callable
from PySide6.QtCore import QModelIndex, QPoint, QRect, Qt, Signal
from PySide6.QtGui import QDropEvent, QIcon, QPainter, QPalette, QPen
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QStyle,
    QStyleOptionHeader,
    QTreeWidget,
    QTreeWidgetItem,
    QWidget,
)
from pinke.models import Currency, format_amount
from pinke.ui_tables import SortController, _set_header_labels, _sort_key, column_alignment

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


def set_tree_cells(
    tree: QTreeWidget, item: QTreeWidgetItem, cells: tuple, currency: Currency | None = None
) -> None:
    """Set one tree row's cells, aligned per column type.

    Float cells are money amounts rendered with ``format_amount`` (with the
    given currency when provided); all other values are shown as their
    string form — the same rendering as ``set_table_rows`` for table cells.
    A cell may also be a ``(value, cell_currency)`` tuple to render one cell
    with its own currency (e.g. a line-item total in the item's currency next
    to the converted total in the project currency).
    """
    for column, value in enumerate(cells):
        cell_currency = currency
        if isinstance(value, tuple):
            value, cell_currency = value
        text = format_amount(value, cell_currency) if isinstance(value, float) else str(value)
        item.setText(column, text)
        item.setTextAlignment(column, column_alignment(tree, column))


def visible_row_keys(tree: QTreeWidget) -> list:
    """The UserRole data of all visible rows in display order.

    Walks the tree top-down, descending only into expanded items, so the
    result matches what the user currently sees.
    """
    keys: list = []

    def walk(item: QTreeWidgetItem) -> None:
        keys.append(item.data(0, Qt.ItemDataRole.UserRole))
        if item.isExpanded():
            for index in range(item.childCount()):
                walk(item.child(index))

    for index in range(tree.topLevelItemCount()):
        walk(tree.topLevelItem(index))
    return keys


class ConfiguredTree(QTreeWidget):
    """Tree with the standard column setup shared by the app's trees.

    English header keys kept as ``header_keys`` (so ``retranslate_tree``
    can re-apply the active language), numeric columns right-aligned,
    single whole-row selection, no edit triggers, uniform row heights,
    native disclosure triangles, and no stretch-last-section
    (``ColumnWidths`` manages the last column itself, same layout as the
    tables).
    """

    def __init__(self, headers: list[str], numeric_columns: tuple[int, ...] = ()) -> None:
        super().__init__()
        self.numeric_columns = frozenset(numeric_columns)
        _set_header_labels(
            self,
            headers,
            self.setHeaderLabels,
            lambda column, alignment: self.headerItem().setTextAlignment(
                column, alignment
            ),
        )
        self.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.setSelectionMode(QAbstractItemView.SingleSelection)
        self.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.setUniformRowHeights(True)
        # QTreeView stretches the last section by default; ColumnWidths
        # manages the last column itself (same layout as the tables).
        self.header().setStretchLastSection(False)


class ReorderableTree(ConfiguredTree):
    """Flat top-level list whose rows the user reorders by drag'n'drop.

    A plain ``InternalMove`` tree nests a row dropped onto another row as
    its child — with ``rootIsDecorated(False)`` the row then vanishes from
    the list. This tree instead routes every drop through the model with
    the invisible root as parent: dropping onto a row inserts before it,
    between rows above/below them, on the viewport appends at the end.

    The model only inserts the dragged row at that top-level position; the
    view's ``startDrag`` then removes the source row (``clearOrRemove``,
    because the drop is accepted as ``MoveAction``). The net effect is a
    move that can neither nest nor lose a row. ``reordered`` is emitted on
    the model's ``rowsRemoved``/``rowsMoved`` — i.e. once the move has
    actually completed, not while the inserted copy and the not-yet-
    removed source row coexist in the tree.
    """

    reordered = Signal()
    """Emitted after the user moved a row by drag'n'drop."""

    def __init__(self, headers: list[str], numeric_columns: tuple[int, ...] = ()) -> None:
        super().__init__(headers, numeric_columns)
        self.setRootIsDecorated(False)
        self.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self.setDefaultDropAction(Qt.DropAction.MoveAction)
        self.setDragEnabled(True)
        self.setAcceptDrops(True)
        self.setDropIndicatorShown(True)
        # the move completes when the source row is removed (or moved) in
        # the model; only then is the tree in its final order
        model = self.model()
        model.rowsRemoved.connect(lambda *_args: self.reordered.emit())
        model.rowsMoved.connect(lambda *_args: self.reordered.emit())

    def dropEvent(self, event: QDropEvent) -> None:
        """Insert the dragged row at the drop position via the model.

        The parent is always the invisible root, so the row lands at top
        level and can never become a child of the row it was dropped on.
        """
        if not event.mimeData().hasFormat("application/x-qabstractitemmodeldatalist"):
            event.ignore()
            return
        source = event.source()
        if source is not None and source is not self:
            event.ignore()
            return
        pos = self.dropIndicatorPosition()
        target = self.itemAt(event.position().toPoint())
        if target is None or pos == QAbstractItemView.DropIndicatorPosition.OnViewport:
            row = self.topLevelItemCount()  # empty area: append at the end
        else:
            row = self.indexOfTopLevelItem(target)
            # dropping onto a row takes its place (insert before it)
            if pos == QAbstractItemView.DropIndicatorPosition.BelowItem:
                row += 1
        if self.model().dropMimeData(
            event.mimeData(), Qt.DropAction.MoveAction, row, 0, QModelIndex()
        ):
            # MoveAction makes startDrag remove the source row afterwards,
            # completing the move (rowsRemoved -> reordered)
            event.setDropAction(Qt.DropAction.MoveAction)
            event.accept()
        else:
            event.ignore()


class OverviewTree(ConfiguredTree):
    """Overview tree with manual drag'n'drop ordering via the screen.

    Column setup and selection behavior come from ``ConfiguredTree``.
    Drag start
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
        super().__init__(headers, numeric_columns)
        self.screen = screen
        self._dragged: tuple[str, int] | None = None
        self._drop_indicator: tuple[object, object] = (None, None)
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


class ItemsTree(ConfiguredTree):
    """Hierarchical line-item tree of a project's cost estimation.

    Set up via ``ConfiguredTree``. Each row carries its identity as
    UserRole data on column 0: ``("entry", code)`` for CBS entry nodes and
    ``("item", item_id)`` for line-item rows, so the screen can tell entry
    rows from item rows.
    """


class GroupHeaderBand(QWidget):
    """First-level group band shown above a tree's own header row.

    Paints one labeled span per column group (e.g. one per project phase),
    spanning the group's visible columns including its total column. The band
    is painted exactly like the tree's own header row (via the style's
    ``CE_HeaderSection`` control), so it shows the same lighter gray as the
    other column captions; the spans are aligned to the tree header's section
    geometry and follow column resizes, moves, and horizontal scrolling.
    In the default interactive mode, each labeled span carries an
    MS-Excel-style boxed toggle button aligned to the span's right edge and
    clicking emits ``group_clicked``. Non-interactive bands paint only the
    labels and never emit that signal.
    Place the band directly above the tree in a vertical layout with zero
    margins.
    """

    group_clicked = Signal(int)
    """Emitted with the clicked span's index in ``_groups``."""

    def __init__(
        self,
        tree: QTreeWidget,
        parent: QWidget | None = None,
        *,
        interactive: bool = True,
    ) -> None:
        """Create a group band, optionally without clickable group toggles."""
        super().__init__(parent)
        self._tree = tree
        self._interactive = interactive
        self._groups: list[tuple[str, int, int]] = []  # (label, first col, last col)
        self._collapsed: set[int] = set()  # indices of the collapsed spans
        header = tree.header()
        header.sectionResized.connect(lambda *_: self.update())
        header.sectionMoved.connect(lambda *_: self.update())
        tree.horizontalScrollBar().valueChanged.connect(lambda *_: self.update())
        self.setFixedHeight(self.fontMetrics().height() + 8)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)

    def set_groups(
        self, groups: list[tuple[str, int, int]], collapsed: set[int] | None = None
    ) -> None:
        """Set the labeled column spans as ``(label, first column, last column)``.

        ``collapsed`` holds the indices of the spans currently collapsed.
        """
        self._groups = list(groups)
        self._collapsed = set(collapsed or ())
        self.update()

    def group_rects(self) -> list[tuple[str, int, int]]:
        """The painted spans as ``(label, x, width)`` in band coordinates.

        Hidden sections are skipped; spans without visible columns are
        omitted. ``x`` includes the tree's frame width so the band aligns
        with the header sections below it.
        """
        header = self._tree.header()
        offset = self._tree.frameWidth()
        rects = []
        for label, first, last in self._groups:
            x = None
            width = 0
            for col in range(first, last + 1):
                if header.isSectionHidden(col):
                    continue
                if x is None:
                    x = header.sectionViewportPosition(col)
                width += header.sectionSize(col)
            if x is not None and width > 0:
                rects.append((label, offset + x, width))
        return rects

    def toggle_button_rect(self, index: int) -> QRect | None:
        """Return the toggle rectangle, or None for a non-interactive band.

        The button is aligned to the span's right edge (the phase boundary),
        4 px inside, like MS Excel's group buttons — not next to the label.
        """
        rects = self.group_rects()
        if not self._interactive or index >= len(rects) or not rects[index][0]:
            return None
        _label, x, width = rects[index]
        return QRect(x + width - 16, (self.height() - 12) // 2, 12, 12)

    def _span_at(self, pos: QPoint) -> int | None:
        """The index of the span containing ``pos``, or None."""
        for index, (_label, x, width) in enumerate(self.group_rects()):
            if x <= pos.x() < x + width:
                return index
        return None

    def mouseReleaseEvent(self, event) -> None:
        """Emit ``group_clicked`` for an interactive labeled-span click."""
        if self._interactive and event.button() == Qt.MouseButton.LeftButton:
            index = self._span_at(event.position().toPoint())
            if index is not None and self._groups[index][0]:
                self.group_clicked.emit(index)
                event.accept()
                return
        super().mouseReleaseEvent(event)

    def mouseMoveEvent(self, event) -> None:
        """Show a pointing hand only over an interactive clickable span."""
        if self._interactive and self._span_at(event.position().toPoint()) is not None:
            self.setCursor(Qt.CursorShape.PointingHandCursor)
        else:
            self.unsetCursor()
        super().mouseMoveEvent(event)

    def leaveEvent(self, event) -> None:
        self.unsetCursor()
        super().leaveEvent(event)

    def paintEvent(self, event) -> None:
        """Paint the band exactly like the tree's own header row.

        The whole band and each span are drawn via the style's
        ``CE_HeaderSection`` control, so the band shows the same (lighter)
        gray and separators as the column captions below. Each labeled span
        carries the phase label at its left. In interactive mode, a boxed
        MS-Excel-style toggle button aligned to the span's right edge shows
        "-" ("[-]") while expanded and "+" ("[+]") while collapsed.
        """
        painter = QPainter(self)
        header = self._tree.header()
        style = self.style()
        opt = QStyleOptionHeader()
        opt.initFrom(header)
        opt.rect = self.rect()
        style.drawControl(QStyle.ControlElement.CE_HeaderSection, opt, painter, header)
        text_color = self.palette().color(QPalette.ColorRole.WindowText)
        for index, (label, x, width) in enumerate(self.group_rects()):
            if not label:
                continue
            rect = QRect(x, 0, width, self.height())
            opt.rect = rect
            style.drawControl(QStyle.ControlElement.CE_HeaderSection, opt, painter, header)
            painter.setPen(text_color)
            metrics = painter.fontMetrics()
            text = metrics.elidedText(
                label, Qt.TextElideMode.ElideRight, max(0, width - 24)
            )
            painter.drawText(
                QRect(rect.left() + 4, 0, metrics.horizontalAdvance(text), rect.height()),
                Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                text,
            )
            button = self.toggle_button_rect(index)
            if button is not None:
                painter.setPen(QPen(text_color, 1))
                painter.drawRect(button)
                painter.drawText(
                    button,
                    Qt.AlignmentFlag.AlignCenter,
                    "+" if index in self._collapsed else "-",
                )


def retranslate_tree(tree: QTreeWidget) -> None:
    """Re-apply the active language to a tree's header labels and alignment."""
    _set_header_labels(
        tree,
        tree.header_keys,
        tree.setHeaderLabels,
        lambda column, alignment: tree.headerItem().setTextAlignment(column, alignment),
    )


class CollapseTracker:
    """Tracks which tree nodes the user collapsed, kept across refreshes.

    ``attach`` wires the tree's itemCollapsed/itemExpanded signals: a node
    whose ``key_getter`` returns a non-None key is added to / removed from
    the collapsed set, and ``on_change`` runs after each user-driven
    change (skipped while ``is_syncing`` reports a programmatic rebuild).
    ``expand_all`` / ``collapse_all`` drive the whole tree.
    """

    def __init__(self) -> None:
        self.collapsed: set = set()

    def attach(
        self,
        tree: QTreeWidget,
        key_getter: Callable[[QTreeWidgetItem], object],
        is_syncing: Callable[[], bool],
        on_change: Callable[[], None],
    ) -> None:
        """Connect the tree's collapse signals to the tracker."""

        def on_collapsed(item: QTreeWidgetItem) -> None:
            if is_syncing():
                return
            key = key_getter(item)
            if key is not None:
                self.collapsed.add(key)
                on_change()

        def on_expanded(item: QTreeWidgetItem) -> None:
            if is_syncing():
                return
            key = key_getter(item)
            if key is not None:
                self.collapsed.discard(key)
                on_change()

        tree.itemCollapsed.connect(on_collapsed)
        tree.itemExpanded.connect(on_expanded)

    def expand_all(self, tree: QTreeWidget, on_change: Callable[[], None]) -> None:
        """Expand every node and clear the tracked collapsed set."""
        self.collapsed.clear()
        tree.expandAll()
        on_change()

    def collapse_all(self, tree: QTreeWidget, keys: set, on_change: Callable[[], None]) -> None:
        """Collapse every node; ``keys`` are all collapsible node keys."""
        self.collapsed = set(keys)
        tree.collapseAll()
        on_change()


class TreeSort(SortController):
    """Clickable column sorting for an overview tree.

    Orders one sibling group in ``ordered``: folders before the other
    entries (projects or CBS templates), each group by the active column
    (folders always by name — their other cells are empty; the default is
    name ascending).
    """

    def __init__(self, tree: QTreeWidget, on_change: Callable[[], None]) -> None:
        super().__init__(on_change)
        self.tree = tree
        self._bind_header(tree.header())

    def ordered(self, entries: list[tuple]) -> list[tuple]:
        """Order one sibling group of ``(kind, name, cells, obj)`` entries.

        Without an active header sort the manual order (``position``)
        applies; with one, folders sort by name and the other entries by the
        column value. Folders always sort before the other entries.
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
        others = sorted(
            (entry for entry in entries if entry[0] != "folder"),
            key=key,
            reverse=self.descending,
        )
        return folders + others

    def apply_indicator(self) -> None:
        """Update the header's sort indicator from the current sort state."""
        self._apply_indicator(self.tree.header())
