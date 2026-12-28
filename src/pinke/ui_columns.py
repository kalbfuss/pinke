"""Column machinery for pinke's tables and trees: the column registries and
the persisted, user-configurable column widths, visibility, and order.

Split out of ``ui_helpers`` (change ``ui-code-reuse``) together with the
table and tree building blocks (``ui_tables`` / ``ui_trees``).
"""
from __future__ import annotations
from collections.abc import Callable
from typing import TYPE_CHECKING

from PySide6.QtCore import QEvent, QObject, QPoint, QSettings, Qt, QTimer
from PySide6.QtWidgets import (
    QDialog,
    QHeaderView,
    QTableWidget,
    QToolButton,
    QTreeWidget,
    QTreeWidgetItemIterator,
)

from pinke.i18n import tr
from pinke.ui_helpers import make_glyph_icon

if TYPE_CHECKING:
    from pinke.ui_tables import TableSort
    from pinke.ui_trees import TreeSort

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
    ("qty", "Qty", False),
    ("price", "Unit price", False),
    ("total", "Local total", False),
    ("currency", "Currency", False),
]
"""Line-item table columns as (key, header msgid, locked) in display order.

The table always has all columns with stable indices; visibility is pure
header state. The locked CBS-code column is always visible and first (the
analog of the overview's Name). ``description`` carries the CBS entry's
title from the project's template on entry rows and the line item's own
text on item rows. ``currency`` is the line item's currency code; ``total``
is the line total in the item's own currency ("Local total"). The
converted total in the project's primary currency is NOT a static
column anymore — it lives in the dynamic "Grand total" column appended after
the configured columns (see ``ProjectDetailScreen._apply_group_columns``).
The ``total`` column is not offered in the columns menu (the items tree
passes it in ``menu_exclude_keys``): "Local total" is filtered out of the
list of possible columns. Persisted configurations naming the removed
``total_default`` key are ignored like any unknown key.
"""

DEFAULT_ITEM_COLUMNS = (
    "code",
    "description",
    "currency",
)
"""Column keys visible when no configuration is stored: Qty, Unit price, and
"Local total" are hidden by default; the project-currency total
is always shown in the dynamic "Grand total" column."""

ITEM_COLUMN_INDEX = {
    key: index for index, (key, _label, _locked) in enumerate(ITEM_COLUMNS)
}
"""Map of line-item column key to its stable logical index."""

