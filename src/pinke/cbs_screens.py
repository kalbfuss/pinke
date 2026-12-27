"""CBS template overview and entry editor tabs.
"""
from __future__ import annotations
from PySide6.QtCore import Signal
from PySide6.QtWidgets import QHBoxLayout, QLabel, QTableWidget, QVBoxLayout, QWidget
from pinke.cbs import INDENT, entry_depths, localized_entry_label, localized_entry_title
from pinke.i18n import tr, trf
from pinke.uistyle import apply_title_role, make_error_label
from pinke.validation import ValidationError
from typing import TYPE_CHECKING
from pinke.ui_columns import ColumnWidths
from pinke.ui_helpers import TOP_LEVEL_LABEL, make_combo, make_line_edit
from pinke.ui_tables import TableSort, make_table, retranslate_table, set_table_rows

if TYPE_CHECKING:
    from pinke.app import MainWindow


class SelectableTableScreen(QWidget):
    """Base of the CBS table screens: a selectable table with a kept selection.

    Subclasses set the ``table`` property (the QTableWidget) and implement
    ``select_row``; the base owns the ``_syncing`` guard, the
    ``itemSelectionChanged`` handler, and ``_set_table_rows``, which
    replaces the rows and ids and restores the selection afterwards: the
    stored id's row is reselected and ``select_row`` re-applies the side
    effects; when the id no longer exists, ``on_selection_lost`` runs.
    """

    def __init__(self, window: "MainWindow", **kwargs) -> None:
        super().__init__(**kwargs)
        self.window = window
        self.storage = window.storage
        self._selected_id: int | None = None
        self._ids: list[int] = []  # row ids in display order
        self._syncing = False  # True while the table is rebuilt programmatically

    @property
    def table(self) -> QTableWidget:
        """The screen's table widget (implemented by the subclass)."""
        raise NotImplementedError

    def select_row(self, row_index: int) -> None:
        """Apply the selection side effects of the row at ``row_index``."""
        raise NotImplementedError

    def on_selection_lost(self) -> None:
        """Hook run when the selected row no longer exists after a rebuild."""

    def _on_selection(self) -> None:
        if self._syncing:
            return
        selected = self.table.selectedItems()
        if selected:
            self.select_row(selected[0].row())

    def _set_table_rows(self, rows: list[tuple], ids: list[int]) -> None:
        """Replace the table rows and ids, then restore the selection."""
        self._ids = ids
        self._syncing = True
        set_table_rows(self.table, rows)
        self._syncing = False
        if self._selected_id not in self._ids:
            self._selected_id = None
            self.on_selection_lost()
            return
        row = self._ids.index(self._selected_id)
        self._syncing = True
        self.table.selectRow(row)
        self._syncing = False
        self.select_row(row)  # re-apply the selection side effects


