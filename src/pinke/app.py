"""Kivy user interface for pinke."""
from __future__ import annotations

import os
from pathlib import Path

from kivy.app import App
from kivy.core.window import Window
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.screenmanager import Screen, ScreenManager
from kivy.uix.scrollview import ScrollView
from kivy.uix.spinner import Spinner
from kivy.uix.textinput import TextInput

from pinke.cbs import entry_depths
from pinke.models import LineItem, Project, format_amount, line_total
from pinke.storage import Storage
from pinke.theme import (
    BACKGROUND,
    ERROR_COLOR,
    INDENT_WIDTH,
    SELECTED_COLOR,
    SURFACE,
    TEXT,
    Table,
    cell_button,
    cell_label,
    make_app_bar,
    make_toolbar,
    styled_button,
)
from pinke.validation import ValidationError, parse_number

DB_FILENAME = "pinke.db"
TOP_LEVEL_LABEL = "top level"


def entry_label(entry) -> str:
    """Display text of a CBS entry: code plus description when present."""
    return f"{entry.code} — {entry.description}" if entry.description else entry.code


def build_app_bar(screen) -> BoxLayout:
    """App bar with the app title and the File / CBS / Help dropdown menus."""

    def goto(name):
        def _go():
            manager = screen.manager
            if manager is None:
                return
            manager.get_screen(name).refresh()
            manager.current = name

        return _go

    def new_project():
        manager = screen.manager
        if manager is None:
            return
        list_screen = manager.get_screen("list")
        list_screen.refresh()
        manager.current = "list"
        list_screen.name_input.focus = True

    def quit_app():
        App.get_running_app().stop()

    def about():
        popup = Popup(
            title="About pinke",
            content=Label(text="pinke 0.1.0\nProject cost estimation software"),
            size_hint=(0.6, 0.4),
        )
        popup.open()

    return make_app_bar(
        {
            "File": [("New project", new_project), ("Quit", quit_app)],
            "CBS": [("CBS templates", goto("cbs"))],
            "Help": [("About", about)],
        }
    )