ITEM_PANEL_WIDTH_SETTING_KEY = "itemPanel/width"
"""QSettings key of the persisted line-item detail panel width."""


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
    the visible columns in visual order) is kept. Columns appended beyond
    the registry (dynamic columns without a key, e.g. group columns) take
    part in the layout but are never persisted by key.

    With ``stretch_last=False`` the table never stretches to fill the width:
    the header is interactive from the start and every visible column
    (including the last one and dynamic group columns) defaults to its
    content minimum, leaving unused space empty at the right. Saved widths
    are applied as saved. Unlike stretch mode, user drags are honored: the
    dragged width applies immediately, is clamped at the content minimum, and
    is persisted (registry columns by key; dynamic columns without a key
    keep their dragged width for the session via an override map), and the
    automatic layout sizes each column to max(content minimum, persisted
    width, override) — never narrower than its content.
    """

    CELL_PADDING = 24
    """Spacing allowance in px added to the measured content width.

    This is the width-based gap between a column's content and the neighboring
    columns (about half on each side): the content-based minimum column
    width is header label / cell texts (plus tree indentation) + this
    allowance, so content is fully visible and columns are never narrower
    than their content. No stylesheet cell padding is used.
    """

    def __init__(
        self,
        table: QTableWidget | QTreeWidget,
        settings: QSettings,
        key: str,
        right_strip: int = 0,
        column_keys: list[str] | None = None,
        stretch_last: bool = True,
    ) -> None:
        super().__init__(table)
        self.table = table
        self.settings = settings
        self.key = key
        self._right_strip = right_strip
        self._column_keys = column_keys
        self._stretch_last = stretch_last
        self._header = (
            table.header()
            if isinstance(table, QTreeWidget)
            else table.horizontalHeader()
        )
        self._applying = False
        self._captured = False
        self._capture_requested = False
        self._minimums: list[int] | None = None
        self._fit_overrides: dict[int, int] = {}  # session widths of dragged columns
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
        elif self._stretch_last:
            self._header.setSectionResizeMode(QHeaderView.Stretch)
        else:
            # content-fit mode: interactive from the start, no stretch capture
            self._captured = True
            self._header.setSectionResizeMode(QHeaderView.Interactive)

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
        columns in visual order (in stretch mode the last visible column is
        not persisted; in content-fit mode all visible columns are).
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
        # in stretch mode the last visible column is layout-controlled
        expected = max(0, len(self._visible_columns()) - (1 if self._stretch_last else 0))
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
        """Lay out the columns: stretch the last one, or content-fit all of them.

        In stretch mode (``stretch_last=True``) the last visible column
        absorbs or yields space, never below its minimum:

        target = max(content minimum, header width - right strip - sum of
        the other visible columns): extra space fills the last visible
        column, widening another column shrinks it down to its minimum, and
        beyond that the columns overflow past the window edge (the table's
        horizontal scrollbar appears).

        In content-fit mode (``stretch_last=False``) every visible column is
        set to max(content minimum, persisted width, session override),
        leaving unused space empty at the right; the last column does not
        absorb space.
        """
        visible = self._visible_columns()
        if not visible:
            return
        if not self._stretch_last:
            saved = self._saved_widths()
            self._applying = True
            try:
                for column in visible:
                    target = self._minimum(column)
                    persisted = self._persisted_width(column, visible, saved)
                    if persisted is not None:
                        target = max(target, persisted)
                    override = self._fit_overrides.get(column)
                    if override is not None:
                        target = max(target, override)
                    if self._header.sectionSize(column) != target:
                        self._header.resizeSection(column, target)
            finally:
                self._applying = False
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

    def _keyed_visible_columns(self, visible: list[int]) -> list[int]:
        """The visible columns covered by ``column_keys``.

        Dynamic columns appended beyond the registry (e.g. the items
        tree's phase/subproject group columns) have no key and are not
        persisted by key.
        """
        if self._column_keys is None:
            return visible
        return [column for column in visible if column < len(self._column_keys)]

    def _persisted_width(
        self, column: int, visible: list[int], saved: list[int] | dict[str, int] | None
    ) -> int | None:
        """The persisted width of a column (keyed or positional), if any."""
        if saved is None:
            return None
        if isinstance(saved, dict):
            if self._column_keys is not None and column < len(self._column_keys):
                return saved.get(self._column_keys[column])
            return None
        index = visible.index(column)
        return saved[index] if index < len(saved) else None

    def _capture_widths(self) -> list[int] | dict[str, int]:
        """The current visible column widths, clamped at the content minimums."""
        visible = self._visible_columns()
        if self._column_keys is not None:
            return {
                self._column_keys[column]: max(
                    self._header.sectionSize(column), self._minimum(column)
                )
                for column in self._keyed_visible_columns(visible)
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
        """Clamp at the content minimum, persist, and re-lay out.

        Only interactive-mode resizes of visible columns are user drags; in
        stretch mode the last visible column is an output of the layout pass
        and ignored, in content-fit mode every column (including the last)
        is draggable. Hidden columns cannot be dragged, and stretch-mode
        layout passes (before the capture) are not user input. In content-fit
        mode the dragged width is recorded as a session override so the
        following layout pass keeps it.
        """
        if self._applying:
            return
        visible = self._visible_columns()
        if column not in visible:
            return
        if self._stretch_last and column == visible[-1]:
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
        if not self._stretch_last:
            self._fit_overrides[column] = self._header.sectionSize(column)
        self._save()  # before the relayout, so a content-fit drag is not undone
        self._relayout()

    def _save(self) -> None:
        """Write the visible column widths to the settings.

        In stretch mode the last column in visual order is layout-controlled
        and not persisted; in content-fit mode all visible columns are
        persisted. With ``column_keys`` the widths are stored by column
        identity as "key:width" pairs.
        """
        visible = self._visible_columns()
        persisted = visible[:-1] if self._stretch_last else visible
        if self._column_keys is not None:
            pairs = [
                f"{self._column_keys[column]}:{self._header.sectionSize(column)}"
                for column in persisted
                if column < len(self._column_keys)
            ]
            self.settings.setValue(self._settings_key(), ",".join(pairs))
            return
        widths = [self._header.sectionSize(column) for column in persisted]
        self.settings.setValue(self._settings_key(), widths)


class ColumnConfig(QObject):
    """Configurable column visibility and order for one table or tree.

    Generalizes the overview's column machinery for reuse on any
    ``QTableWidget``/``QTreeWidget`` with a registry of
    ``(key, header msgid, locked)`` columns. The visible keys persist
    under ``columns/<key>Visible``, the visual order of all keys under
    ``columns/<key>Order``; the column widths live in a ``ColumnWidths``
    under ``columns/<key>``, persisted by column identity. A gear button
    at the header's right end opens the ``ColumnsDialog`` — or, with
    ``menu_popup=True``, a ``ColumnsMenu`` popup directly under the button.
    The menu lists the configurable columns as checkable entries (no
    drag'n'drop reordering; keys in ``menu_exclude_keys`` are not listed),
    sizes itself to its content with a margin, and uses the dialogs' gray
    background. Dragging header sections reorders the columns, with the
    locked column (e.g. Name) always kept first. Hiding the sorted column
    clears the passed ``sort`` (a ``TableSort``/``TreeSort``).
    ``on_change`` runs after a configuration application so the owning
    screen can rebuild its rows. ``stretch_last`` is passed through to the
    ``ColumnWidths``: with False the table's columns are content-fitted
    instead of stretching the last column to fill the width.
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
        stretch_last: bool = True,
        menu_popup: bool = False,
        menu_exclude_keys: tuple[str, ...] = (),
    ) -> None:
        super().__init__(table)
        self.table = table
        self.settings = settings
        self.key = key
        self.columns = columns
        self.sort = sort
        self._on_change = on_change
        self._menu_popup = menu_popup
        self._menu_exclude_keys = tuple(menu_exclude_keys)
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
            stretch_last=stretch_last,
        )
        header.sectionMoved.connect(self._on_section_moved)
        self.button = QToolButton(table)
        self.button.setIcon(make_glyph_icon("⚙", 16))
        self.button.clicked.connect(self._on_button_clicked)
        table.installEventFilter(self)
        self._place_button()

    def _on_button_clicked(self) -> None:
        """Open the columns menu (popup under the button) or the dialog."""
        if self._menu_popup:
            self.open_menu()
        else:
            self.open_dialog()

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
        # dynamic columns beyond the registry (e.g. group columns) have no key
        keys = [
            self.columns[column][0]
            for column in logicals
            if column < len(self.columns)
        ]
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
        from pinke.dialogs import ColumnsDialog  # local import: dialogs imports this module

        dialog = ColumnsDialog(
            self.columns,
            self.visible_keys(),
            self.order_keys(),
            self.table,
        )
        if dialog.exec() != QDialog.Accepted:
            return
        self._apply_configuration(dialog.visible_keys(), dialog.ordered_keys())

    def open_menu(self) -> None:
        """Open the columns popup menu directly under the gear button.

        The menu lists the configurable registry columns (minus
        ``menu_exclude_keys``) as checkable entries and applies each change
        immediately; it is shown non-blocking via ``popup()`` at the button's
        bottom edge and closes on an outside click or Escape.
        """
        from pinke.dialogs import ColumnsMenu  # local import: dialogs imports this module

        menu = ColumnsMenu(
            self.columns,
            self.visible_keys(),
            self.order_keys(),
            on_apply=self._apply_configuration,
            parent=self.button,
            exclude_keys=self._menu_exclude_keys,
        )
        self._columns_menu = menu
        menu.popup(self.button.mapToGlobal(QPoint(0, self.button.height())))

    def _apply_configuration(
        self, visible_keys: list[str], ordered_keys: list[str]
    ) -> None:
        """Persist the visible columns and their order, then apply both."""
        self.settings.setValue(
            self._visible_setting_key(), ",".join(visible_keys)
        )
        self.settings.setValue(
            self._order_setting_key(), ",".join(ordered_keys)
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
