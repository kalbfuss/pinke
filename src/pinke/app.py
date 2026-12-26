"""PySide6 (Qt) user interface for pinke.

The window follows MVC: models in ``pinke.models``/``pinke.cbs``, shared rules
in ``pinke.validation``, controller in ``pinke.storage``, and this module holds
the Qt views. The main window has a native menu bar (File/CBS/Help), one icon
toolbar rebuilt for the active tab, and a tab widget as the central workspace:
a permanent project overview tab plus one closable tab per open project or CBS
template. Tables are ``QTableWidget`` with whole-row selection and stretched
columns; toolbar actions act on the selected row. Creation dialogs live in
``pinke.dialogs``.
"""
from __future__ import annotations

import os
import sys
from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import QSettings, Qt, Signal
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QComboBox,
    QDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QStyle,
    QTabBar,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from pinke.cbs import INDENT, entry_depths, entry_label
from pinke.dialogs import LineItemDialog, ProjectDialog
from pinke.models import LineItem, Project, format_amount, line_total
from pinke.storage import Storage
from pinke.validation import ValidationError

DB_FILENAME = "pinke.db"
TOP_LEVEL_LABEL = "top level"
DEFAULT_WINDOW_WIDTH = 1280
DEFAULT_WINDOW_HEIGHT = 800


def _default_data_dir() -> str:
    """Per-user application data directory (QStandardPaths when a QCoreApplication exists)."""
    from PySide6.QtCore import QCoreApplication, QStandardPaths

    if QCoreApplication.instance() is not None:
        location = QStandardPaths.writableLocation(QStandardPaths.AppDataLocation)
        if location:
            return location
    return str(Path.home() / ".local" / "share" / "pinke")


def make_table(
    headers: list[str],
    numeric_columns: tuple[int, ...] = (),
    sortable: bool = True,
) -> QTableWidget:
    """Read-only, full-width table with a header row and whole-row selection.

    Columns whose index is in ``numeric_columns`` are right-aligned (cells
    and header); all other columns are left-aligned. When ``sortable`` is
    false, the header sections are not clickable (the CBS entry table stays
    in tree order).
    """
    table = QTableWidget(0, len(headers))
    table.setHorizontalHeaderLabels(headers)
    table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
    table.horizontalHeader().setSectionsClickable(sortable)
    table.numeric_columns = frozenset(numeric_columns)
    for column in range(len(headers)):
        table.horizontalHeaderItem(column).setTextAlignment(
            column_alignment(table, column)
        )
    table.setSelectionBehavior(QAbstractItemView.SelectRows)
    table.setSelectionMode(QAbstractItemView.SingleSelection)
    table.setEditTriggers(QAbstractItemView.NoEditTriggers)
    table.verticalHeader().setVisible(False)
    return table


def column_alignment(table: QTableWidget, column: int) -> Qt.AlignmentFlag:
    """Alignment of a column's cells and header: right for numeric, left for text."""
    if column in table.numeric_columns:
        return Qt.AlignRight | Qt.AlignVCenter
    return Qt.AlignLeft | Qt.AlignVCenter


def set_table_rows(table: QTableWidget, rows: list[tuple]) -> None:
    """Replace all rows of a table widget; cells aligned per column type."""
    table.setUpdatesEnabled(False)
    table.setRowCount(len(rows))
    for row_index, row in enumerate(rows):
        for column, value in enumerate(row):
            cell = QTableWidgetItem(str(value))
            cell.setTextAlignment(column_alignment(table, column))
            table.setItem(row_index, column, cell)
    table.setUpdatesEnabled(True)


def _sort_key(value: str, numeric: bool) -> float | str:
    """Sort key of a cell value: numeric value for numeric columns, text else."""
    return float(value) if numeric else str(value)


