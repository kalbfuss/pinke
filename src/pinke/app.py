"""PySide6 (Qt) user interface for pinke.

The window follows MVC: models in ``pinke.models``/``pinke.cbs``, shared rules
in ``pinke.validation``, controller in ``pinke.storage``, and this module holds
the Qt views. The main window has a native menu bar (File/CBS/Help), one
toolbar whose actions are rebuilt per screen (each exactly once), and a
stacked widget with the four views. Tables are ``QTableWidget`` with
whole-row selection; toolbar actions act on the selected row.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QComboBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from pinke.cbs import entry_depths
from pinke.models import LineItem, Project, format_amount, line_total
from pinke.storage import Storage
from pinke.validation import ValidationError, parse_number

DB_FILENAME = "pinke.db"
TOP_LEVEL_LABEL = "top level"
INDENT = "    "  # one indent step per hierarchy depth in the CBS entry table


def entry_label(entry) -> str:
    """Display text of a CBS entry: code plus description when present."""
    return f"{entry.code} — {entry.description}" if entry.description else entry.code


def _default_data_dir() -> str:
    """Per-user application data directory (QStandardPaths when a QCoreApplication exists)."""
    from PySide6.QtCore import QCoreApplication, QStandardPaths

    if QCoreApplication.instance() is not None:
        location = QStandardPaths.writableLocation(QStandardPaths.AppDataLocation)
        if location:
            return location
    return str(Path.home() / ".local" / "share" / "pinke")


def make_table(headers: list[str]) -> QTableWidget:
    """Read-only table widget with a header row and whole-row single selection."""
    table = QTableWidget(0, len(headers))
    table.setHorizontalHeaderLabels(headers)
    table.setSelectionBehavior(QAbstractItemView.SelectRows)
    table.setSelectionMode(QAbstractItemView.SingleSelection)
    table.setEditTriggers(QAbstractItemView.NoEditTriggers)
    table.verticalHeader().setVisible(False)
    return table


def set_table_rows(table: QTableWidget, rows: list[tuple]) -> None:
    """Replace all rows of a table widget; cells are left-aligned text."""
    table.setUpdatesEnabled(False)
    table.setRowCount(len(rows))
    for row_index, row in enumerate(rows):
        for column, value in enumerate(row):
            cell = QTableWidgetItem(str(value))
            cell.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)
            table.setItem(row_index, column, cell)
    table.setUpdatesEnabled(True)


def make_error_label() -> QLabel:
    """Red status line for validation and selection errors."""
    label = QLabel("")
    label.setStyleSheet("color: red")
    return label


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


class ProjectListScreen(QWidget):
    """Project list with the new-project form (name input + template picker)."""

    def __init__(self, window: "MainWindow", **kwargs) -> None:
        super().__init__(**kwargs)
        self.window = window
        self.storage = window.storage
        self.templates: list = []

        self.title_label = QLabel("Projects")
        self.empty_label = QLabel("No projects yet")
        self.list_container = QWidget()
        self.list_layout = QVBoxLayout(self.list_container)
        self.list_layout.setContentsMargins(0, 0, 0, 0)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setWidget(self.list_container)

        self.name_input = make_line_edit("Project name")
        self.template_combo = make_combo(140)
        self.error_label = make_error_label()

        bottom = QHBoxLayout()
        bottom.addWidget(self.name_input)
        bottom.addWidget(self.template_combo)

        layout = QVBoxLayout(self)
        layout.addWidget(self.title_label)
        layout.addWidget(self.scroll)
        layout.addWidget(self.error_label)
        layout.addLayout(bottom)

    def refresh(self) -> None:
        self.templates = sorted(
            self.storage.list_templates(),
            key=lambda t: (not t.is_builtin, t.name, t.id or 0),
        )
        self.template_combo.clear()
        for template in self.templates:
            self.template_combo.addItem(template.name, userData=template.id)
        if self.template_combo.count():
            self.template_combo.setCurrentIndex(0)
        while self.list_layout.count():
            item = self.list_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
        projects = self.storage.list_projects()
        if not projects:
            self.list_layout.addWidget(self.empty_label)
            return
        for project in projects:
            row = QHBoxLayout()
            open_btn = QPushButton(project.name)
            open_btn.clicked.connect(lambda _checked=False, p=project: self.open_project(p))
            delete_btn = QPushButton("Delete")
            delete_btn.clicked.connect(lambda _checked=False, p=project: self.ask_delete(p))
            row.addWidget(open_btn, stretch=1)
            row.addWidget(delete_btn)
            wrapper = QWidget()
            wrapper.setLayout(row)
            self.list_layout.addWidget(wrapper)

    def selected_template_id(self) -> int | None:
        data = self.template_combo.currentData()
        return int(data) if data is not None else None

    def add_project(self) -> None:
        try:
            self.storage.create_project(
                self.name_input.text(), self.selected_template_id()
            )
        except ValidationError as exc:
            self.error_label.setText(str(exc))
            return
        self.name_input.clear()
        self.error_label.setText("")
        self.refresh()

    def open_cbs(self) -> None:
        self.window.show_screen("cbs")

    def open_project(self, project: Project) -> None:
        self.window.show_screen("detail", project=project)

    def ask_delete(self, project: Project) -> None:
        answer = QMessageBox.question(
            self,
            "Delete project",
            f'Delete "{project.name}" and all its line items?',
            QMessageBox.Yes | QMessageBox.Cancel,
        )
        if answer == QMessageBox.Yes:
            self.delete_project(project)

    def delete_project(self, project: Project) -> None:
        self.storage.delete_project(project.id)
        self.refresh()


class ProjectDetailScreen(QWidget):
    """Project detail: line items in a table, the total, and the add-item form."""

    def __init__(self, window: "MainWindow", **kwargs) -> None:
        super().__init__(**kwargs)
        self.window = window
        self.storage = window.storage
        self.project: Project | None = None
        self._entry_codes: list[str] = []
        self._item_ids: list[int] = []
        self._selected_item_id: int | None = None
        self._syncing = False  # True while the table is rebuilt programmatically

        self.title_label = QLabel("")
        self.template_label = QLabel("")
        header = QHBoxLayout()
        header.addWidget(self.title_label)
        header.addWidget(self.template_label)

        self.total_label = QLabel("Total: 0.00")
        self.items_table = make_table(["CBS code", "Description", "Qty", "Unit price", "Total"])
        self.items_table.itemSelectionChanged.connect(self._on_selection)

        self.desc_input = make_line_edit("Description")
        self.code_combo = make_combo(170)
        self.qty_input = make_line_edit("Qty", 80)
        self.price_input = make_line_edit("Price", 100)
        self.error_label = make_error_label()

        inputs = QHBoxLayout()
        inputs.addWidget(self.desc_input)
        inputs.addWidget(self.code_combo)
        inputs.addWidget(self.qty_input)
        inputs.addWidget(self.price_input)

        layout = QVBoxLayout(self)
        layout.addLayout(header)
        layout.addWidget(self.total_label)
        layout.addWidget(self.items_table)
        layout.addWidget(self.error_label)
        layout.addLayout(inputs)

    def open_project(self, project: Project) -> None:
        self.project = project
        self._selected_item_id = None
        self.title_label.setText(project.name)
        template = self.storage.get_template(project.cbs_template_id)
        self.template_label.setText(template.name if template else "")
        self.error_label.setText("")
        self.refresh()

    def refresh(self) -> None:
        if self.project is None:
            return
        template = self.storage.get_template(self.project.cbs_template_id)
        entries = self.storage.entries_for_template(template.id) if template else []
        depths = entry_depths(entries)
        self._entry_codes = [entry.code for entry in entries]
        self.code_combo.clear()
        for entry in entries:
            self.code_combo.addItem(
                INDENT * depths.get(entry.id, 0) + entry_label(entry),
                userData=entry.code,
            )
        if self.code_combo.count():
            self.code_combo.setCurrentIndex(0)
        items = self.storage.line_items_for_project(self.project.id)
        self._item_ids = [item.id for item in items]
        self._syncing = True
        set_table_rows(
            self.items_table,
            [
                (
                    item.cbs_code,
                    item.description,
                    f"{item.quantity:g}",
                    format_amount(item.unit_price),
                    format_amount(line_total(item)),
                )
                for item in items
            ],
        )
        if self._selected_item_id not in self._item_ids:
            self._selected_item_id = None
        else:
            self.items_table.selectRow(self._item_ids.index(self._selected_item_id))
        self._syncing = False
        self.total_label.setText(
            f"Total: {format_amount(self.storage.project_total(self.project.id))}"
        )

    def _on_selection(self) -> None:
        if self._syncing:
            return
        selected = self.items_table.selectedItems()
        if selected:
            self.select_row(selected[0].row())

    def select_row(self, row_index: int) -> None:
        """Select a line-item row by its index in the table."""
        if 0 <= row_index < len(self._item_ids):
            self._selected_item_id = self._item_ids[row_index]
            self.error_label.setText("")

    def _selected_item(self) -> LineItem | None:
        if self._selected_item_id is None or self.project is None:
            return None
        for item in self.storage.line_items_for_project(self.project.id):
            if item.id == self._selected_item_id:
                return item
        return None

    def selected_code(self) -> str:
        data = self.code_combo.currentData()
        return data if data is not None else (self._entry_codes[0] if self._entry_codes else "")

    def add_line_item(self) -> None:
        if self.project is None:
            return
        try:
            quantity = parse_number(self.qty_input.text(), "quantity")
            price = parse_number(self.price_input.text(), "unit price")
            self.storage.add_line_item(
                self.project.id, self.desc_input.text(), quantity, price,
                self.selected_code(),
            )
        except ValidationError as exc:
            self.error_label.setText(str(exc))
            return
        self.desc_input.clear()
        self.qty_input.clear()
        self.price_input.clear()
        self.error_label.setText("")
        self.refresh()

    def delete_line_item(self, item: LineItem) -> None:
        self.storage.delete_line_item(item.id)
        self.refresh()

    def delete_selected_item(self) -> None:
        """Delete the line item of the currently selected table row."""
        item = self._selected_item()
        if item is None:
            self.error_label.setText("select a line item first")
            return
        self.delete_line_item(item)
        self._selected_item_id = None

    def go_back(self) -> None:
        self.window.show_screen("list")


class CbsManagerScreen(QWidget):
    """Template overview: CBS templates as a selectable table, actions in the toolbar."""

    def __init__(self, window: "MainWindow", **kwargs) -> None:
        super().__init__(**kwargs)
        self.window = window
        self.storage = window.storage
        self._selected_id: int | None = None
        self._template_ids: list[int] = []
        self._syncing = False  # True while the table is rebuilt programmatically

        self.title_label = QLabel("CBS templates")
        self.templates_table = make_table(["Template", "Kind"])
        self.templates_table.itemSelectionChanged.connect(self._on_selection)

        self.name_input = make_line_edit("Template name")
        self.error_label = make_error_label()

        layout = QVBoxLayout(self)
        layout.addWidget(self.title_label)
        layout.addWidget(self.templates_table)
        layout.addWidget(self.error_label)
        layout.addWidget(self.name_input)

    def refresh(self) -> None:
        templates = self.storage.list_templates()
        self._template_ids = [template.id for template in templates]
        self._syncing = True
        set_table_rows(
            self.templates_table,
            [
                (
                    template.name + (" (built-in)" if template.is_builtin else ""),
                    "built-in" if template.is_builtin else "user",
                )
                for template in templates
            ],
        )
        self._syncing = False
        if self._selected_id not in self._template_ids:
            self._selected_id = None
        else:
            row = self._template_ids.index(self._selected_id)
            self._syncing = True
            self.templates_table.selectRow(row)
            self._syncing = False
            self.select_row(row)  # re-apply the selection side effects

    def _on_selection(self) -> None:
        if self._syncing:
            return
        selected = self.templates_table.selectedItems()
        if selected:
            self.select_row(selected[0].row())

    def select_row(self, row_index: int) -> None:
        """Select a template row by its index in the table."""
        if 0 <= row_index < len(self._template_ids):
            template = self.storage.get_template(self._template_ids[row_index])
            if template is not None:
                self.select_template(template)

    def select_template(self, template) -> None:
        """Select a template row and show its name in the input."""
        self._selected_id = template.id
        self.name_input.setText(template.name)
        self.error_label.setText("")

    def _selected_template(self):
        if self._selected_id is None:
            return None
        return self.storage.get_template(self._selected_id)

    def new_template(self) -> None:
        try:
            template = self.storage.create_template(self.name_input.text())
        except ValidationError as exc:
            self.error_label.setText(str(exc))
            return
        self.name_input.clear()
        self.error_label.setText("")
        self._selected_id = template.id
        self.refresh()

    def rename_selected(self) -> None:
        template = self._selected_template()
        if template is None:
            self.error_label.setText("select a template first")
            return
        try:
            updated = self.storage.rename_template(template.id, self.name_input.text())
        except ValidationError as exc:
            self.error_label.setText(str(exc))
            return
        if updated is None:
            return
        self._selected_id = updated.id
        self.name_input.setText(updated.name)
        self.error_label.setText("")
        self.refresh()

    def delete_selected(self) -> None:
        template = self._selected_template()
        if template is None:
            self.error_label.setText("select a template first")
            return
        try:
            self.storage.delete_template(template.id)
        except ValidationError as exc:
            self.error_label.setText(str(exc))
            return
        self._selected_id = None
        self.name_input.clear()
        self.error_label.setText("")
        self.refresh()

    def open_selected(self) -> None:
        template = self._selected_template()
        if template is None:
            self.error_label.setText("select a template first")
            return
        self.open_template(template)

    def open_template(self, template) -> None:
        self.window.show_screen("cbs_entries", template=template)

    def go_back(self) -> None:
        self.window.show_screen("list")


class CbsEntriesScreen(QWidget):
    """Selection-based editor for the entries of one CBS template.

    The entries are a selectable table; the selected entry's details appear in
    the form below the list, and the toolbar buttons (Add, Save, Up, Down, In,
    Out, Delete) apply to the selection.
    """

    def __init__(self, window: "MainWindow", **kwargs) -> None:
        super().__init__(**kwargs)
        self.window = window
        self.storage = window.storage
        self.template = None
        self._selected_id: int | None = None
        self._entry_ids: list[int] = []
        self._syncing = False  # True while the table is rebuilt programmatically

        self.title_label = QLabel("")
        self.entries_table = make_table(["Code", "Description"])
        self.entries_table.itemSelectionChanged.connect(self._on_selection)

        self.error_label = make_error_label()

        # detail form below the list: shows the selected entry (blank for a new one)
        self.code_input = make_line_edit("Code", 100)
        self.desc_input = make_line_edit("Description")
        self.parent_combo = make_combo(200)

        form = QHBoxLayout()
        form.addWidget(self.code_input)
        form.addWidget(self.desc_input)
        form.addWidget(self.parent_combo)

        layout = QVBoxLayout(self)
        layout.addWidget(self.title_label)
        layout.addWidget(self.entries_table)
        layout.addWidget(self.error_label)
        layout.addLayout(form)

    def open_template(self, template) -> None:
        self.template = template
        self._selected_id = None
        self.title_label.setText(template.name)
        self.error_label.setText("")
        self.refresh()

    def refresh(self) -> None:
        if self.template is None:
            return
        self.template = self.storage.get_template(self.template.id)
        if self.template is None:
            return
        self.title_label.setText(self.template.name)
        entries = self.storage.entries_for_template(self.template.id)
        depths = entry_depths(entries)
        self._entry_ids = [entry.id for entry in entries]
        self.parent_combo.clear()
        self.parent_combo.addItem(TOP_LEVEL_LABEL, userData=None)
        for entry in entries:
            self.parent_combo.addItem(entry_label(entry), userData=entry.id)
        self.parent_combo.setCurrentIndex(0)
        if self._selected_id not in {entry.id for entry in entries}:
            self._selected_id = None
            self.clear_form()
        self._syncing = True
        set_table_rows(
            self.entries_table,
            [
                (INDENT * depths.get(entry.id, 0) + entry.code, entry.description)
                for entry in entries
            ],
        )
        self._syncing = False
        if self._selected_id in self._entry_ids:
            row = self._entry_ids.index(self._selected_id)
            self._syncing = True
            self.entries_table.selectRow(row)
            self._syncing = False
            self.select_row(row)  # re-apply the selection side effects

    def _on_selection(self) -> None:
        if self._syncing:
            return
        selected = self.entries_table.selectedItems()
        if selected:
            self.select_row(selected[0].row())

    def select_row(self, row_index: int) -> None:
        """Select an entry row by its index in the table."""
        if 0 <= row_index < len(self._entry_ids):
            for entry in self.storage.entries_for_template(self.template.id):
                if entry.id == self._entry_ids[row_index]:
                    self.select_entry(entry)
                    return

    def select_entry(self, entry) -> None:
        """Select an entry row and show its details in the form below the list."""
        self._selected_id = entry.id
        self._fill_form(entry)
        self.error_label.setText("")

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
            self.error_label.setText("select an entry first")
        return entry

    def _fill_form(self, entry) -> None:
        """Load an entry's code, description, and parent into the detail form."""
        self.code_input.setText(entry.code)
        self.desc_input.setText(entry.description)
        parent_id = entry.parent_id
        index = 0
        for i in range(self.parent_combo.count()):
            if self.parent_combo.itemData(i) == parent_id:
                index = i
                break
        self.parent_combo.setCurrentIndex(index)

    def clear_form(self) -> None:
        self.code_input.clear()
        self.desc_input.clear()
        self.parent_combo.setCurrentIndex(0)

    def selected_parent_id(self) -> int | None:
        data = self.parent_combo.currentData()
        return int(data) if data is not None else None

    def add_entry(self) -> None:
        """Insert a new entry from the detail form, then select it."""
        if self.template is None:
            return
        try:
            entry = self.storage.add_entry(
                self.template.id,
                self.code_input.text(),
                self.desc_input.text(),
                self.selected_parent_id(),
            )
        except ValidationError as exc:
            self.error_label.setText(str(exc))
            return
        self.error_label.setText("")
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
                self.code_input.text(),
                self.desc_input.text(),
                self.selected_parent_id(),
            )
        except ValidationError as exc:
            self.error_label.setText(str(exc))
            return
        self.error_label.setText("")
        self._selected_id = updated.id
        self.refresh()

    def move_selected(self, direction: int) -> None:
        entry = self._require_selection()
        if entry is None:
            return
        self.storage.move_entry(entry.id, direction)
        self.error_label.setText("")
        self.refresh()

    def indent_selected(self) -> None:
        entry = self._require_selection()
        if entry is None:
            return
        self.storage.indent_entry(entry.id)
        self.error_label.setText("")
        self.refresh()

    def outdent_selected(self) -> None:
        entry = self._require_selection()
        if entry is None:
            return
        self.storage.outdent_entry(entry.id)
        self.error_label.setText("")
        self.refresh()

    def delete_selected(self) -> None:
        entry = self._require_selection()
        if entry is None:
            return
        self.storage.delete_entry(entry.id)
        self._selected_id = None
        self.error_label.setText("")
        self.refresh()

    def go_back(self) -> None:
        self.window.show_screen("cbs")


