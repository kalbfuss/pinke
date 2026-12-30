"""Generic Qt view building blocks for pinke: icons, input widgets, the
confirmation dialog helper, the draggable description field, and the
persisted panel width.

The table building blocks live in ``ui_tables``, the tree building blocks
in ``ui_trees``, the column machinery in ``ui_columns`` (split out of this
module in change ``ui-code-reuse``).
"""
from __future__ import annotations
import math
from typing import TYPE_CHECKING

from PySide6.QtCore import QObject, QPointF, QRectF, QSettings, Qt, QTimer, Signal
from PySide6.QtGui import QIcon, QPainter, QPalette, QPen, QPolygonF, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

if TYPE_CHECKING:
    from pinke.panels import EditorPanelBase

TOP_LEVEL_LABEL = "top level"
"""Message key of the top-level entry in pickers."""


def confirm_yes_no(parent: QWidget, title: str, text: str) -> bool:
    """Ask a Yes/Cancel confirmation; return True only when the user chose Yes."""
    answer = QMessageBox.question(parent, title, text, QMessageBox.Yes | QMessageBox.Cancel)
    return answer == QMessageBox.Yes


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


def make_cost_summary_icon(size: int = 32) -> QIcon:
    """Icon of a small pivot grid painted with the active palette."""
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    palette = QApplication.palette()
    painter.setPen(QPen(palette.color(QPalette.ColorRole.Text), max(1, size // 16)))
    painter.setBrush(palette.color(QPalette.ColorRole.Base))
    margin = max(2, size // 8)
    extent = size - 2 * margin
    painter.drawRect(margin, margin, extent, extent)
    for index in (1, 2):
        offset = margin + extent * index // 3
        painter.drawLine(offset, margin, offset, size - margin)
        painter.drawLine(margin, offset, size - margin, offset)
    painter.end()
    return QIcon(pixmap)


def make_refresh_icon(size: int = 32) -> QIcon:
    """Icon of a circular refresh arrow painted with the active palette.

    A 300-degree arc whose filled arrowhead sits on the upper-right arc
    end, aligned to the tangent and pointing clockwise — the classic
    reload glyph. Drawn with QPainter like the other icons: QStyle has
    no refresh standard icon and no Unicode glyph renders reliably on
    every platform.
    """
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    color = QApplication.palette().color(QPalette.ColorRole.Text)
    pen = QPen(color, max(1.5, size / 16))
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    painter.setPen(pen)

    margin = size / 5.5
    rect = QRectF(margin, margin, size - 2 * margin, size - 2 * margin)
    radius = rect.width() / 2
    center = rect.center()
    painter.drawArc(rect, 60 * 16, 300 * 16)

    # filled arrowhead on the arc end at 60 degrees (upper right),
    # aligned to the tangent and pointing clockwise into the gap
    theta = math.radians(60)
    end = QPointF(
        center.x() + radius * math.cos(theta),
        center.y() - radius * math.sin(theta),
    )
    direction = QPointF(math.sin(theta), math.cos(theta))
    normal = QPointF(-direction.y(), direction.x())
    head_length = size / 6
    head_width = size / 5
    base = end - direction * head_length * 0.2
    tip = end + direction * head_length * 0.8
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(color)
    painter.drawPolygon(
        QPolygonF([tip, base + normal * head_width / 2, base - normal * head_width / 2])
    )
    painter.end()
    return QIcon(pixmap)


def make_hierarchical_list_icon(size: int = 32) -> QIcon:
    """Icon of a root list row with two indented, connected child rows.

    The graphic is painted with the active palette instead of loaded from
    a desktop theme, so it remains available and contrast-aware on every
    supported desktop platform.
    """
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    palette = QApplication.palette()
    painter.setPen(QPen(palette.color(QPalette.ColorRole.Text), max(1, size // 16)))
    painter.setBrush(palette.color(QPalette.ColorRole.Base))
    margin = max(2, size // 8)
    bullet = max(2, size // 8)
    row_step = max(bullet + 2, size // 3)
    child_x = margin + size // 4
    rows = (
        (margin, margin),
        (child_x, margin + row_step),
        (child_x, margin + 2 * row_step),
    )
    root_x, root_y = rows[0]
    root_center_x = root_x + bullet // 2
    last_y = rows[-1][1] + bullet // 2
    painter.drawLine(root_center_x, root_y + bullet, root_center_x, last_y)
    for x, y in rows[1:]:
        center_y = y + bullet // 2
        painter.drawLine(root_center_x, center_y, x, center_y)
    for x, y in rows:
        center_y = y + bullet // 2
        painter.drawRect(x, y, bullet, bullet)
        line_start = x + bullet + max(2, size // 8)
        line_end = size - margin
        if line_start < line_end:
            painter.drawLine(line_start, center_y, line_end, center_y)
    painter.end()
    return QIcon(pixmap)


def make_page_with_plus_icon(size: int = 32) -> QIcon:
    """Icon of one large white page with a plus badge for creation actions.

    The page fills the icon canvas minus the margin (a big sheet); the
    plus badge overlaps its bottom-right corner. Drawn with QPainter like
    ``make_pages_icon`` so the single-document symbol is identical on
    every platform and independent of the desktop icon theme.
    """
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(Qt.GlobalColor.black)
    painter.setBrush(Qt.GlobalColor.white)
    margin = size // 8
    page = size - 2 * margin
    painter.drawRect(margin, margin, page, page)  # big sheet
    badge = size // 2
    left = size - badge - margin // 2
    top = size - badge - margin // 2
    painter.drawEllipse(left, top, badge, badge)
    center_x = left + badge // 2
    center_y = top + badge // 2
    painter.drawLine(center_x - badge // 4, center_y, center_x + badge // 4, center_y)
    painter.drawLine(center_x, center_y - badge // 4, center_x, center_y + badge // 4)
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


def make_table_copy_icon(size: int = 32) -> QIcon:
    """Icon of a table grid with a two-pages copy badge at the bottom right.

    Used for the cost-summary Copy action: the grid signals the table being
    copied toward spreadsheet applications, the badge the copy itself.
    Drawn with QPainter like ``make_pages_icon`` — no standard icon and no
    reliably rendering Unicode glyph exists for a table copy.
    """
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    palette = QApplication.palette()
    pen = QPen(palette.color(QPalette.ColorRole.Text), max(1, size // 16))
    painter.setPen(pen)
    margin = max(2, size // 8)
    badge = size // 2
    grid = QRectF(
        margin,
        margin,
        size - 2 * margin - badge // 2,
        size - 2 * margin - badge // 2,
    )
    painter.setBrush(Qt.GlobalColor.white)
    painter.drawRect(grid)
    for index in (1, 2):
        x = grid.left() + grid.width() * index / 3
        y = grid.top() + grid.height() * index / 3
        painter.drawLine(QPointF(x, grid.top()), QPointF(x, grid.bottom()))
        painter.drawLine(QPointF(grid.left(), y), QPointF(grid.right(), y))
    # opaque backing so no grid line shows through the badge
    left = size - badge - margin // 2
    top = size - badge - margin // 2
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawRect(QRectF(left - 1, top - 1, badge + 2, badge + 2))
    painter.setPen(pen)
    mini = badge // 2
    step = badge // 4
    painter.drawRect(QRectF(left + step, top, mini, mini))  # back page
    painter.drawRect(QRectF(left, top + step, mini, mini))  # front page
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
"""QSettings key of the persisted description field height (panel UI state)."""

DEFAULT_DESCRIPTION_HEIGHT = 320
"""Description field height when the user never adjusted it."""

MIN_DESCRIPTION_FIELD_HEIGHT = 60
"""Lowest height a push-mode description field can be dragged to."""

PANEL_WIDTH_SETTING_KEY = "projectPanel/width"
"""QSettings key of the persisted detail panel width (panel UI state)."""

DEFAULT_PANEL_WIDTH = 320
"""Detail panel width when the user never adjusted it."""

PANEL_MINIMUM_WIDTH = 240
"""Minimum detail panel width (the qt-ui-design skill's minimum layout width)."""

SPLITTER_HANDLE_WIDTH = 6
"""Explicit splitter handle width so the drag targets are easy to hit."""

DRAG_HANDLE_HEIGHT = 8
"""Height of the description field's bottom-edge drag grip strip."""

FOLDER_DESCRIPTION_HEIGHT_SETTING_KEY = "folderPanel/descriptionHeight"
"""QSettings key of the persisted folder description field height."""

DEFAULT_FOLDER_DESCRIPTION_HEIGHT = 240
"""Folder description field height when the user never adjusted it."""

TEMPLATE_DESCRIPTION_HEIGHT_SETTING_KEY = "cbsTemplatePanel/descriptionHeight"
"""QSettings key of the persisted CBS-template description field height."""

DEFAULT_TEMPLATE_DESCRIPTION_HEIGHT = 240
"""CBS-template description field height when the user never adjusted it."""

ITEM_NOTES_HEIGHT_SETTING_KEY = "itemPanel/notesHeight"
"""QSettings key of the persisted line-item notes field height."""

DEFAULT_ITEM_NOTES_HEIGHT = 160
"""Line-item notes field height when the user never adjusted it."""


class PanelWidthController(QObject):
    """Persisted width of a detail panel beside a view in a horizontal splitter.

    The screen builds the splitter as usual (view + panel container,
    non-collapsible children, handle width) and hands it to this
    controller, which owns the width state: the saved width is read at
    construction (validated against ``minimum_width``), dragging the
    splitter handle persists the container's width under ``settings_key``,
    and the pending saved-or-default width is applied once the panel is
    shown — deferred via a zero timer started from the panel's ``shown``
    signal (``watch_panel``) or the owning screen's ``showEvent``
    (``retry_on_show``), because ``setSizes`` only scales proportionally
    before the splitter has its real geometry. The splitter itself
    remembers the width across hide/show cycles, so the pending width
    clears after the first successful apply.
    """

    def __init__(
        self,
        splitter: QSplitter,
        panel_container: QWidget,
        settings: QSettings,
        settings_key: str,
        default_width: int,
        minimum_width: int,
        parent: QObject | None = None,
    ) -> None:
        super().__init__(parent)
        self.splitter = splitter
        self.panel_container = panel_container
        self.settings = settings
        self.settings_key = settings_key
        self.default_width = default_width
        self.minimum_width = minimum_width
        self._pending_width = self._saved_width() or default_width
        splitter.splitterMoved.connect(self._on_splitter_moved)
        self._width_timer = QTimer(self)
        self._width_timer.setSingleShot(True)
        self._width_timer.timeout.connect(self._apply_pending_width)

    def watch_panel(self, panel: EditorPanelBase) -> None:
        """Start the pending-width apply when the panel is shown."""
        panel.shown.connect(lambda: self._width_timer.start(0))

    def retry_on_show(self) -> None:
        """Retry a pending width apply (call from the owning screen's showEvent)."""
        if self._pending_width is not None:
            self._width_timer.start(0)

    def _saved_width(self) -> int | None:
        """The persisted panel width, or None when absent or invalid."""
        raw = self.settings.value(self.settings_key)
        if raw is None:
            return None
        try:
            width = int(str(raw))
        except ValueError:
            return None
        return width if width >= self.minimum_width else None

    def _on_splitter_moved(self, pos: int, index: int) -> None:
        """Persist the panel width when the user drags its left edge."""
        width = self.panel_container.width()
        if width > 0:
            self.settings.setValue(self.settings_key, width)

    def _apply_pending_width(self) -> None:
        """Apply the pending (saved or default) width once the layout settled.

        Does nothing while the panel is not visible; a later show event
        retries.
        """
        if self._pending_width is None or not self.panel_container.isVisible():
            return
        width = self._pending_width
        self._pending_width = None
        total = self.splitter.width() - self.splitter.handleWidth()
        self.splitter.setSizes([max(0, total - width), width])


class DescriptionDragHandle(QWidget):
    """Drag grip at a push-mode ``DescriptionField``'s bottom edge.

    A thin strip with a painted grip line and a vertical-resize cursor, so the
    height adjustment is visible and grabbable with the mouse. Dragging
    vertically emits ``resized`` with the field's new total height. Mouse-only
    like a splitter handle: it takes no focus, so the panel's tab order stays
    on the fields.
    """

    resized = Signal(int)
    """The parent ``DescriptionField``'s new total height in pixels."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setFixedHeight(DRAG_HANDLE_HEIGHT)
        self.setCursor(Qt.CursorShape.SizeVerCursor)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._drag_start_y: float | None = None
        self._drag_start_height = 0

    def paintEvent(self, event) -> None:
        """Paint a centered grip line in the palette's Mid color."""
        painter = QPainter(self)
        painter.setPen(self.palette().color(QPalette.ColorRole.Mid))
        y = self.height() // 2
        margin = 8
        painter.drawLine(margin, y, self.width() - margin, y)
        painter.end()

    def mousePressEvent(self, event) -> None:
        """Start a drag on left-button press, remembering the field height."""
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_start_y = event.globalPosition().y()
            self._drag_start_height = self.parent().height()
            event.accept()
        else:
            super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        """Emit the dragged height while the left button is held."""
        if self._drag_start_y is not None:
            delta = int(event.globalPosition().y() - self._drag_start_y)
            self.resized.emit(self._drag_start_height + delta)
            event.accept()
        else:
            super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        """End the drag."""
        self._drag_start_y = None
        super().mouseReleaseEvent(event)


class DescriptionField(QWidget):
    """Short-description field whose height the user drags at the bottom edge.

    In the default (buffer) mode the multi-line edit sits in a vertical
    splitter with an empty buffer pane below it, so the handle at the
    field's bottom edge resizes the field gradually in both directions and
    no pane can collapse. An adjusted height is persisted under
    ``settings_key`` and restored — deferred via a zero timer after the
    field is shown, because ``setSizes`` only scales proportionally before
    the splitter has its real geometry.

    In push mode (``push_down=True``) there is no buffer pane: a
    ``DescriptionDragHandle`` at the field's bottom edge sets the field's
    own fixed height (clamped to ``MIN_DESCRIPTION_FIELD_HEIGHT``), so
    enlarging the field pushes the content below it down — typically inside
    a scroll area. The persisted height applies immediately at construction,
    because ``setFixedHeight`` needs no settled geometry.
    """

    def __init__(
        self,
        settings: QSettings,
        settings_key: str,
        default_height: int,
        parent: QWidget | None = None,
        *,
        push_down: bool = False,
    ) -> None:
        super().__init__(parent)
        self.settings = settings
        self.settings_key = settings_key
        self.push_down = push_down
        self._pending_height = self._saved_height() or default_height

        self.label = QLabel()
        self.label.setWordWrap(True)  # longer translations wrap, not clip
        self.edit = QPlainTextEdit()

        pane = QWidget()
        pane_layout = QVBoxLayout(pane)
        pane_layout.setContentsMargins(0, 0, 0, 0)
        pane_layout.addWidget(self.label)
        pane_layout.addWidget(self.edit)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        if push_down:
            self.splitter = None  # no buffer: the field itself takes the height
            self.handle = DescriptionDragHandle(self)
            self.handle.resized.connect(self._on_handle_resized)
            layout.addWidget(pane, 1)
            layout.addWidget(self.handle)
            self.setFixedHeight(max(MIN_DESCRIPTION_FIELD_HEIGHT, self._pending_height))
            self._pending_height = None
        else:
            self.handle = None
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

    def _on_handle_resized(self, height: int) -> None:
        """Apply and persist the dragged field height (push mode only)."""
        height = max(MIN_DESCRIPTION_FIELD_HEIGHT, height)
        self.setFixedHeight(height)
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