class TableSort:
    """Clickable column sorting for one table.

    Owns the sort state (column, direction), toggles it on header clicks, and
    reorders rows and their row-id list together in ``apply`` so the screens'
    ``ids[row]`` mapping always matches the visible row. The header arrow is
    rendered natively via the sort indicator. The sort is stable: equal keys
    keep their natural order.
    """

    def __init__(self, table: QTableWidget, on_change: Callable[[], None]) -> None:
        self.table = table
        self.column: int | None = None
        self.descending = False
        self._on_change = on_change
        table.horizontalHeader().sectionClicked.connect(self._on_section_clicked)

    def _on_section_clicked(self, column: int) -> None:
        """Sort by a new column ascending; clicking the same column reverses."""
        if self.column == column:
            self.descending = not self.descending
        else:
            self.column = column
            self.descending = False
        self._on_change()

    def apply(self, rows: list[tuple], ids: list[int]) -> tuple[list[tuple], list[int]]:
        """Return rows and ids in display order and update the sort indicator."""
        header = self.table.horizontalHeader()
        if self.column is None:
            header.setSortIndicatorShown(False)
            return rows, ids
        numeric = self.column in self.table.numeric_columns
        order = sorted(
            range(len(rows)),
            key=lambda i: _sort_key(rows[i][self.column], numeric),
            reverse=self.descending,
        )
        header.setSortIndicator(
            self.column, Qt.DescendingOrder if self.descending else Qt.AscendingOrder
        )
        header.setSortIndicatorShown(True)
        return [rows[i] for i in order], [ids[i] for i in order]


def make_error_label() -> QLabel:
    """Red status line for validation and selection errors."""
    label = QLabel("")
    label.setStyleSheet("color: red")
    return label


def _as_bool(value) -> bool:
    """Interpret a QSettings value as bool (INI roundtrips may yield strings)."""
    if isinstance(value, str):
        return value.strip().lower() == "true"
    return bool(value)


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
    """Project overview tab: projects as a table, double-click opens a tab.

    The toolbar actions (Add project, Delete) act on the selected row; Add
    project opens the creation dialog from ``pinke.dialogs``.
    """

    def __init__(self, window: "MainWindow", **kwargs) -> None:
        super().__init__(**kwargs)
        self.window = window
        self.storage = window.storage
        self._project_ids: list[int] = []
        self._selected_id: int | None = None
        self._syncing = False  # True while the table is rebuilt programmatically

        self.title_label = QLabel("Projects")
        self.empty_label = QLabel("No projects yet")
        self.table = make_table(["Project", "CBS", "Total"], numeric_columns=(2,))
        self.table.itemSelectionChanged.connect(self._on_selection)
        self.table.cellDoubleClicked.connect(self._on_double_click)
        self.sort = TableSort(self.table, on_change=self.refresh)
        self.error_label = make_error_label()

        layout = QVBoxLayout(self)
        layout.addWidget(self.title_label)
        layout.addWidget(self.empty_label)
        layout.addWidget(self.table)
        layout.addWidget(self.error_label)

    def refresh(self) -> None:
        """Rebuild the table rows from storage, keeping the selection if possible."""
        projects = self.storage.list_projects()
        self._project_ids = [project.id for project in projects]
        self.empty_label.setVisible(not projects)
        rows = []
        for project in projects:
            template = self.storage.get_template(project.cbs_template_id)
            rows.append(
                (
                    project.name,
                    template.name if template else "",
                    format_amount(self.storage.project_total(project.id)),
                )
            )
        rows, self._project_ids = self.sort.apply(rows, self._project_ids)
        self._syncing = True
        set_table_rows(self.table, rows)
        self._syncing = False
        if self._selected_id not in self._project_ids:
            self._selected_id = None
        else:
            self._syncing = True
            self.table.selectRow(self._project_ids.index(self._selected_id))
            self._syncing = False

    def _on_selection(self) -> None:
        if self._syncing:
            return
        selected = self.table.selectedItems()
        if selected:
            self.select_row(selected[0].row())

    def select_row(self, row_index: int) -> None:
        """Select a project row by its index in the table."""
        if 0 <= row_index < len(self._project_ids):
            self._selected_id = self._project_ids[row_index]
            self.error_label.setText("")

    def _on_double_click(self, row: int, column: int) -> None:
        """Open the double-clicked project in its own tab."""
        if 0 <= row < len(self._project_ids):
            project = self.storage.get_project(self._project_ids[row])
            if project is not None:
                self.window.open_project(project)

    def _selected_project(self) -> Project | None:
        if self._selected_id is None:
            return None
        return self.storage.get_project(self._selected_id)

    def add_project(self) -> None:
        """Open the Add project dialog; refresh the table after creation."""
        dialog = ProjectDialog(self.storage, self)
        if dialog.exec() == QDialog.Accepted:
            self.error_label.setText("")
            self.refresh()

    def delete_selected(self) -> None:
        """Delete the selected project after confirmation, closing its tab."""
        project = self._selected_project()
        if project is None:
            self.error_label.setText("select a project first")
            return
        answer = QMessageBox.question(
            self,
            "Delete project",
            f'Delete "{project.name}" and all its line items?',
            QMessageBox.Yes | QMessageBox.Cancel,
        )
        if answer == QMessageBox.Yes:
            self.storage.delete_project(project.id)
            self.window.close_project_tab(project.id)
            self._selected_id = None
            self.error_label.setText("")
            self.refresh()