class MainWindow(QMainWindow):
    """Main window: native menu bar, one toolbar, and the stacked screens."""

    def __init__(self, db_path: str | Path, **kwargs) -> None:
        super().__init__(**kwargs)
        self.setWindowTitle("pinke")
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self.storage = Storage(str(db_path))

        self.screens = {
            "list": ProjectListScreen(self, objectName="list"),
            "detail": ProjectDetailScreen(self, objectName="detail"),
            "cbs": CbsManagerScreen(self, objectName="cbs"),
            "cbs_entries": CbsEntriesScreen(self, objectName="cbs_entries"),
        }
        self.stack = QStackedWidget()
        for screen in self.screens.values():
            self.stack.addWidget(screen)
        self.setCentralWidget(self.stack)

        self._build_menus()
        self.toolbar = self.addToolBar("Actions")
        self.show_screen("list")

    def _build_menus(self) -> None:
        """Native menu bar: File (New project, Quit), CBS (CBS templates), Help (About)."""
        menu_bar = self.menuBar()
        file_menu = menu_bar.addMenu("File")
        new_project_action = file_menu.addAction("New project")
        new_project_action.triggered.connect(self._new_project)
        quit_action = file_menu.addAction("Quit")
        quit_action.triggered.connect(QApplication.quit)
        cbs_menu = menu_bar.addMenu("CBS")
        cbs_action = cbs_menu.addAction("CBS templates")
        cbs_action.triggered.connect(lambda: self.show_screen("cbs"))
        help_menu = menu_bar.addMenu("Help")
        about_action = help_menu.addAction("About")
        about_action.triggered.connect(self._about)
        self.menus = {"File": file_menu, "CBS": cbs_menu, "Help": help_menu}

    def _new_project(self) -> None:
        self.show_screen("list")
        self.screens["list"].name_input.setFocus()

    def _about(self) -> None:
        QMessageBox.about(
            self, "About pinke", "pinke 0.1.0\nProject cost estimation software"
        )

    def show_screen(self, name: str, **context) -> None:
        """Switch to a screen, rebuild the toolbar with its actions (each once)."""
        screen = self.screens[name]
        if "project" in context:
            self.screens["detail"].open_project(context["project"])
        if "template" in context:
            self.screens["cbs_entries"].open_template(context["template"])
        screen.refresh()
        self.stack.setCurrentWidget(screen)
        self.toolbar.clear()
        for label, handler in self._toolbar_actions(name):
            action = self.toolbar.addAction(label)
            action.triggered.connect(lambda _checked=False, cb=handler: cb())

    def _toolbar_actions(self, name: str) -> list[tuple[str, object]]:
        """The screen's primary actions, each exactly once."""
        list_screen = self.screens["list"]
        detail = self.screens["detail"]
        cbs = self.screens["cbs"]
        entries = self.screens["cbs_entries"]
        return {
            "list": [("Add project", list_screen.add_project), ("CBS templates", list_screen.open_cbs)],
            "detail": [("Back", detail.go_back), ("Add item", detail.add_line_item), ("Delete", detail.delete_selected_item)],
            "cbs": [("New", cbs.new_template), ("Rename", cbs.rename_selected), ("Open", cbs.open_selected), ("Delete", cbs.delete_selected)],
            "cbs_entries": [
                ("Back", entries.go_back),
                ("Add", entries.add_entry),
                ("Save", entries.save_entry),
                ("Up", lambda: entries.move_selected(-1)),
                ("Down", lambda: entries.move_selected(1)),
                ("In", entries.indent_selected),
                ("Out", entries.outdent_selected),
                ("Delete", entries.delete_selected),
            ],
        }[name]

    def closeEvent(self, event) -> None:
        """Close the storage connection when the window closes."""
        self.storage.close()
        super().closeEvent(event)


class PinkeApp:
    """Application entry point: resolves the database path and runs the Qt event loop."""

    def __init__(self, db_path: str | Path | None = None, **kwargs) -> None:
        if db_path is None:
            db_path = os.path.join(_default_data_dir(), DB_FILENAME)
        self.db_path = str(db_path)
        self.window: MainWindow | None = None

    def run(self) -> int:
        """Create the QApplication and main window, show it, and run the event loop."""
        app = QApplication.instance() or QApplication(sys.argv)
        app.setApplicationName("pinke")
        self.window = MainWindow(self.db_path)
        self.window.show()
        return app.exec()


def main() -> None:
    PinkeApp().run()
