"""Shared UI style helpers: typographic roles and semantic color tokens.

Implements the desktop guidelines of the project-local ``qt-ui-design``
skill for this Qt Widgets app. Type sizes derive from the system font's
point size (so OS font scaling is respected) using a minor-third modular
scale, and the error color is a role-based token chosen for at least 4.5:1
contrast against the actual window background (light and dark themes).
"""
from __future__ import annotations

from PySide6.QtCore import QEvent, QObject
from PySide6.QtGui import QColor, QFont, QPalette
from PySide6.QtWidgets import QApplication, QLabel, QMessageBox, QWidget

TYPE_RATIO = 1.2
"""Minor-third modular scale ratio (the skill's pick for desktop apps)."""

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
    label.setWordWrap(True)  # long messages wrap instead of being clipped
    return label


class MessageBoxWrapFilter(QObject):
    """Application-wide event filter that makes message-box texts wrap.

    ``QMessageBox`` text labels do not wrap by default, so a long error or
    confirmation text renders on one line and overflows the dialog or screen.
    The box creates its labels internally and sets ``wordWrap`` off after
    style polish, so a stylesheet ``qproperty-wordWrap`` rule cannot reach the
    main label. This filter instead switches ``wordWrap`` on for every
    ``qt_msgbox*`` text label (except the icon label) when a message box is
    polished or shown; the box then relayouts wrapped and stays fully
    visible. Because the filter sits at the application level, statically
    created boxes (``QMessageBox.question``/``warning``/``information``/
    ``about``) are covered as well, without changing any call site.
    """

    def eventFilter(self, obj: QObject, event: QEvent) -> bool:
        """Wrap the text labels of message boxes on Polish/Show events."""
        if isinstance(obj, QMessageBox) and event.type() in (
            QEvent.Type.Polish,
            QEvent.Type.Show,
        ):
            for label in obj.findChildren(QLabel):
                name = label.objectName()
                if name.startswith("qt_msgbox") and "icon" not in name:
                    label.setWordWrap(True)
        return super().eventFilter(obj, event)