class ProjectDetailScreen(QWidget):
    """Project detail tab: line items table, the total, selection-based delete.

    New line items are captured in the Add item dialog (``pinke.dialogs``);
    there is no input row below the table.
    """

    title_changed = Signal(str)

    def __init__(self, window: "MainWindow", **kwargs) -> None:
        super().__init__(**kwargs)
        self.window = window
        self.storage = window.storage
        self.project: Project | None = None
        self._item_ids: list[int] = []
        self._selected_item_id: int | None = None
        self._syncing = False  # True while the table is rebuilt programmatically

        self.title_label = QLabel("")
        self.template_label = QLabel("")
        header = QHBoxLayout()
        header.addWidget(self.title_label)
        header.addWidget(self.template_label)

        self.total_label = QLabel("Total: 0.00")
        self.items_table = make_table(
            ["CBS code", "Description", "Qty", "Unit price", "Total"],
            numeric_columns=(2, 3, 4),
        )
        self.items_table.itemSelectionChanged.connect(self._on_selection)
        self.items_table.cellDoubleClicked.connect(self._on_double_click)
        self.sort = TableSort(self.items_table, on_change=self.refresh)
        self.error_label = make_error_label()

        layout = QVBoxLayout(self)
        layout.addLayout(header)
        layout.addWidget(self.total_label)
        layout.addWidget(self.items_table)
        layout.addWidget(self.error_label)

    def open_project(self, project: Project) -> None:
        """Bind this tab to a project and show its line items."""
        self.project = project
        self._selected_item_id = None
        self.title_label.setText(project.name)
        template = self.storage.get_template(project.cbs_template_id)
        self.template_label.setText(template.name if template else "")
        self.error_label.setText("")
        self.title_changed.emit(project.name)
        self.refresh()

    def refresh(self) -> None:
        """Rebuild the line-item table and the total from storage."""
        if self.project is None:
            return
        items = self.storage.line_items_for_project(self.project.id)
        rows = [
            (
                item.cbs_code,
                item.description,
                f"{item.quantity:g}",
                format_amount(item.unit_price),
                format_amount(line_total(item)),
            )
            for item in items
        ]
        rows, self._item_ids = self.sort.apply(rows, [item.id for item in items])
        self._syncing = True
        set_table_rows(self.items_table, rows)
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

    def _find_item(self, item_id: int) -> LineItem | None:
        """The line item with the given id in this project, if it still exists."""
        if self.project is None:
            return None
        for item in self.storage.line_items_for_project(self.project.id):
            if item.id == item_id:
                return item
        return None

    def _selected_item(self) -> LineItem | None:
        if self._selected_item_id is None:
            return None
        return self._find_item(self._selected_item_id)

    def add_item(self) -> None:
        """Open the Add item dialog; refresh table and total after adding."""
        if self.project is None:
            return
        dialog = LineItemDialog(self.storage, self.project, self)
        if dialog.exec() == QDialog.Accepted:
            self.error_label.setText("")
            self.refresh()

    def edit_item(self, item: LineItem) -> None:
        """Open the edit dialog for a line item; refresh table and total on accept."""
        if self.project is None:
            return
        dialog = LineItemDialog(self.storage, self.project, self, item=item)
        if dialog.exec() == QDialog.Accepted:
            self.error_label.setText("")
            self.refresh()

    def _on_double_click(self, row: int, column: int) -> None:
        """Open the edit dialog for the double-clicked line-item row."""
        if not (0 <= row < len(self._item_ids)):
            return
        item = self._find_item(self._item_ids[row])
        if item is not None:
            self.edit_item(item)

    def delete_line_item(self, item: LineItem) -> None:
        """Delete a line item and refresh the table and total."""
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


