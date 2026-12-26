"""Friendly modern theme for the pinke Kivy UI: palette and view helpers.

All screens build their chrome (app bar with dropdown menus, toolbar, tables)
from these helpers so the look stays consistent and is defined in one place.
"""
from __future__ import annotations

from kivy.graphics import Color, Rectangle
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.dropdown import DropDown
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label

# Light, friendly palette.
BACKGROUND = (0.96, 0.965, 0.98, 1.0)
SURFACE = (1.0, 1.0, 1.0, 1.0)
PRIMARY = (0.29, 0.42, 0.97, 1.0)
ACCENT = (1.0, 0.69, 0.13, 1.0)
TEXT = (0.12, 0.14, 0.19, 1.0)
HEADER_BG = (0.16, 0.19, 0.28, 1.0)
HEADER_TEXT = (1.0, 1.0, 1.0, 1.0)
SELECTED_COLOR = (0.35, 0.55, 0.85, 1.0)
ERROR_COLOR = (1.0, 0.3, 0.3, 1.0)

BAR_HEIGHT = 40
ROW_HEIGHT = 40
INDENT_WIDTH = 16


def with_background(widget, color):
    """Fill a widget's canvas with a flat background color."""
    with widget.canvas.before:
        Color(*color)
        rect = Rectangle(pos=widget.pos, size=widget.size)
    widget.bind(pos=lambda w, p: setattr(rect, "pos", p))
    widget.bind(size=lambda w, s: setattr(rect, "size", s))
    return widget


def _bind_left_align(widget):
    """Make halign='left' effective (Kivy needs text_size bound to the width)."""
    widget.halign = "left"
    widget.bind(width=lambda inst, w: setattr(inst, "text_size", (w, None)))
    return widget


def styled_button(text, on_release=None, width=90, color=PRIMARY, text_color=HEADER_TEXT) -> Button:
    """Flat colored button used in the app bar, toolbar, and table action cells."""
    btn = Button(
        text=text,
        size_hint_x=None,
        width=width,
        size_hint_y=None,
        height=BAR_HEIGHT,
        background_normal="",
        background_color=color,
        color=text_color,
    )
    if on_release is not None:
        btn.bind(on_release=on_release)
    return btn


def cell_label(text: str) -> Label:
    """Left-aligned plain table cell."""
    return _bind_left_align(Label(text=text, color=TEXT))


def cell_button(text: str, on_release) -> Button:
    """Left-aligned selectable table cell (flat surface color)."""
    btn = Button(text=text, background_normal="", background_color=SURFACE, color=TEXT)
    btn.bind(on_release=on_release)
    return _bind_left_align(btn)


def make_app_bar(menus: dict[str, list[tuple[str, object]]]) -> BoxLayout:
    """Top app bar: app title plus one dropdown menu button per menu.

    ``menus`` maps a menu name (File, CBS, Help, ...) to a list of
    ``(action label, callback)`` pairs. The created dropdowns are exposed as
    ``bar.dropdowns`` for tests and inspection.
    """
    bar = with_background(
        BoxLayout(size_hint_y=None, height=BAR_HEIGHT, spacing=4, padding=(8, 0, 8, 0)),
        HEADER_BG,
    )
    bar.add_widget(Label(text="pinke", bold=True, color=HEADER_TEXT, size_hint_x=None, width=60))
    dropdowns = {}
    for name, actions in menus.items():
        dropdown = DropDown()
        for label, callback in actions:
            action_btn = styled_button(
                label,
                lambda *_a, cb=callback, dd=dropdown: (dd.dismiss(), cb()),
                width=150,
                color=SURFACE,
                text_color=TEXT,
            )
            action_btn.size_hint_x = None
            action_btn.size_hint_y = None
            action_btn.height = ROW_HEIGHT
            dropdown.add_widget(action_btn)
        menu_btn = styled_button(name, None, width=70, color=(1, 1, 1, 0.12), text_color=HEADER_TEXT)
        menu_btn.bind(on_release=lambda *_a, dd=dropdown, mb=menu_btn: dd.open(mb))
        dropdown.bind(on_dismiss=lambda *_a, mb=menu_btn: setattr(mb, "background_color", (1, 1, 1, 0.12)))
        dropdowns[name] = dropdown
        bar.add_widget(menu_btn)
    bar.dropdowns = dropdowns
    return bar


def make_toolbar(actions: list[tuple[str, object, int]]) -> BoxLayout:
    """Toolbar row below the app bar with the screen's primary action buttons.

    ``actions`` is a list of ``(label, callback, width)``; each button appears
    exactly once.
    """
    bar = BoxLayout(size_hint_y=None, height=BAR_HEIGHT, spacing=4, padding=(8, 0, 8, 0))
    for label, callback, width in actions:
        bar.add_widget(styled_button(label, lambda *_a, cb=callback: cb(), width=width))
    return bar


class Table(GridLayout):
    """A grid table with a bold header row; data rows are added as cell lists."""

    def __init__(self, headers: list[str], weights: list[float], **kwargs) -> None:
        kwargs.setdefault("spacing", 4)
        kwargs.setdefault("size_hint_y", None)
        super().__init__(cols=len(headers), **kwargs)
        self.bind(minimum_height=self.setter("height"))
        self.weights = list(weights)
        for text, weight in zip(headers, self.weights):
            header = _bind_left_align(
                Label(
                    text=text,
                    bold=True,
                    color=TEXT,
                    size_hint_x=weight,
                    size_hint_y=None,
                    height=ROW_HEIGHT,
                )
            )
            self.add_widget(header)

    def add_row(self, cells: list) -> list:
        """Append a data row and return its cells (for later highlighting)."""
        for cell, weight in zip(cells, self.weights):
            cell.size_hint_x = weight
            cell.size_hint_y = None
            cell.height = ROW_HEIGHT
            self.add_widget(cell)
        return cells

    def clear_rows(self) -> None:
        """Remove all data rows, keeping the header row."""
        header_count = len(self.weights)
        while len(self.children) > header_count:
            self.remove_widget(self.children[0])
