"""Kivy user interface for pinke."""
from __future__ import annotations

import os
from pathlib import Path

from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.screenmanager import Screen, ScreenManager
from kivy.uix.scrollview import ScrollView
from kivy.uix.spinner import Spinner
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget

from pinke.cbs import entry_depths
from pinke.models import LineItem, Project, format_amount, line_total
from pinke.storage import Storage
from pinke.validation import ValidationError, parse_number

DB_FILENAME = "pinke.db"
ERROR_COLOR = (1, 0.3, 0.3, 1)
TOP_LEVEL_LABEL = "top level"
INDENT_WIDTH = 16


def entry_label(entry) -> str:
    """Display text of a CBS entry: code plus description when present."""
    return f"{entry.code} — {entry.description}" if entry.description else entry.code


def left_aligned_label(text: str) -> Label:
    """A label whose text is left-aligned (halign only applies with text_size)."""
    label = Label(text=text, halign="left")
    label.bind(width=lambda inst, w: setattr(inst, "text_size", (w, None)))
    return label


class ProjectListScreen(Screen):
    """Shows all projects; lets the user create, open, and delete them."""

    def __init__(self, storage: Storage, **kwargs) -> None:
        super().__init__(**kwargs)
        self.storage = storage

        self.title_label = Label(text="Projects", size_hint_y=None, height=40)
        self.empty_label = Label(text="No projects yet")
        self.list_box = BoxLayout(orientation="vertical", size_hint_y=None)
        self.list_box.bind(minimum_height=self.list_box.setter("height"))
        self.scroll = ScrollView()
        self.scroll.add_widget(self.list_box)

        self.name_input = TextInput(hint_text="Project name", multiline=False, size_hint_y=None, height=40)
        self.template_spinner = Spinner(text="", size_hint_x=None, width=120, size_hint_y=None, height=40)
        self.add_button = Button(text="Add", size_hint_y=None, height=40)
        self.add_button.bind(on_release=lambda *_: self.add_project())
        self.cbs_button = Button(text="CBS", size_hint_x=None, width=60, size_hint_y=None, height=40)
        self.cbs_button.bind(on_release=lambda *_: self.open_cbs())
        self.error_label = Label(text="", color=ERROR_COLOR, size_hint_y=None, height=30)

        bottom = BoxLayout(size_hint_y=None, height=40, spacing=8)
        bottom.add_widget(self.name_input)
        bottom.add_widget(self.template_spinner)
        bottom.add_widget(self.add_button)
        bottom.add_widget(self.cbs_button)

        root = BoxLayout(orientation="vertical", padding=8, spacing=8)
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
    """Shows one project's line items and its computed total."""

    def __init__(self, storage: Storage, **kwargs) -> None:
        super().__init__(**kwargs)
        self.storage = storage
        self.project: Project | None = None
        self._entry_codes: list[str] = []

        self.back_button = Button(text="Back", size_hint_x=None, width=90, size_hint_y=None, height=40)
        self.back_button.bind(on_release=lambda *_: self.go_back())
        self.title_label = Label(text="")
        self.template_label = Label(text="", size_hint_x=None, width=140)
        header = BoxLayout(size_hint_y=None, height=40, spacing=8)
        header.add_widget(self.back_button)
        header.add_widget(self.title_label)
        header.add_widget(self.template_label)

        self.total_label = Label(text="Total: 0.00", size_hint_y=None, height=40)
        self.items_box = BoxLayout(orientation="vertical", size_hint_y=None)
        self.items_box.bind(minimum_height=self.items_box.setter("height"))
        self.scroll = ScrollView()
        self.scroll.add_widget(self.items_box)

        self.desc_input = TextInput(hint_text="Description", multiline=False, size_hint_y=None, height=40)
        self.code_spinner = Spinner(text="", size_hint_x=None, width=150, size_hint_y=None, height=40)
        self.qty_input = TextInput(hint_text="Qty", multiline=False, size_hint_x=None, width=70, size_hint_y=None, height=40)
        self.price_input = TextInput(hint_text="Price", multiline=False, size_hint_x=None, width=90, size_hint_y=None, height=40)
        self.add_button = Button(text="Add item", size_hint_x=None, width=100, size_hint_y=None, height=40)
        self.add_button.bind(on_release=lambda *_: self.add_line_item())
        inputs = BoxLayout(size_hint_y=None, height=40, spacing=8)
        inputs.add_widget(self.desc_input)
        inputs.add_widget(self.code_spinner)
        inputs.add_widget(self.qty_input)
        inputs.add_widget(self.price_input)
        inputs.add_widget(self.add_button)

        self.error_label = Label(text="", color=ERROR_COLOR, size_hint_y=None, height=30)

        root = BoxLayout(orientation="vertical", padding=8, spacing=8)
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
        self.items_box.clear_widgets()
        for item in self.storage.line_items_for_project(self.project.id):
            self.items_box.add_widget(self._item_row(item))
        self.total_label.text = f"Total: {format_amount(self.storage.project_total(self.project.id))}"

    def _item_row(self, item: LineItem) -> BoxLayout:
        row = BoxLayout(size_hint_y=None, height=40, spacing=8)
        row.add_widget(
            Label(
                text=f"{item.cbs_code} {item.description} - {item.quantity:g} x "
                f"{format_amount(item.unit_price)} = {format_amount(line_total(item))}"
            )
        )
        delete_btn = Button(text="Delete", size_hint_x=None, width=90)
        delete_btn.bind(on_release=lambda *_args, i=item: self.delete_line_item(i))
        row.add_widget(delete_btn)
        return row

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
    """Manages CBS templates (Kostenstrukturplan): list, create, delete."""

    def __init__(self, storage: Storage, **kwargs) -> None:
        super().__init__(**kwargs)
        self.storage = storage

        self.back_button = Button(text="Back", size_hint_x=None, width=90, size_hint_y=None, height=40)
        self.back_button.bind(on_release=lambda *_: self.go_back())
        self.title_label = Label(text="CBS templates", size_hint_y=None, height=40)
        header = BoxLayout(size_hint_y=None, height=40, spacing=8)
        header.add_widget(self.back_button)
        header.add_widget(self.title_label)

        self.list_box = BoxLayout(orientation="vertical", size_hint_y=None)
        self.list_box.bind(minimum_height=self.list_box.setter("height"))
        self.scroll = ScrollView()
        self.scroll.add_widget(self.list_box)

        self.name_input = TextInput(hint_text="Template name", multiline=False, size_hint_y=None, height=40)
        self.add_button = Button(text="Add", size_hint_x=None, width=90, size_hint_y=None, height=40)
        self.add_button.bind(on_release=lambda *_: self.add_template())
        self.error_label = Label(text="", color=ERROR_COLOR, size_hint_y=None, height=30)

        bottom = BoxLayout(size_hint_y=None, height=40, spacing=8)
        bottom.add_widget(self.name_input)
        bottom.add_widget(self.add_button)

        root = BoxLayout(orientation="vertical", padding=8, spacing=8)
        root.add_widget(header)
        root.add_widget(self.scroll)
        root.add_widget(self.error_label)
        root.add_widget(bottom)
        self.add_widget(root)

    def refresh(self) -> None:
        self.list_box.clear_widgets()
        for template in self.storage.list_templates():
            row = BoxLayout(size_hint_y=None, height=40, spacing=8)
            open_btn = Button(text=template.name + (" (built-in)" if template.is_builtin else ""))
            open_btn.bind(
                on_release=lambda *_args, t=template: self.open_template(t)
            )
            delete_btn = Button(text="Delete", size_hint_x=None, width=90)
            delete_btn.bind(
                on_release=lambda *_args, t=template: self.delete_template(t)
            )
            row.add_widget(open_btn)
            row.add_widget(delete_btn)
            self.list_box.add_widget(row)

    def add_template(self) -> None:
        try:
            self.storage.create_template(self.name_input.text)
        except ValidationError as exc:
            self.error_label.text = str(exc)
            return
        self.name_input.text = ""
        self.error_label.text = ""
        self.refresh()

    def delete_template(self, template) -> None:
        try:
            self.storage.delete_template(template.id)
        except ValidationError as exc:
            self.error_label.text = str(exc)
            return
        self.error_label.text = ""
        self.refresh()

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
    """Edits the entries (code + description) of one CBS template."""

    def __init__(self, storage: Storage, **kwargs) -> None:
        super().__init__(**kwargs)
        self.storage = storage
        self.template = None
        self._parent_ids: list[int | None] = [None]

        self.back_button = Button(text="Back", size_hint_x=None, width=90, size_hint_y=None, height=40)
        self.back_button.bind(on_release=lambda *_: self.go_back())
        self.title_label = Label(text="", size_hint_y=None, height=40)
        header = BoxLayout(size_hint_y=None, height=40, spacing=8)
        header.add_widget(self.back_button)
        header.add_widget(self.title_label)

        self.list_box = BoxLayout(orientation="vertical", size_hint_y=None)
        self.list_box.bind(minimum_height=self.list_box.setter("height"))
        self.scroll = ScrollView()
        self.scroll.add_widget(self.list_box)

        self.rename_input = TextInput(hint_text="Template name", multiline=False, size_hint_y=None, height=40)
        self.rename_button = Button(text="Rename", size_hint_x=None, width=90, size_hint_y=None, height=40)
        self.rename_button.bind(on_release=lambda *_: self.rename_template())
        rename_row = BoxLayout(size_hint_y=None, height=40, spacing=8)
        rename_row.add_widget(self.rename_input)
        rename_row.add_widget(self.rename_button)

        self.code_input = TextInput(hint_text="Code", multiline=False, size_hint_x=None, width=80, size_hint_y=None, height=40)
        self.desc_input = TextInput(hint_text="Description", multiline=False, size_hint_y=None, height=40)
        self.parent_spinner = Spinner(text=TOP_LEVEL_LABEL, size_hint_x=None, width=170, size_hint_y=None, height=40)
        self.add_button = Button(text="Add entry", size_hint_x=None, width=100, size_hint_y=None, height=40)
        self.add_button.bind(on_release=lambda *_: self.add_entry())
        inputs = BoxLayout(size_hint_y=None, height=40, spacing=8)
        inputs.add_widget(self.code_input)
        inputs.add_widget(self.desc_input)
        inputs.add_widget(self.parent_spinner)
        inputs.add_widget(self.add_button)

        self.error_label = Label(text="", color=ERROR_COLOR, size_hint_y=None, height=30)

        root = BoxLayout(orientation="vertical", padding=8, spacing=8)
        root.add_widget(header)
        root.add_widget(self.scroll)
        root.add_widget(rename_row)
        root.add_widget(self.error_label)
        root.add_widget(inputs)
        self.add_widget(root)

    def open_template(self, template) -> None:
        self.template = template
        self.title_label.text = template.name
        self.rename_input.text = template.name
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
        self.list_box.clear_widgets()
        for entry in entries:
            depth = depths.get(entry.id, 0)
            row = BoxLayout(size_hint_y=None, height=40, spacing=8)
            if depth:
                row.add_widget(Widget(size_hint_x=None, width=depth * INDENT_WIDTH))
            row.add_widget(left_aligned_label(entry_label(entry)))
            delete_btn = Button(text="Delete", size_hint_x=None, width=90)
            delete_btn.bind(on_release=lambda *_args, e=entry: self.delete_entry(e))
            row.add_widget(delete_btn)
            self.list_box.add_widget(row)

    def selected_parent_id(self) -> int | None:
        values = list(self.parent_spinner.values)
        if self.parent_spinner.text in values:
            return self._parent_ids[values.index(self.parent_spinner.text)]
        return None

    def add_entry(self) -> None:
        if self.template is None:
            return
        try:
            self.storage.add_entry(
                self.template.id,
                self.code_input.text,
                self.desc_input.text,
                self.selected_parent_id(),
            )
        except ValidationError as exc:
            self.error_label.text = str(exc)
            return
        self.code_input.text = ""
        self.desc_input.text = ""
        self.error_label.text = ""
        self.refresh()

    def delete_entry(self, entry) -> None:
        self.storage.delete_entry(entry.id)
        self.error_label.text = ""
        self.refresh()

    def rename_template(self) -> None:
        if self.template is None:
            return
        updated = self.storage.rename_template(self.template.id, self.rename_input.text)
        if updated is None:
            return
        self.template = updated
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
