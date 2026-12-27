"""Tests for the shared UI style helpers in pinke.uistyle."""
from PySide6.QtGui import QColor, QFont, QPalette
from PySide6.QtWidgets import QApplication, QLabel

from pinke.uistyle import (
    ERROR_ON_DARK,
    ERROR_ON_LIGHT,
    apply_title_role,
    error_color,
    make_error_label,
)


def test_error_label_uses_the_contrast_safe_token(qapp):
    """The error label styles with the semantic token, not raw red."""
    label = make_error_label()
    assert ERROR_ON_LIGHT.name() in label.styleSheet()
    assert "red" not in label.styleSheet()


def test_error_color_follows_the_background_luminance(qapp):
    """Light windows get the dark token, dark windows the light token."""
    light = QLabel()
    assert error_color(light) == ERROR_ON_LIGHT

    dark = QLabel()
    palette = dark.palette()
    palette.setColor(QPalette.ColorRole.Window, QColor("#2B2B2B"))
    dark.setPalette(palette)
    assert error_color(dark) == ERROR_ON_DARK


def test_title_role_is_larger_than_body(qapp):
    """The title role derives a larger, medium-weight font from the system font."""
    label = QLabel("Title")
    apply_title_role(label)
    base = QApplication.font().pointSizeF()
    assert base > 0
    assert label.font().pointSizeF() > base
    assert label.font().weight() == QFont.Weight.Medium