class ProjectListScreen(Screen):
    """Project list with app bar, toolbar, and the new-project form."""

    def __init__(self, storage: Storage, **kwargs) -> None:
        super().__init__(**kwargs)
        self.storage = storage
        self.app_bar = build_app_bar(self)
        self.toolbar = make_toolbar(
            [
                ("Add project", self.add_project, 110),
                ("CBS templates", self.open_cbs, 130),
            ]
        )

        self.title_label = Label(text="Projects", size_hint_y=None, height=40)
        self.empty_label = Label(text="No projects yet")
        self.list_box = BoxLayout(orientation="vertical", size_hint_y=None)
        self.list_box.bind(minimum_height=self.list_box.setter("height"))
        self.scroll = ScrollView()
        self.scroll.add_widget(self.list_box)

        self.name_input = TextInput(hint_text="Project name", multiline=False, size_hint_y=None, height=40)
        self.template_spinner = Spinner(text="", size_hint_x=None, width=120, size_hint_y=None, height=40)
        self.error_label = Label(text="", color=ERROR_COLOR, size_hint_y=None, height=30)

        bottom = BoxLayout(size_hint_y=None, height=40, spacing=8)
        bottom.add_widget(self.name_input)
        bottom.add_widget(self.template_spinner)

        root = BoxLayout(orientation="vertical", padding=8, spacing=8)
        root.add_widget(self.app_bar)
        root.add_widget(self.toolbar)
        root.add_widget(self.title_label)
        root.add_widget(self.scroll)
        root.add_widget(self.error_label)
        root.add_widget(bottom)
        self.add_widget(root)

    def refresh(self) -> None:
        self.templates = sorted(
            self.storage.list_templates(),
            key=lambda t: (not t.is_builtin, t.name, t.id or 0),
        )
        names = [t.name for t in self.templates]
        self.template_spinner.values = names
        if names and self.template_spinner.text not in names:
            self.template_spinner.text = names[0]
        self.list_box.clear_widgets()
        projects = self.storage.list_projects()
        if not projects:
            self.list_box.add_widget(self.empty_label)
            return
        for project in projects:
            row = BoxLayout(size_hint_y=None, height=40, spacing=8)
            open_btn = Button(text=project.name)
            open_btn.bind(on_release=lambda *_args, p=project: self.open_project(p))
            delete_btn = Button(text="Delete", size_hint_x=None, width=90)
            delete_btn.bind(on_release=lambda *_args, p=project: self.ask_delete(p))
            row.add_widget(open_btn)
            row.add_widget(delete_btn)
            self.list_box.add_widget(row)

    def selected_template_id(self) -> int | None:
        for template in getattr(self, "templates", []):
            if template.name == self.template_spinner.text:
                return template.id
        return None

    def add_project(self) -> None:
        try:
            self.storage.create_project(
                self.name_input.text, self.selected_template_id()
            )
        except ValidationError as exc:
            self.error_label.text = str(exc)
            return
        self.name_input.text = ""
        self.error_label.text = ""
        self.refresh()

    def open_cbs(self) -> None:
        manager = self.manager
        if manager is None:
            return
        manager.get_screen("cbs").refresh()
        manager.current = "cbs"

    def open_project(self, project: Project) -> None:
        manager = self.manager
        if manager is None:
            return
        detail = manager.get_screen("detail")
        detail.open_project(project)
        manager.current = "detail"

    def ask_delete(self, project: Project) -> None:
        content = BoxLayout(orientation="vertical", spacing=8, padding=8)
        content.add_widget(
            Label(text=f'Delete "{project.name}" and all its line items?')
        )
        buttons = BoxLayout(size_hint_y=None, height=40, spacing=8)
        yes = Button(text="Yes")
        no = Button(text="Cancel")
        buttons.add_widget(yes)
        buttons.add_widget(no)
        content.add_widget(buttons)
        popup = Popup(title="Delete project", content=content, size_hint=(0.8, 0.4))
        yes.bind(on_release=lambda *_: (popup.dismiss(), self.delete_project(project)))
        no.bind(on_release=lambda *_: popup.dismiss())
        popup.open()

    def delete_project(self, project: Project) -> None:
        self.storage.delete_project(project.id)
        self.refresh()