class CbsManagerScreen(SelectableTableScreen):
    """CBS overview tab: templates as a selectable table, actions in the toolbar.

    Double-clicking a template row opens its entry editor tab; the name input
    below the table is used for New and Rename.
    """

    def __init__(self, window: "MainWindow", **kwargs) -> None:
        super().__init__(window, **kwargs)
        self.title_label = QLabel()
        apply_title_role(self.title_label)
        self.templates_table = make_table(["Template", "Kind"])
        self.column_widths = ColumnWidths(
            self.templates_table, window.settings, "cbs-templates"
        )
        self.templates_table.itemSelectionChanged.connect(self._on_selection)
        self.templates_table.cellDoubleClicked.connect(self._on_double_click)
        self.sort = TableSort(self.templates_table, on_change=self.refresh)

        self.name_input = make_line_edit("")
        self.error_label = make_error_label()

        layout = QVBoxLayout(self)
        layout.addWidget(self.title_label)
        layout.addWidget(self.templates_table)
        layout.addWidget(self.error_label)
        layout.addWidget(self.name_input)

        self.retranslate()

    @property
    def table(self) -> QTableWidget:
        """The templates table."""
        return self.templates_table

    def retranslate(self) -> None:
        """Re-apply the active language to all visible texts of this screen."""
        self.title_label.setText(tr("CBS templates"))
        retranslate_table(self.templates_table)
        self.name_input.setPlaceholderText(tr("Template name"))
        self.refresh()

    def refresh(self) -> None:
        """Rebuild the template table, keeping the selection if possible."""
        templates = self.storage.list_templates()
        rows = [
            (
                trf("{name} (built-in)", name=template.name)
                if template.is_builtin
                else template.name,
                tr("built-in") if template.is_builtin else tr("user"),
            )
            for template in templates
        ]
        rows, ids = self.sort.apply(rows, [template.id for template in templates])
        self._set_table_rows(rows, ids)

    def _on_double_click(self, row: int, column: int) -> None:
        """Open the double-clicked template in its own editor tab."""
        if 0 <= row < len(self._ids):
            template = self.storage.get_template(self._ids[row])
            if template is not None:
                self.open_template(template)

    def select_row(self, row_index: int) -> None:
        """Select a template row by its index in the table."""
        if 0 <= row_index < len(self._ids):
            template = self.storage.get_template(self._ids[row_index])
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
            self.error_label.setText(tr("select a template first"))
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
            self.error_label.setText(tr("select a template first"))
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
            self.error_label.setText(tr("select a template first"))
            return
        self.open_template(template)

    def open_template(self, template) -> None:
        """Ask the main window to open the template's editor tab."""
        self.window.open_template(template)


class CbsEntriesScreen(SelectableTableScreen):
    """Entry editor tab for one CBS template.

    The entries are a selectable table; the selected entry's details appear in
    the form below the list, and the toolbar actions (Add, Save, Up, Down, In,
    Out, Delete) apply to the selection.
    """

    title_changed = Signal(str)

    def __init__(self, window: "MainWindow", **kwargs) -> None:
        super().__init__(window, **kwargs)
        self.template = None

        self.title_label = QLabel("")
        apply_title_role(self.title_label)
        self.entries_table = make_table(["Code", "Description"], sortable=False)
        self.column_widths = ColumnWidths(
            self.entries_table, window.settings, "cbs-entries"
        )
        self.entries_table.itemSelectionChanged.connect(self._on_selection)

        self.error_label = make_error_label()

        # detail form below the list: shows the selected entry (blank for a new one)
        self.code_input = make_line_edit("", 100)
        self.desc_input = make_line_edit("")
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

        self.retranslate()

    @property
    def table(self) -> QTableWidget:
        """The entries table."""
        return self.entries_table

    def retranslate(self) -> None:
        """Re-apply the active language to all visible texts of this screen."""
        retranslate_table(self.entries_table)
        self.code_input.setPlaceholderText(tr("Code"))
        self.desc_input.setPlaceholderText(tr("Description"))
        self.refresh()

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
        self.parent_combo.clear()
        self.parent_combo.addItem(tr(TOP_LEVEL_LABEL), userData=None)
        for entry in entries:
            self.parent_combo.addItem(
                localized_entry_label(self.template, entry), userData=entry.id
            )
        self.parent_combo.setCurrentIndex(0)
        self._set_table_rows(
            [
                (
                    INDENT * depths.get(entry.id, 0) + entry.code,
                    localized_entry_title(self.template, entry),
                )
                for entry in entries
            ],
            [entry.id for entry in entries],
        )

    def on_selection_lost(self) -> None:
        """Clear the detail form when the selected entry no longer exists."""
        self.clear_form()

    def select_row(self, row_index: int) -> None:
        """Select an entry row by its index in the table."""
        if 0 <= row_index < len(self._ids) and self.template is not None:
            entry = self.template.entry_by_id(self._ids[row_index])
            if entry is not None:
                self.select_entry(entry)

    def select_entry(self, entry) -> None:
        """Select an entry row and show its details in the form below the list."""
        self._selected_id = entry.id
        self._fill_form(entry)
        self.error_label.setText("")

    def _selected_entry(self):
        if self._selected_id is None or self.template is None:
            return None
        return self.template.entry_by_id(self._selected_id)

    def _require_selection(self):
        entry = self._selected_entry()
        if entry is None:
            self.error_label.setText(tr("select an entry first"))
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
