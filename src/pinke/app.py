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
from kivy.uix.textinput import TextInput

from pinke.models import LineItem, Project, format_amount, line_total
from pinke.storage import Storage
from pinke.validation import ValidationError, parse_number

DB_FILENAME = "pinke.db"
ERROR_COLOR = (1, 0.3, 0.3, 1)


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
        self.add_button = Button(text="Add", size_hint_y=None, height=40)
        self.add_button.bind(on_release=lambda *_: self.add_project())
        self.error_label = Label(text="", color=ERROR_COLOR, size_hint_y=None, height=30)

        bottom = BoxLayout(size_hint_y=None, height=40, spacing=8)
        bottom.add_widget(self.name_input)
        bottom.add_widget(self.add_button)

        root = BoxLayout(orientation="vertical", padding=8, spacing=8)
        root.add_widget(self.title_label)
        root.add_widget(self.scroll)
        root.add_widget(self.error_label)
        root.add_widget(bottom)
        self.add_widget(root)

    def refresh(self) -> None:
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

    def add_project(self) -> None:
        try:
            self.storage.create_project(self.name_input.text)
        except ValidationError as exc:
            self.error_label.text = str(exc)
            return
        self.name_input.text = ""
        self.error_label.text = ""
        self.refresh()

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

        self.back_button = Button(text="Back", size_hint_x=None, width=90, size_hint_y=None, height=40)
        self.back_button.bind(on_release=lambda *_: self.go_back())
        self.title_label = Label(text="")
        header = BoxLayout(size_hint_y=None, height=40, spacing=8)
        header.add_widget(self.back_button)
        header.add_widget(self.title_label)

        self.total_label = Label(text="Total: 0.00", size_hint_y=None, height=40)
        self.items_box = BoxLayout(orientation="vertical", size_hint_y=None)
        self.items_box.bind(minimum_height=self.items_box.setter("height"))
        self.scroll = ScrollView()
        self.scroll.add_widget(self.items_box)

        self.desc_input = TextInput(hint_text="Description", multiline=False, size_hint_y=None, height=40)
        self.qty_input = TextInput(hint_text="Qty", multiline=False, size_hint_x=None, width=70, size_hint_y=None, height=40)
        self.price_input = TextInput(hint_text="Price", multiline=False, size_hint_x=None, width=90, size_hint_y=None, height=40)
        self.add_button = Button(text="Add item", size_hint_x=None, width=100, size_hint_y=None, height=40)
        self.add_button.bind(on_release=lambda *_: self.add_line_item())
        inputs = BoxLayout(size_hint_y=None, height=40, spacing=8)
        inputs.add_widget(self.desc_input)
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
        self.error_label.text = ""
        self.refresh()

    def refresh(self) -> None:
        if self.project is None:
            return
        self.items_box.clear_widgets()
        for item in self.storage.line_items_for_project(self.project.id):
            self.items_box.add_widget(self._item_row(item))
        self.total_label.text = f"Total: {format_amount(self.storage.project_total(self.project.id))}"

    def _item_row(self, item: LineItem) -> BoxLayout:
        row = BoxLayout(size_hint_y=None, height=40, spacing=8)
        row.add_widget(
            Label(
                text=f"{item.description} - {item.quantity:g} x "
                f"{format_amount(item.unit_price)} = {format_amount(line_total(item))}"
            )
        )
        delete_btn = Button(text="Delete", size_hint_x=None, width=90)
        delete_btn.bind(on_release=lambda *_args, i=item: self.delete_line_item(i))
        row.add_widget(delete_btn)
        return row

    def add_line_item(self) -> None:
        if self.project is None:
            return
        try:
            quantity = parse_number(self.qty_input.text, "quantity")
            price = parse_number(self.price_input.text, "unit price")
            self.storage.add_line_item(
                self.project.id, self.desc_input.text, quantity, price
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
        manager.add_widget(list_screen)
        manager.add_widget(detail_screen)
        list_screen.refresh()
        return manager

    def on_stop(self) -> None:
        if self.storage is not None:
            self.storage.close()


def main() -> None:
    PinkeApp().run()