class ProjectDetailScreen(Screen):
    """Project detail: line items in a table, the total, and the add-item form."""

    def __init__(self, storage: Storage, **kwargs) -> None:
        super().__init__(**kwargs)
        self.storage = storage
        self.project: Project | None = None
        self._entry_codes: list[str] = []
        self.app_bar = build_app_bar(self)
        self.toolbar = make_toolbar(
            [
                ("Back", self.go_back, 70),
                ("Add item", self.add_line_item, 90),
            ]
        )

        self.title_label = Label(text="", size_hint_y=None, height=40)
        self.template_label = Label(text="", size_hint_x=None, width=140)
        header = BoxLayout(size_hint_y=None, height=40, spacing=8)
        header.add_widget(self.title_label)
        header.add_widget(self.template_label)

        self.total_label = Label(text="Total: 0.00", size_hint_y=None, height=40)
        self.items_table = Table(
            ["CBS code", "Description", "Qty", "Unit price", "Total", ""],
            [0.12, 1.0, 0.08, 0.10, 0.10, 0.08],
        )
        self.scroll = ScrollView()
        self.scroll.add_widget(self.items_table)

        self.desc_input = TextInput(hint_text="Description", multiline=False, size_hint_y=None, height=40)
        self.code_spinner = Spinner(text="", size_hint_x=None, width=150, size_hint_y=None, height=40)
        self.qty_input = TextInput(hint_text="Qty", multiline=False, size_hint_x=None, width=70, size_hint_y=None, height=40)
        self.price_input = TextInput(hint_text="Price", multiline=False, size_hint_x=None, width=90, size_hint_y=None, height=40)
        inputs = BoxLayout(size_hint_y=None, height=40, spacing=8)
        inputs.add_widget(self.desc_input)
        inputs.add_widget(self.code_spinner)
        inputs.add_widget(self.qty_input)
        inputs.add_widget(self.price_input)

        self.error_label = Label(text="", color=ERROR_COLOR, size_hint_y=None, height=30)

        root = BoxLayout(orientation="vertical", padding=8, spacing=8)
        root.add_widget(self.app_bar)
        root.add_widget(self.toolbar)
        root.add_widget(header)
        root.add_widget(self.total_label)
        root.add_widget(self.scroll)
        root.add_widget(self.error_label)
        root.add_widget(inputs)
        self.add_widget(root)

    def open_project(self, project: Project) -> None:
        self.project = project
        self.title_label.text = project.name
        template = self.storage.get_template(project.cbs_template_id)
        self.template_label.text = template.name if template else ""
        self.error_label.text = ""
        self.refresh()

    def refresh(self) -> None:
        if self.project is None:
            return
        template = self.storage.get_template(self.project.cbs_template_id)
        entries = self.storage.entries_for_template(template.id) if template else []
        depths = entry_depths(entries)
        self._entry_codes = [entry.code for entry in entries]
        self.code_spinner.values = [
            "    " * depths.get(entry.id, 0) + entry_label(entry) for entry in entries
        ]
        if self._entry_codes and self.code_spinner.text not in self.code_spinner.values:
            self.code_spinner.text = self.code_spinner.values[0]
        self.items_table.clear_rows()
        for item in self.storage.line_items_for_project(self.project.id):
            self.items_table.add_row(self._item_cells(item))
        self.total_label.text = f"Total: {format_amount(self.storage.project_total(self.project.id))}"

    def _item_cells(self, item: LineItem) -> list:
        """One table row for a line item: code, description, qty, price, total, delete."""
        delete_btn = styled_button(
            "Delete",
            lambda *_a, i=item: self.delete_line_item(i),
            width=70,
            color=SURFACE,
            text_color=TEXT,
        )
        return [
            cell_label(item.cbs_code),
            cell_label(item.description),
            cell_label(f"{item.quantity:g}"),
            cell_label(format_amount(item.unit_price)),
            cell_label(format_amount(line_total(item))),
            delete_btn,
        ]

    def selected_code(self) -> str:
        values = list(self.code_spinner.values)
        if self.code_spinner.text in values:
            index = values.index(self.code_spinner.text)
            return self._entry_codes[index]
        return self._entry_codes[0] if self._entry_codes else ""

    def add_line_item(self) -> None:
        if self.project is None:
            return
        try:
            quantity = parse_number(self.qty_input.text, "quantity")
            price = parse_number(self.price_input.text, "unit price")
            self.storage.add_line_item(
                self.project.id, self.desc_input.text, quantity, price,
                self.selected_code(),
            )
        except ValidationError as exc:
            self.error_label.text = str(exc)
            return
        self.desc_input.text = ""
        self.qty_input.text = ""
        self.price_input.text = ""
        self.error_label.text = ""
        self.refresh()

    def delete_line_item(self, item: LineItem) -> None:
        self.storage.delete_line_item(item.id)
        self.refresh()

    def go_back(self) -> None:
        manager = self.manager
        if manager is None:
            return
        manager.get_screen("list").refresh()
        manager.current = "list"