class CbsManagerScreen(QWidget):
    """CBS overview tab: templates as a selectable table, actions in the toolbar.

    Double-clicking a template row opens its entry editor tab; the name input
    below the table is used for New and Rename.
    """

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
        self.templates_table.cellDoubleClicked.connect(self._on_double_click)
        self.sort = TableSort(self.templates_table, on_change=self.refresh)

        self.name_input = make_line_edit("Template name")
        self.error_label = make_error_label()

        layout = QVBoxLayout(self)
        layout.addWidget(self.title_label)
        layout.addWidget(self.templates_table)
        layout.addWidget(self.error_label)
        layout.addWidget(self.name_input)

    def refresh(self) -> None:
        """Rebuild the template table, keeping the selection if possible."""
        templates = self.storage.list_templates()
        rows = [
            (
                template.name + (" (built-in)" if template.is_builtin else ""),
                "built-in" if template.is_builtin else "user",
            )
            for template in templates
        ]
        rows, self._template_ids = self.sort.apply(
            rows, [template.id for template in templates]
        )
        self._syncing = True
        set_table_rows(self.templates_table, rows)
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

    def _on_double_click(self, row: int, column: int) -> None:
        """Open the double-clicked template in its own editor tab."""
        if 0 <= row < len(self._template_ids):
            template = self.storage.get_template(self._template_ids[row])
            if template is not None:
                self.open_template(template)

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
        """Create a template from the name input and select it."""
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
        """Rename the selected template to the name input's text."""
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
        """Delete the selected user template, closing its editor tab."""
        template = self._selected_template()
        if template is None:
            self.error_label.setText("select a template first")
            return
        try:
            self.storage.delete_template(template.id)
        except ValidationError as exc:
            self.error_label.setText(str(exc))
            return
        self.window.close_template_tab(template.id)
        self._selected_id = None
        self.name_input.clear()
        self.error_label.setText("")
        self.refresh()

    def open_selected(self) -> None:
        """Open the selected template's entry editor tab."""
        template = self._selected_template()
        if template is None:
            self.error_label.setText("select a template first")
            return
        self.open_template(template)

    def open_template(self, template) -> None:
        """Ask the main window to open the template's editor tab."""
        self.window.open_template(template)


class CbsEntriesScreen(QWidget):
    """Entry editor tab for one CBS template.

    The entries are a selectable table; the selected entry's details appear in
    the form below the list, and the toolbar actions (Add, Save, Up, Down, In,
    Out, Delete) apply to the selection.
    """

    title_changed = Signal(str)

    def __init__(self, window: "MainWindow", **kwargs) -> None:
        super().__init__(**kwargs)
        self.window = window
        self.storage = window.storage
        self.template = None
        self._selected_id: int | None = None
        self._entry_ids: list[int] = []
        self._syncing = False  # True while the table is rebuilt programmatically

        self.title_label = QLabel("")
        self.entries_table = make_table(["Code", "Description"], sortable=False)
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
        """Bind this tab to a template and show its entries."""
        self.template = template
        self._selected_id = None
        self.title_label.setText(template.name)
        self.error_label.setText("")
        self.refresh()

    def refresh(self) -> None:
        """Rebuild the entry table and parent picker from storage."""
        if self.template is None:
            return
        self.template = self.storage.get_template(self.template.id)
        if self.template is None:
            return
        self.title_label.setText(self.template.name)
        self.title_changed.emit(self.template.name)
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
        """Reset the detail form to blank (new entry) values."""
        self.code_input.clear()
        self.desc_input.clear()
        self.parent_combo.setCurrentIndex(0)

    def selected_parent_id(self) -> int | None:
        """The id of the picked parent entry, or None for top level."""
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
        """Move the selected entry up (direction -1) or down (direction 1)."""
        entry = self._require_selection()
        if entry is None:
            return
        self.storage.move_entry(entry.id, direction)
        self.error_label.setText("")
        self.refresh()

    def indent_selected(self) -> None:
        """Indent the selected entry under its previous sibling."""
        entry = self._require_selection()
        if entry is None:
            return
        self.storage.indent_entry(entry.id)
        self.error_label.setText("")
        self.refresh()

    def outdent_selected(self) -> None:
        """Outdent the selected entry to its parent's level."""
        entry = self._require_selection()
        if entry is None:
            return
        self.storage.outdent_entry(entry.id)
        self.error_label.setText("")
        self.refresh()

    def delete_selected(self) -> None:
        """Delete the selected entry and clear the form."""
        entry = self._require_selection()
        if entry is None:
            return
        self.storage.delete_entry(entry.id)
        self._selected_id = None
        self.error_label.setText("")
        self.refresh()


