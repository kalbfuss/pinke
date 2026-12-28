"""Shared UI style helpers: typographic roles, semantic color tokens, and the
uniform padding for all tables and trees (cells and header sections).

Implements the desktop guidelines of the project-local ``qt-ui-design``
skill for this Qt Widgets app. Type sizes derive from the system font's
point size (so OS font scaling is respected) using a minor-third modular
scale, the error color is a role-based token chosen for at least 4.5:1
contrast against the actual window background (light and dark themes), and
every columned view insets its cell contents and header labels by
``CELL_PADDING_SIDE`` px per side via ``apply_table_padding``.
"""
from __future__ import annotations

from PySide6.QtGui import QColor, QFont, QPalette
from PySide6.QtWidgets import QAbstractItemView, QApplication, QHeaderView, QLabel, QWidget

TYPE_RATIO = 1.2
"""Minor-third modular scale ratio (the skill's pick for desktop apps)."""

CELL_PADDING_SIDE = 8
"""Horizontal padding in px on each side of every table/tree cell and header section.

Applied via stylesheet rules on the view (``QAbstractItemView::item`` and
``QHeaderView::section``). ``ColumnWidths`` includes twice this value in the
content-based minimum column width, so padded cell texts and header labels
are fully shown.
"""


def apply_table_padding(view: QAbstractItemView) -> None:
    """Give a table or tree view the uniform padding: cells and header sections.

    Sets the stylesheet rules that inset every item's content and every header
    section's label by ``CELL_PADDING_SIDE`` px on the left and right (the
    rules cascade to the view's header). Called by every columned view at
    construction (``make_table``, ``ConfiguredTree``, the allocation table),
    so all tables and trees look the same.
    """
    view.setStyleSheet(
        f"QAbstractItemView::item {{ padding: 0 {CELL_PADDING_SIDE}px; }}"
        f" QHeaderView::section {{ padding: 0 {CELL_PADDING_SIDE}px; }}"
    )

ERROR_ON_LIGHT = QColor("#B00020")
"""Error token for light backgrounds (≈7.3:1 on white, ≈6.4:1 on light gray)."""

ERROR_ON_DARK = QColor("#FF8A80")
"""Error token for dark backgrounds (≈6:1 on a #2B2B2B window)."""


def _base_point_size() -> float:
    """The body type size: the system font's point size (9 pt as fallback)."""
    point_size = QApplication.font().pointSizeF()
    return point_size if point_size > 0 else 9.0


def apply_title_role(label: QLabel) -> None:
    """Apply the screen-title type role: ms(2) at Medium weight.

    Two scale steps above the body size, derived from the system font so
    large OS font settings scale the title too. Screens use at most this
    role plus the body size, within the skill's three-to-four size limit.
    """
    font = QFont(label.font())
    font.setPointSizeF(_base_point_size() * TYPE_RATIO**2)
    font.setWeight(QFont.Weight.Medium)
    label.setFont(font)


def error_color(widget: QWidget) -> QColor:
    """The semantic error token for the widget's current background.

    Picks the light-background or dark-background token by the window
    color's luminance (Rec. 601 weights), keeping at least 4.5:1 contrast
    on both light and dark desktop themes.
    """
    background = widget.palette().color(QPalette.ColorRole.Window)
    luminance = (
        0.299 * background.red() + 0.587 * background.green() + 0.114 * background.blue()
    ) / 255.0
    return ERROR_ON_DARK if luminance < 0.5 else ERROR_ON_LIGHT


def make_error_label(parent: QWidget | None = None) -> QLabel:
    """Red status line for validation errors, using the contrast-safe token.

    The message text itself is the non-color cue; the token only reinforces
    it. The color is fixed at construction (the app has no runtime theme
    switching).
    """
    label = QLabel("", parent)
    label.setStyleSheet(f"color: {error_color(label).name()}")
    return label