class CbsManagerScreen(Screen):
    """Template overview: CBS templates as a selectable table, actions in the toolbar."""

    def __init__(self, storage: Storage, **kwargs) -> None:
        super().__init__(**kwargs)
        self.storage = storage
        self._selected_id: int | None = None
        self.app_bar = build_app_bar(self)
        self.toolbar = make_toolbar(
            [
                ("New", self.new_template, 60),
                ("Rename", self.rename_selected, 70),
                ("Open", self.open_selected, 60),
                ("Delete", self.delete_selected, 70),
            ]
        )

        self.back_button = styled_button("Back", lambda *_: self.go_back(), width=70, color=SURFACE, text_color=TEXT)
        self.title_label = Label(text="CBS templates", size_hint_y=None, height=40)
        header = BoxLayout(size_hint_y=None, height=40, spacing=8)
        header.add_widget(self.back_button)
        header.add_widget(self.title_label)

        self.templates_table = Table(["Template", "Kind"], [1.0, 0.15])
        self.scroll = ScrollView()
        self.scroll.add_widget(self.templates_table)

        self.name_input = TextInput(hint_text="Template name", multiline=False, size_hint_y=None, height=40)
        self.error_label = Label(text="", color=ERROR_COLOR, size_hint_y=None, height=30)

        bottom = BoxLayout(size_hint_y=None, height=40, spacing=8)
        bottom.add_widget(self.name_input)

        root = BoxLayout(orientation="vertical", padding=8, spacing=8)
        root.add_widget(self.app_bar)
        root.add_widget(self.toolbar)
        root.add_widget(header)
        root.add_widget(self.scroll)
        root.add_widget(self.error_label)
        root.add_widget(bottom)
        self.add_widget(root)

    def refresh(self) -> None:
        self.templates_table.clear_rows()
        for template in self.storage.list_templates():
            name_btn = cell_button(
                template.name + (" (built-in)" if template.is_builtin else ""),
                lambda *_args, t=template: self.select_template(t),
            )
            kind = cell_label("built-in" if template.is_builtin else "user")
            cells = self.templates_table.add_row([name_btn, kind])
            if template.id == self._selected_id:
                for cell in cells:
                    cell.background_color = SELECTED_COLOR

    def select_template(self, template) -> None:
        """Select a template row and show its name in the input."""
        self._selected_id = template.id
        self.name_input.text = template.name
        self.error_label.text = ""
        self.refresh()

    def _selected_template(self):
        if self._selected_id is None:
            return None
        return self.storage.get_template(self._selected_id)

    def new_template(self) -> None:
        try:
            template = self.storage.create_template(self.name_input.text)
        except ValidationError as exc:
            self.error_label.text = str(exc)
            return
        self.name_input.text = ""
        self.error_label.text = ""
        self._selected_id = template.id
        self.refresh()

    def rename_selected(self) -> None:
        template = self._selected_template()
        if template is None:
            self.error_label.text = "select a template first"
            return
        try:
            updated = self.storage.rename_template(template.id, self.name_input.text)
        except ValidationError as exc:
            self.error_label.text = str(exc)
            return
        if updated is None:
            return
        self._selected_id = updated.id
        self.name_input.text = updated.name
        self.error_label.text = ""
        self.refresh()

    def delete_selected(self) -> None:
        template = self._selected_template()
        if template is None:
            self.error_label.text = "select a template first"
            return
        try:
            self.storage.delete_template(template.id)
        except ValidationError as exc:
            self.error_label.text = str(exc)
            return
        self._selected_id = None
        self.name_input.text = ""
        self.error_label.text = ""
        self.refresh()

    def open_selected(self) -> None:
        template = self._selected_template()
        if template is None:
            self.error_label.text = "select a template first"
            return
        self.open_template(template)

    def open_template(self, template) -> None:
        manager = self.manager
        if manager is None:
            return
        entries_screen = manager.get_screen("cbs_entries")
        entries_screen.open_template(template)
        manager.current = "cbs_entries"

    def go_back(self) -> None:
        manager = self.manager
        if manager is None:
            return
        manager.get_screen("list").refresh()
        manager.current = "list"