class MainWindow(QMainWindow):
    """Main window: native menu bar, icon toolbar, and the tabbed workspace.

    The central widget is a ``QTabWidget``: a permanent project overview tab
    plus one closable tab per open project or CBS template. The toolbar is
    rebuilt with the active tab's icon actions on every tab change. The window
    size and maximized state are saved on close (QSettings) and restored on
    construction.
    """

    def __init__(
        self,
        db_path: str | Path,
        settings: QSettings | None = None,
        **kwargs,
    ) -> None:
        super().__init__(**kwargs)
        self.setWindowTitle("pinke")
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self.storage = Storage(str(db_path))
        self.settings = settings if settings is not None else QSettings("pinke", "pinke")

        self.overview = ProjectListScreen(self, objectName="overview")
        self.cbs_overview = CbsManagerScreen(self, objectName="cbs")
        self._project_tabs: dict[int, QWidget] = {}
        self._template_tabs: dict[int, QWidget] = {}

        self.tabs = QTabWidget()
        self.tabs.setTabsClosable(True)
        self.tabs.setMovable(True)
        self.tabs.tabCloseRequested.connect(self.close_tab)
        self.tabs.currentChanged.connect(self._on_tab_changed)
        self.setCentralWidget(self.tabs)

        self.toolbar = self.addToolBar("Actions")
        self._build_menus()

        overview_index = self.tabs.addTab(self.overview, "Projects")
        # the project overview tab is permanent: no close button
        self.tabs.tabBar().setTabButton(overview_index, QTabBar.RightSide, None)
        self.overview.refresh()
        self._build_toolbar()
        self._restore_window_geometry()

    def _build_menus(self) -> None:
        """Native menu bar: File (New project, Quit), CBS (CBS templates), Help (About)."""
        menu_bar = self.menuBar()
        file_menu = menu_bar.addMenu("File")
        new_project_action = file_menu.addAction("New project")
        new_project_action.triggered.connect(self._new_project)
        quit_action = file_menu.addAction("Quit")
        quit_action.triggered.connect(self.close)
        cbs_menu = menu_bar.addMenu("CBS")
        cbs_action = cbs_menu.addAction("CBS templates")
        cbs_action.triggered.connect(self.open_cbs_overview)
        help_menu = menu_bar.addMenu("Help")
        about_action = help_menu.addAction("About")
        about_action.triggered.connect(self._about)
        self.menus = {"File": file_menu, "CBS": cbs_menu, "Help": help_menu}

    def _new_project(self) -> None:
        """Show the overview and open the Add project dialog."""
        self.show_overview()
        self.overview.add_project()

    def _about(self) -> None:
        """Show the About dialog."""
        QMessageBox.about(
            self, "About pinke", "pinke 0.1.0\nProject cost estimation software"
        )

    def show_overview(self) -> None:
        """Focus the permanent project overview tab."""
        self.tabs.setCurrentWidget(self.overview)

    def open_cbs_overview(self) -> None:
        """Open the CBS overview tab, or focus it when already open."""
        index = self.tabs.indexOf(self.cbs_overview)
        if index < 0:
            index = self.tabs.addTab(self.cbs_overview, "CBS templates")
        self.cbs_overview.refresh()
        self.tabs.setCurrentIndex(index)

    def open_project(self, project: Project) -> None:
        """Open the project's detail tab, focusing it when already open."""
        existing = self._project_tabs.get(project.id)
        if existing is not None:
            self.tabs.setCurrentWidget(existing)
            return
        screen = ProjectDetailScreen(self)
        screen.title_changed.connect(
            lambda text, s=screen: self._set_tab_text(s, text)
        )
        screen.open_project(project)
        self._project_tabs[project.id] = screen
        self.tabs.addTab(screen, project.name)
        self.tabs.setCurrentWidget(screen)

    def close_project_tab(self, project_id: int) -> None:
        """Close a project's tab, e.g. when the project is deleted."""
        screen = self._project_tabs.pop(project_id, None)
        if screen is not None:
            self._remove_tab_widget(screen)

    def open_template(self, template) -> None:
        """Open the template's entry editor tab, focusing it when already open."""
        existing = self._template_tabs.get(template.id)
        if existing is not None:
            self.tabs.setCurrentWidget(existing)
            return
        screen = CbsEntriesScreen(self)
        screen.title_changed.connect(
            lambda text, s=screen: self._set_tab_text(s, text)
        )
        screen.open_template(template)
        self._template_tabs[template.id] = screen
        self.tabs.addTab(screen, template.name)
        self.tabs.setCurrentWidget(screen)

    def close_template_tab(self, template_id: int) -> None:
        """Close a template's editor tab, e.g. when the template is deleted."""
        screen = self._template_tabs.pop(template_id, None)
        if screen is not None:
            self._remove_tab_widget(screen)

    def close_tab(self, index: int) -> None:
        """Close the tab at the given index; the overview tab stays open."""
        widget = self.tabs.widget(index)
        if widget is None or widget is self.overview:
            return
        for registry in (self._project_tabs, self._template_tabs):
            for key, screen in list(registry.items()):
                if screen is widget:
                    del registry[key]
        self._remove_tab_widget(widget)

    def _remove_tab_widget(self, widget: QWidget) -> None:
        """Remove a tab widget from the tab bar and schedule its deletion."""
        index = self.tabs.indexOf(widget)
        if index >= 0:
            self.tabs.removeTab(index)
        widget.deleteLater()

    def _set_tab_text(self, widget: QWidget, text: str) -> None:
        """Update a detail tab's label when its screen's title changes."""
        index = self.tabs.indexOf(widget)
        if index >= 0:
            self.tabs.setTabText(index, text)

    def _on_tab_changed(self, index: int) -> None:
        """Refresh the shown view and rebuild the toolbar for the active tab."""
        if self.tabs.widget(index) is self.overview:
            # keep the displayed totals current after edits in project tabs
            self.overview.refresh()
        self._build_toolbar()

    def _build_toolbar(self) -> None:
        """Rebuild the toolbar with the active view's icon actions."""
        self.toolbar.clear()
        for label, icon, handler in self._toolbar_actions(self.tabs.currentWidget()):
            action = self.toolbar.addAction(self.style().standardIcon(icon), label)
            action.setToolTip(label)
            action.triggered.connect(lambda _checked=False, cb=handler: cb())

    def _toolbar_actions(self, widget: QWidget | None) -> list[tuple]:
        """The active view's primary actions as (label, standard icon, handler)."""
        if widget is self.overview:
            return [
                ("Add project", QStyle.SP_FileDialogNewFolder, self.overview.add_project),
                ("Delete", QStyle.SP_TrashIcon, self.overview.delete_selected),
                ("CBS templates", QStyle.SP_DirIcon, self.open_cbs_overview),
            ]
        if isinstance(widget, ProjectDetailScreen):
            return [
                ("Add item", QStyle.SP_FileDialogNewFolder, widget.add_item),
                ("Delete", QStyle.SP_TrashIcon, widget.delete_selected_item),
            ]
        if widget is self.cbs_overview:
            return [
                ("New", QStyle.SP_FileDialogNewFolder, widget.new_template),
                ("Rename", QStyle.SP_DialogApplyButton, widget.rename_selected),
                ("Open", QStyle.SP_DialogOpenButton, widget.open_selected),
                ("Delete", QStyle.SP_TrashIcon, widget.delete_selected),
            ]
        if isinstance(widget, CbsEntriesScreen):
            return [
                ("Add", QStyle.SP_FileDialogNewFolder, widget.add_entry),
                ("Save", QStyle.SP_DialogSaveButton, widget.save_entry),
                ("Up", QStyle.SP_ArrowUp, lambda: widget.move_selected(-1)),
                ("Down", QStyle.SP_ArrowDown, lambda: widget.move_selected(1)),
                ("In", QStyle.SP_ArrowForward, widget.indent_selected),
                ("Out", QStyle.SP_ArrowBack, widget.outdent_selected),
                ("Delete", QStyle.SP_TrashIcon, widget.delete_selected),
            ]
        return []

    def _restore_window_geometry(self) -> None:
        """Restore the saved window size or apply the larger default size."""
        if self.settings.contains("window/width"):
            width = self._settings_int("window/width", DEFAULT_WINDOW_WIDTH)
            height = self._settings_int("window/height", DEFAULT_WINDOW_HEIGHT)
        else:
            width, height = DEFAULT_WINDOW_WIDTH, DEFAULT_WINDOW_HEIGHT
        self.resize(width, height)
        if _as_bool(self.settings.value("window/maximized", False)):
            self.setWindowState(self.windowState() | Qt.WindowMaximized)

    def _settings_int(self, key: str, default: int) -> int:
        """Read an integer setting, falling back to default on bad values."""
        try:
            return int(self.settings.value(key, default))
        except (TypeError, ValueError):
            return default

    def closeEvent(self, event) -> None:
        """Save the window size and maximized state, then close the storage.

        normalGeometry() is the pre-maximize geometry, so a maximized window
        still saves the size it returns to when unmaximized.
        """
        geometry = self.normalGeometry()
        self.settings.setValue("window/width", geometry.width())
        self.settings.setValue("window/height", geometry.height())
        self.settings.setValue("window/maximized", self.isMaximized())
        self.settings.sync()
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
    """Run the pinke application."""
    PinkeApp().run()