class CbsEntriesScreen(Screen):
    """Selection-based editor for the entries of one CBS template.

    The entries are a selectable table; the selected entry's details appear in
    the form below the list, and the toolbar buttons (Add, Save, Up, Down, In,
    Out, Delete) apply to the selection.
    """

    def __init__(self, storage: Storage, **kwargs) -> None:
        super().__init__(**kwargs)
        self.storage = storage
        self.template = None
        self._selected_id: int | None = None
        self._parent_ids: list[int | None] = [None]
        self.app_bar = build_app_bar(self)
        self.toolbar = make_toolbar(
            [
                ("Back", self.go_back, 60),
                ("Add", self.add_entry, 60),
                ("Save", self.save_entry, 60),
                ("Up", lambda: self.move_selected(-1), 45),
                ("Down", lambda: self.move_selected(1), 55),
                ("In", self.indent_selected, 40),
                ("Out", self.outdent_selected, 45),
                ("Delete", self.delete_selected, 65),
            ]
        )

        self.title_label = Label(text="", size_hint_y=None, height=40)
        header = BoxLayout(size_hint_y=None, height=40, spacing=8)
        header.add_widget(self.title_label)

        self.entries_table = Table(["Code", "Description"], [0.2, 1.0])
        self.scroll = ScrollView()
        self.scroll.add_widget(self.entries_table)

        self.error_label = Label(text="", color=ERROR_COLOR, size_hint_y=None, height=30)

        # detail form below the list: shows the selected entry (blank for a new one)
        self.code_input = TextInput(hint_text="Code", multiline=False, size_hint_x=None, width=80, size_hint_y=None, height=40)
        self.desc_input = TextInput(hint_text="Description", multiline=False, size_hint_y=None, height=40)
        self.parent_spinner = Spinner(text=TOP_LEVEL_LABEL, size_hint_x=None, width=170, size_hint_y=None, height=40)
        form = BoxLayout(size_hint_y=None, height=40, spacing=8)
        form.add_widget(self.code_input)
        form.add_widget(self.desc_input)
        form.add_widget(self.parent_spinner)

        root = BoxLayout(orientation="vertical", padding=8, spacing=8)
        root.add_widget(self.app_bar)
        root.add_widget(self.toolbar)
        root.add_widget(header)
        root.add_widget(self.scroll)
        root.add_widget(self.error_label)
        root.add_widget(form)
        self.add_widget(root)

    def open_template(self, template) -> None:
        self.template = template
        self._selected_id = None
        self.title_label.text = template.name
        self.error_label.text = ""
        self.refresh()

    def refresh(self) -> None:
        if self.template is None:
            return
        self.template = self.storage.get_template(self.template.id)
        if self.template is None:
            return
        self.title_label.text = self.template.name
        entries = self.storage.entries_for_template(self.template.id)
        depths = entry_depths(entries)
        self._parent_ids = [None] + [entry.id for entry in entries]
        self.parent_spinner.values = [TOP_LEVEL_LABEL] + [
            entry_label(entry) for entry in entries
        ]
        if self.parent_spinner.text not in self.parent_spinner.values:
            self.parent_spinner.text = TOP_LEVEL_LABEL
        if self._selected_id not in {entry.id for entry in entries}:
            self._selected_id = None
            self.clear_form()
        self.entries_table.clear_rows()
        for entry in entries:
            depth = depths.get(entry.id, 0)
            code_btn = cell_button(entry.code, lambda *_a, e=entry: self.select_entry(e))
            code_btn.padding = (depth * INDENT_WIDTH, 0, 0, 0)
            desc_btn = cell_button(entry.description, lambda *_a, e=entry: self.select_entry(e))
            cells = self.entries_table.add_row([code_btn, desc_btn])
            if entry.id == self._selected_id:
                for cell in cells:
                    cell.background_color = SELECTED_COLOR

    def select_entry(self, entry) -> None:
        """Select an entry row and show its details in the form below the list."""
        self._selected_id = entry.id
        self._fill_form(entry)
        self.error_label.text = ""
        self.refresh()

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
            self.error_label.text = "select an entry first"
        return entry

    def _fill_form(self, entry) -> None:
        """Load an entry's code, description, and parent into the detail form."""
        self.code_input.text = entry.code
        self.desc_input.text = entry.description
        parent_label = TOP_LEVEL_LABEL
        if entry.parent_id is not None:
            for candidate in self.storage.entries_for_template(self.template.id):
                if candidate.id == entry.parent_id:
                    parent_label = entry_label(candidate)
                    break
        if parent_label in self.parent_spinner.values:
            self.parent_spinner.text = parent_label

    def clear_form(self) -> None:
        self.code_input.text = ""
        self.desc_input.text = ""
        if TOP_LEVEL_LABEL in self.parent_spinner.values:
            self.parent_spinner.text = TOP_LEVEL_LABEL

    def selected_parent_id(self) -> int | None:
        values = list(self.parent_spinner.values)
        if self.parent_spinner.text in values:
            return self._parent_ids[values.index(self.parent_spinner.text)]
        return None

    def add_entry(self) -> None:
        """Insert a new entry from the detail form, then select it."""
        if self.template is None:
            return
        try:
            entry = self.storage.add_entry(
                self.template.id,
                self.code_input.text,
                self.desc_input.text,
                self.selected_parent_id(),
            )
        except ValidationError as exc:
            self.error_label.text = str(exc)
            return
        self.error_label.text = ""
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
                self.code_input.text,
                self.desc_input.text,
                self.selected_parent_id(),
            )
        except ValidationError as exc:
            self.error_label.text = str(exc)
            return
        self.error_label.text = ""
        self._selected_id = updated.id
        self.refresh()

    def move_selected(self, direction: int) -> None:
        entry = self._require_selection()
        if entry is None:
            return
        self.storage.move_entry(entry.id, direction)
        self.error_label.text = ""
        self.refresh()

    def indent_selected(self) -> None:
        entry = self._require_selection()
        if entry is None:
            return
        self.storage.indent_entry(entry.id)
        self.error_label.text = ""
        self.refresh()

    def outdent_selected(self) -> None:
        entry = self._require_selection()
        if entry is None:
            return
        self.storage.outdent_entry(entry.id)
        self.error_label.text = ""
        self.refresh()

    def delete_selected(self) -> None:
        entry = self._require_selection()
        if entry is None:
            return
        self.storage.delete_entry(entry.id)
        self._selected_id = None
        self.error_label.text = ""
        self.refresh()

    def go_back(self) -> None:
        manager = self.manager
        if manager is None:
            return
        manager.get_screen("cbs").refresh()
        manager.current = "cbs"


class PinkeApp(App):
    """pinke application: project list plus project detail screens."""

    def __init__(self, db_path: str | Path | None = None, **kwargs) -> None:
        super().__init__(**kwargs)
        if db_path is None:
            db_path = os.path.join(self.user_data_dir, DB_FILENAME)
        self.db_path = str(db_path)
        self.storage: Storage | None = None

    def build(self) -> ScreenManager:
        Window.clearcolor = BACKGROUND
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self.storage = Storage(self.db_path)
        manager = ScreenManager()
        list_screen = ProjectListScreen(self.storage, name="list")
        detail_screen = ProjectDetailScreen(self.storage, name="detail")
        cbs_screen = CbsManagerScreen(self.storage, name="cbs")
        cbs_entries_screen = CbsEntriesScreen(self.storage, name="cbs_entries")
        manager.add_widget(list_screen)
        manager.add_widget(detail_screen)
        manager.add_widget(cbs_screen)
        manager.add_widget(cbs_entries_screen)
        list_screen.refresh()
        return manager

    def on_stop(self) -> None:
        if self.storage is not None:
            self.storage.close()


def main() -> None:
    PinkeApp().run()
