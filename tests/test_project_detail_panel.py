"""Tests for the line-item editor panel: allocations, units, notes."""
import pytest
from PySide6.QtCore import QLocale, QSettings, Qt
from PySide6.QtWidgets import (
    QAbstractItemDelegate,
    QAbstractItemView,
    QApplication,
    QComboBox,
    QHeaderView,
    QMessageBox,
    QTreeWidget,
)
from pinke.app import MainWindow
from pinke.ui_columns import ColumnWidths
from pinke.ui_tables import make_table
from ui_helpers import (
    confirm_dialog,
    project_total_text,
    trigger_action,
    tree_items,
    tree_headers,
    item_rows,
    select_item_row,
    make_project,
    open_project_tab,
    items_header,
    seeded_db_copy,
    restart_window,
    drag_handle,
    settle,
)


def grand_total_texts(panel):
    """The grand-total texts of the table's last row (local, project currency)."""
    local_cell, default_cell = panel.grand_total_cells()
    return (local_cell.text(), default_cell.text())


def set_alloc_qty(panel, qty, row=0):
    """Enter a quantity into an allocation-table row of the item panel."""
    panel.alloc_table.item(row, panel.QUANTITY_COL).setText(str(qty))
    QApplication.processEvents()  # run the deferred empty-row append



def _template_entries(window, project):
    template = window.storage.get_template(project.cbs_template_id)
    return window.storage.entries_for_template(template.id)


def _combo_codes(combo):
    return [combo.itemData(index) for index in range(combo.count())]


def _visible_columns(header):
    """The visible column indices of a header, in visual order."""
    return sorted(
        (c for c in range(header.count()) if not header.isSectionHidden(c)),
        key=lambda c: header.visualIndex(c),
    )


def _set_alloc_choice(panel, row, col, text, value):
    """Set a phase/subproject cell of the allocation table (text + id)."""
    cell = panel.alloc_table.item(row, col)
    cell.setText(text)
    cell.setData(Qt.ItemDataRole.UserRole, value)
    QApplication.processEvents()  # run the deferred empty-row append


def _pick_combo_cell_via_editor(panel, qapp, row, col, value):
    """Pick a combo-cell value through the real editor commit path of the view."""
    table = panel.alloc_table
    table.editItem(table.item(row, col))
    qapp.processEvents()
    combo = table.viewport().findChildren(QComboBox)[-1]
    combo.setCurrentIndex(combo.findData(value))
    table.commitData(combo)
    table.closeEditor(combo, QAbstractItemDelegate.EndEditHint.NoHint)
    qapp.processEvents()



def make_phase_sub(window, project):
    """Create one phase and one subproject on the project and return them."""
    return (
        window.storage.create_phase(project.id, "Planung"),
        window.storage.create_subproject(project.id, "Building"),
    )


def fill_complete_row(panel, phase, sub, qty="1", row=0):
    """Set phase, subproject and quantity of an allocation row (a complete row:
    both phase and subproject assigned, so the row survives Save)."""
    _set_alloc_choice(panel, row, panel.PHASE_COL, phase.name, phase.id)
    _set_alloc_choice(panel, row, panel.SUBPROJECT_COL, sub.name, sub.id)
    set_alloc_qty(panel, qty, row=row)


def test_detail_panel_unit_defaults_to_no_unit_and_lists_configured_units(window):
    """A new item starts without a unit; the picker offers the empty entry and the units."""
    project = make_project(window)
    detail = open_project_tab(window, project)
    trigger_action(window, "Add item")
    panel = detail.panel
    assert panel.unit_label.text() == "Unit of measure"
    assert [panel.unit_combo.itemData(i) for i in range(panel.unit_combo.count())] == [
        None,
        "h",
        "kg",
        "m",
        "m2",
        "m3",
        "pc",
    ]
    assert panel.unit_combo.itemText(1) == "h (Work hours)"
    assert panel.field_values()["unit_code"] == ""


@pytest.mark.slow
def test_item_notes_height_persists_across_restarts(tmp_path, qtbot, qapp):
    """A user-adjusted Notes height in the item panel is saved and restored."""
    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)
    win = MainWindow(str(seeded_db_copy(tmp_path, "app.db")), settings=settings)
    qtbot.addWidget(win)
    project = make_project(win)
    detail = open_project_tab(win, project)
    win.show()
    settle(qapp)
    detail.add_item()
    panel = detail.panel
    panel.show()
    settle(qapp)
    before = panel.notes.height()
    drag_handle(qapp, panel.notes.handle, 60)  # same effect as a user drag
    saved = int(str(settings.value("itemPanel/notesHeight")))
    assert saved > before + 30
    assert panel.notes.height() == saved
    win2 = restart_window(win, qtbot)
    detail2 = open_project_tab(win2, win2.storage.list_projects()[0])
    detail2.add_item()
    win2.show()
    settle(qapp)
    # the push-mode field applies the saved height at construction already
    assert abs(detail2.panel.notes.height() - saved) <= 4


def test_alloc_table_totals_row_is_readonly_last_row(window, qapp):
    """The grand totals are the table's last row (read-only); new entries are
    made in the second-to-last row."""
    project = make_project(window)
    phase, sub = make_phase_sub(window, project)
    detail = open_project_tab(window, project)
    detail.add_item()
    panel = detail.panel
    fill_complete_row(panel, phase, sub, "2")
    qapp.processEvents()
    panel.price_input.setText("10")
    table = panel.alloc_table
    totals_row = table.rowCount() - 1
    assert table.item(totals_row, panel.PHASE_COL).text() == "Grand total"
    assert grand_total_texts(panel) == ("SFr. 20", "SFr. 20")
    # the whole totals row is read-only
    for col in range(5):
        assert not (table.item(totals_row, col).flags() & Qt.ItemFlag.ItemIsEditable)
    # the empty data row sits before the totals row and is where new entries go
    assert table.rowCount() == 3
    assert table.item(1, panel.QUANTITY_COL).text() == ""
    assert table.item(1, panel.PHASE_COL).text() == "—"
    # allocations() ignores the totals row
    assert panel.allocations() == [(phase.id, sub.id, "2")]


def test_detail_save_without_unit_stores_direct_cost(window):
    """With the checkbox unchecked, the quantity column takes the cost directly;
    Save stores use_unit false, the total is the amount, and the tree shows "-"."""
    project = make_project(window)
    phase, sub = make_phase_sub(window, project)
    detail = open_project_tab(window, project)
    trigger_action(window, "Add item")
    panel = detail.panel
    panel.description_input.setText("travel")
    fill_complete_row(panel, phase, sub, "200")  # direct cost in local currency
    panel._select_code("011")
    panel.use_unit_checkbox.setChecked(False)
    assert panel.price_input.text() == ""  # empty locked price field is fine
    panel.save_button.click()
    assert panel.error_label.text() == ""
    item = window.storage.line_items_for_project(project.id)[0]
    assert item.use_unit is False
    assert item.quantity == 200.0
    assert item.total_default == 200.0
    assert project_total_text(detail) == "SFr. 200"

    row = item_rows(detail)[0]
    assert row.text(2) == "-"  # Qty column
    assert row.text(3) == "-"  # Unit price column
    assert row.text(4) == "SFr. 200"  # "Local total" column

    # edit mode: checkbox unchecked, fields locked, cost column headed "Total"
    # (item currency = project currency: the entered cost is the item's total)
    assert not panel.use_unit_checkbox.isChecked()
    assert not panel.unit_combo.isEnabled() and not panel.price_input.isEnabled()
    assert panel.alloc_table.horizontalHeaderItem(panel.QUANTITY_COL).text() == "Total"
    assert panel.field_values()["use_unit"] is False


def test_alloc_table_choices_limited_to_the_projects_entries(window):
    """The phase/subproject combos offer the project's own entries plus the empty one."""
    project = make_project(window)
    other = make_project(window, "Other")
    phase = window.storage.create_phase(project.id, "Planning")
    foreign_phase = window.storage.create_phase(other.id, "Foreign")
    sub = window.storage.create_subproject(project.id, "Part A")
    detail = open_project_tab(window, project)
    detail.add_item()
    panel = detail.panel
    assert ("—", None) in panel._phase_delegate.choices
    assert ("Planning", phase.id) in panel._phase_delegate.choices
    assert ("Foreign", foreign_phase.id) not in panel._phase_delegate.choices
    assert ("—", None) in panel._subproject_delegate.choices
    assert ("Part A", sub.id) in panel._subproject_delegate.choices


def test_save_drops_rows_without_phase_or_subproject(window, qapp):
    """Allocation rows without both a phase and a subproject are deleted on
    Save: they are not stored and disappear from the reloaded panel."""
    project = make_project(window)
    phase, sub = make_phase_sub(window, project)
    detail = open_project_tab(window, project)
    detail.add_item()
    panel = detail.panel
    panel.description_input.setText("a")
    panel.price_input.setText("10")
    panel._select_code("011")
    fill_complete_row(panel, phase, sub, "2")  # row 0 complete -> row 1 appended
    _set_alloc_choice(panel, 1, panel.PHASE_COL, phase.name, phase.id)  # phase only
    set_alloc_qty(panel, "5", row=1)  # -> row 2 appended
    _set_alloc_choice(panel, 2, panel.SUBPROJECT_COL, sub.name, sub.id)  # subproject only
    set_alloc_qty(panel, "7", row=2)
    panel.save_button.click()
    qapp.processEvents()
    assert panel.error_label.text() == ""
    items = window.storage.line_items_for_project(project.id)
    assert len(items) == 1
    assert items[0].quantity == 2.0  # only the complete row counts
    allocs = window.storage.allocations_for_item(items[0].id)
    assert [(a.phase_id, a.subproject_id, a.quantity) for a in allocs] == [
        (phase.id, sub.id, 2.0)
    ]
    # the reloaded panel shows only the stored row, the empty row, and the totals row
    assert panel.alloc_table.rowCount() == 3
    assert panel.alloc_table.item(0, panel.QUANTITY_COL).text() == "2"
    assert panel.alloc_table.item(2, panel.PHASE_COL).text() == "Grand total"


def test_edit_mode_has_empty_row_for_adding_costs(window, qapp):
    """Opening an existing item appends one empty row at the end of the
    allocation table; filling it adds the cost on save."""
    project = make_project(window)
    phase = window.storage.create_phase(project.id, "Planung")
    sub = window.storage.create_subproject(project.id, "Building")
    detail = open_project_tab(window, project)
    item = window.storage.add_line_item(project.id, "Parcel", 2, 10.0, "011")
    window.storage.set_allocations(item.id, [(phase.id, sub.id, 2.0)])
    detail.refresh()
    select_item_row(detail, 0)
    panel = detail.panel
    qapp.processEvents()
    # stored row + trailing empty data row + totals row
    assert panel.alloc_table.rowCount() == 3
    assert panel.alloc_table.item(0, panel.QUANTITY_COL).text() == "2"
    assert panel.alloc_table.item(1, panel.QUANTITY_COL).text() == ""
    assert panel.alloc_table.item(2, panel.PHASE_COL).text() == "Grand total"
    # fill the empty row with another combination (phase + second subproject)
    sub2 = window.storage.create_subproject(project.id, "Process")
    _set_alloc_choice(panel, 1, panel.PHASE_COL, "Planung", phase.id)
    _set_alloc_choice(panel, 1, panel.SUBPROJECT_COL, "Process", sub2.id)
    set_alloc_qty(panel, "3", row=1)
    qapp.processEvents()
    assert panel.alloc_table.rowCount() == 4  # another empty row before the totals row
    panel.save_button.click()
    qapp.processEvents()
    assert panel.error_label.text() == ""
    allocs = window.storage.allocations_for_item(item.id)
    assert [(a.phase_id, a.subproject_id, a.quantity) for a in allocs] == [
        (phase.id, sub.id, 2.0),
        (phase.id, sub2.id, 3.0),
    ]
    assert window.storage.line_items_for_project(project.id)[0].quantity == 5.0


def test_alloc_table_total_columns_follow_unit_of_measure_and_currency(window):
    """Total columns follow the item's state: hidden for direct costs, the
    project-currency "Total" only on currency mismatch, and the local column
    labeled "Total" when both currencies match."""
    project = make_project(window)
    detail = open_project_tab(window, project)
    detail.add_item()
    panel = detail.panel
    table = panel.alloc_table
    panel.price_input.setText("50")
    set_alloc_qty(panel, "2")

    # unit of measure + project currency: a single total column labeled "Total"
    assert panel.use_unit_checkbox.isChecked()
    assert table.horizontalHeaderItem(panel.TOTAL_LOCAL_COL).text() == "Total"
    assert not table.isColumnHidden(panel.TOTAL_LOCAL_COL)
    assert table.isColumnHidden(panel.TOTAL_DEFAULT_COL)
    assert table.item(0, panel.TOTAL_LOCAL_COL).text() == "SFr. 100"

    # unit of measure + foreign currency: "Local total" plus the converted "Total"
    panel.currency_combo.setCurrentIndex(panel.currency_combo.findData("EUR"))
    assert table.horizontalHeaderItem(panel.TOTAL_LOCAL_COL).text() == "Local total"
    assert not table.isColumnHidden(panel.TOTAL_LOCAL_COL)
    assert not table.isColumnHidden(panel.TOTAL_DEFAULT_COL)
    assert table.horizontalHeaderItem(panel.TOTAL_DEFAULT_COL).text() == "Total"
    assert table.item(0, panel.TOTAL_LOCAL_COL).text() == "100 €"
    assert table.item(0, panel.TOTAL_DEFAULT_COL).text() == "SFr. 100"  # rate 1.0

    # direct costs (no unit of measure) + foreign currency: the cost column is
    # headed "Local total", the local-total column is hidden
    panel.use_unit_checkbox.setChecked(False)
    assert table.horizontalHeaderItem(panel.QUANTITY_COL).text() == "Local total"
    assert table.isColumnHidden(panel.TOTAL_LOCAL_COL)
    assert not table.isColumnHidden(panel.TOTAL_DEFAULT_COL)
    set_alloc_qty(panel, "100")  # the quantity is now the direct cost in EUR
    assert table.item(0, panel.TOTAL_DEFAULT_COL).text() == "SFr. 100"
    # the grand total of the entered costs sits in the cost column's last cell,
    # and the entered cost displays with the currency (edit value stays raw)
    totals_row = table.rowCount() - 1
    assert table.item(totals_row, panel.QUANTITY_COL).text() == "100 €"
    assert table.item(0, panel.QUANTITY_COL).text() == "100"  # raw edit value
    assert panel._cost_delegate.displayText("100", QLocale()) == "100 €"

    # direct costs + project currency: cost column headed "Total", both total
    # columns hidden, grand total in the cost column's last cell
    panel.currency_combo.setCurrentIndex(panel.currency_combo.findData("CHF"))
    assert table.horizontalHeaderItem(panel.QUANTITY_COL).text() == "Total"
    assert table.isColumnHidden(panel.TOTAL_LOCAL_COL)
    assert table.isColumnHidden(panel.TOTAL_DEFAULT_COL)
    assert table.item(0, panel.QUANTITY_COL).text() == "100"  # the direct cost itself
    assert table.item(totals_row, panel.QUANTITY_COL).text() == "SFr. 100"
    assert panel._cost_delegate.displayText("100", QLocale()) == "SFr. 100"

    # back in unit mode the cost cells display the raw number again
    panel.use_unit_checkbox.setChecked(True)
    assert table.horizontalHeaderItem(panel.QUANTITY_COL).text() == "Quantity"
    assert panel._cost_delegate.displayText("100", QLocale()) == "100"
    assert table.item(totals_row, panel.QUANTITY_COL).text() == ""


def test_save_with_duplicate_phase_subproject_combination_fails(window):
    """Two rows with the same (phase, subproject) combination are rejected."""
    project = make_project(window)
    phase = window.storage.create_phase(project.id, "Planning")
    detail = open_project_tab(window, project)
    detail.add_item()
    panel = detail.panel
    panel.description_input.setText("a")
    panel.price_input.setText("10")
    panel._select_code("011")
    sub = window.storage.create_subproject(project.id, "Part A")
    _set_alloc_choice(panel, 0, panel.PHASE_COL, "Planning", phase.id)
    _set_alloc_choice(panel, 0, panel.SUBPROJECT_COL, "Part A", sub.id)
    set_alloc_qty(panel, "1")  # row 1 appended
    _set_alloc_choice(panel, 1, panel.PHASE_COL, "Planning", phase.id)
    _set_alloc_choice(panel, 1, panel.SUBPROJECT_COL, "Part A", sub.id)
    set_alloc_qty(panel, "2", row=1)
    panel.save_button.click()
    assert "only once" in panel.error_label.text()
    assert window.storage.line_items_for_project(project.id) == []


def test_save_stores_allocations_and_sums_the_quantity(window):
    """Saving stores the allocation rows; the item's quantity is their sum."""
    project = make_project(window)
    phase = window.storage.create_phase(project.id, "Planning")
    sub = window.storage.create_subproject(project.id, "Part A")
    sub_b = window.storage.create_subproject(project.id, "Part B")
    detail = open_project_tab(window, project)
    detail.add_item()
    panel = detail.panel
    panel.description_input.setText("a")
    panel.price_input.setText("10")
    panel._select_code("011")
    _set_alloc_choice(panel, 0, panel.PHASE_COL, "Planning", phase.id)
    _set_alloc_choice(panel, 0, panel.SUBPROJECT_COL, "Part A", sub.id)
    set_alloc_qty(panel, "2")  # row 0 filled -> row 1 appended
    _set_alloc_choice(panel, 1, panel.PHASE_COL, "Planning", phase.id)
    _set_alloc_choice(panel, 1, panel.SUBPROJECT_COL, "Part B", sub_b.id)
    set_alloc_qty(panel, "3", row=1)  # row 1: another combination, qty 3
    panel.save_button.click()
    assert panel.error_label.text() == ""
    items = window.storage.line_items_for_project(project.id)
    assert len(items) == 1
    assert items[0].quantity == 5.0
    assert items[0].total_default == 50.0
    allocs = window.storage.allocations_for_item(items[0].id)
    assert [(a.phase_id, a.subproject_id, a.quantity) for a in allocs] == [
        (phase.id, sub.id, 2.0),
        (phase.id, sub_b.id, 3.0),
    ]
    # edit mode shows the stored rows, one empty row, and the totals row
    assert panel.alloc_table.rowCount() == 4
    assert panel.alloc_table.item(0, panel.QUANTITY_COL).text() == "2"
    assert panel.alloc_table.item(2, panel.QUANTITY_COL).text() == ""
    assert panel.alloc_table.item(2, panel.PHASE_COL).text() == "—"
    assert panel.alloc_table.item(3, panel.PHASE_COL).text() == "Grand total"


def test_detail_selecting_item_prefills_unit(window):
    """Selecting a line-item row opens the panel with its stored unit preselected."""
    project = make_project(window)
    window.storage.add_line_item(project.id, "Parcel", 2, 10.0, "011", unit_code="pc")
    detail = open_project_tab(window, project)
    select_item_row(detail, 0)
    panel = detail.panel
    assert not panel.creating
    assert panel.field_values()["unit_code"] == "pc"


def test_single_click_opens_combo_editor(window, qapp):
    """A single click on a phase/subproject cell opens its combo editor."""
    from PySide6.QtCore import QEvent, QPointF
    from PySide6.QtGui import QMouseEvent

    project = make_project(window)
    make_phase_sub(window, project)
    detail = open_project_tab(window, project)
    detail.add_item()
    panel = detail.panel
    qapp.processEvents()
    table = panel.alloc_table
    viewport = table.viewport()
    for col in (panel.PHASE_COL, panel.SUBPROJECT_COL):
        cell = table.item(0, col)
        rect = table.visualItemRect(cell)
        pos = rect.center()
        event = QMouseEvent(
            QEvent.Type.MouseButtonRelease,
            QPointF(pos),
            QPointF(viewport.mapToGlobal(pos)),
            Qt.MouseButton.LeftButton,
            Qt.MouseButton.LeftButton,
            Qt.KeyboardModifier.NoModifier,
        )
        QApplication.sendEvent(viewport, event)
        qapp.processEvents()
        editors = viewport.findChildren(QComboBox)
        assert editors, f"single click did not open the combo editor in column {col}"
        table.closeEditor(editors[-1], QAbstractItemDelegate.EndEditHint.NoHint)
        qapp.processEvents()


def test_alloc_combo_pick_via_editor_keeps_ids_on_save(window, qapp):
    """Regression: picking phase/subproject in the combo editor (the view's
    real commit path) must store the ids — the auto-appended empty row must not
    clobber the delegate's pending UserRole write inside setModelData."""
    project = make_project(window)
    phase = window.storage.create_phase(project.id, "Planung")
    sub = window.storage.create_subproject(project.id, "Building")
    detail = open_project_tab(window, project)
    window.storage.add_line_item(project.id, "Parcel", 1, 10.0, "011")
    detail.refresh()
    select_item_row(detail, 0)
    panel = detail.panel
    qapp.processEvents()

    _pick_combo_cell_via_editor(panel, qapp, 0, panel.PHASE_COL, phase.id)
    _pick_combo_cell_via_editor(panel, qapp, 0, panel.SUBPROJECT_COL, sub.id)
    qapp.processEvents()
    assert panel.allocations() == [(phase.id, sub.id, "1")]
    panel.save_button.click()
    qapp.processEvents()
    assert panel.error_label.text() == ""
    allocs = window.storage.allocations_for_item(panel.item_id)
    assert [(a.phase_id, a.subproject_id, a.quantity) for a in allocs] == [
        (phase.id, sub.id, 1.0)
    ]
    # the reloaded edit panel shows the names, not the empty entry
    assert panel.alloc_table.item(0, panel.PHASE_COL).text() == "Planung"
    assert panel.alloc_table.item(0, panel.SUBPROJECT_COL).text() == "Building"


def test_alloc_table_appends_row_computes_and_fits_height(window):
    """Filling the last allocation row appends an empty one; totals are computed,
    read-only, color-distinguished, and the table height follows the row count."""
    project = make_project(window)
    detail = open_project_tab(window, project)
    detail.add_item()
    panel = detail.panel
    assert panel.alloc_table.rowCount() == 2  # empty data row + totals row
    height_one_row = panel.alloc_table.maximumHeight()

    panel.price_input.setText("10")
    set_alloc_qty(panel, "2")  # fills row 0 -> a new empty row is inserted before the totals
    assert panel.alloc_table.rowCount() == 3
    assert panel.alloc_table.item(0, panel.TOTAL_LOCAL_COL).text() == "SFr. 20"
    assert panel.alloc_table.item(0, panel.TOTAL_DEFAULT_COL).text() == "SFr. 20"
    assert grand_total_texts(panel) == ("SFr. 20", "SFr. 20")

    # the computed cells are read-only and color-distinguished from editable ones
    local_cell = panel.alloc_table.item(0, panel.TOTAL_LOCAL_COL)
    qty_cell = panel.alloc_table.item(0, panel.QUANTITY_COL)
    assert not (local_cell.flags() & Qt.ItemFlag.ItemIsEditable)
    assert local_cell.background() != qty_cell.background()

    # the table height grows with the row count (fixed height = content height)
    assert panel.alloc_table.maximumHeight() > height_one_row
    assert panel.alloc_table.minimumHeight() == panel.alloc_table.maximumHeight()


def test_detail_save_persists_unit_and_prefills_on_edit(window):
    """Saving stores the picked unit; reopening the item prefills the picker."""
    project = make_project(window)
    phase, sub = make_phase_sub(window, project)
    detail = open_project_tab(window, project)
    trigger_action(window, "Add item")
    panel = detail.panel
    panel.description_input.setText("a")
    fill_complete_row(panel, phase, sub, "8")
    panel.price_input.setText("120")
    panel._select_code("011")
    panel.unit_combo.setCurrentIndex(panel.unit_combo.findData("h"))
    panel.save_button.click()
    item = window.storage.line_items_for_project(project.id)[0]
    assert item.unit_code == "h"
    assert panel.field_values()["unit_code"] == "h"  # edit mode prefilled

    # change the unit and save
    panel.unit_combo.setCurrentIndex(panel.unit_combo.findData("pc"))
    panel.save_button.click()
    assert window.storage.line_items_for_project(project.id)[0].unit_code == "pc"

    # the empty entry clears the unit
    panel.unit_combo.setCurrentIndex(0)
    panel.save_button.click()
    assert window.storage.line_items_for_project(project.id)[0].unit_code is None


def test_detail_panel_notes_roundtrip(window):
    """Notes entered in the panel are stored and shown again in edit mode."""
    project = make_project(window)
    phase, sub = make_phase_sub(window, project)
    detail = open_project_tab(window, project)
    detail.add_item()
    panel = detail.panel
    assert panel.notes_edit.toPlainText() == ""  # empty for a new item
    panel.description_input.setText("a")
    fill_complete_row(panel, phase, sub, "1")
    panel.price_input.setText("50")
    panel.notes_edit.setPlainText("call the supplier")
    panel._select_code("011")
    panel.save_button.click()
    item = window.storage.line_items_for_project(project.id)[0]
    assert item.notes == "call the supplier"
    assert not panel.creating  # edit mode after save
    assert panel.notes_edit.toPlainText() == "call the supplier"
    # reopening the item fills the notes field from storage
    panel.show_item(project, item)
    assert panel.notes_edit.toPlainText() == "call the supplier"
    # editing the notes and saving updates storage
    panel.notes_edit.setPlainText("updated note")
    panel.save_button.click()
    assert window.storage.line_items_for_project(project.id)[0].notes == "updated note"


def test_detail_panel_new_item_starts_with_one_empty_alloc_row(window):
    """A new line item starts with one empty allocation row; totals follow qty x price."""
    project = make_project(window)
    detail = open_project_tab(window, project)
    detail.add_item()
    panel = detail.panel
    # one empty data row + the grand-total row
    assert panel.alloc_table.rowCount() == 2
    assert panel.alloc_table.item(0, panel.QUANTITY_COL).text() == ""
    assert panel.alloc_table.item(1, panel.PHASE_COL).text() == "Grand total"
    assert grand_total_texts(panel) == ("SFr. 0", "SFr. 0")  # no quantity yet
    panel.price_input.setText("50")
    # still no quantity: the row totals stay empty
    assert panel.alloc_table.item(0, panel.TOTAL_LOCAL_COL).text() == ""
    assert grand_total_texts(panel)[0] == "SFr. 0"
    set_alloc_qty(panel, "2")  # fills the row, inserts a new empty row before the totals
    assert panel.alloc_table.rowCount() == 3
    assert panel.alloc_table.item(0, panel.TOTAL_LOCAL_COL).text() == "SFr. 100"
    assert panel.alloc_table.item(0, panel.TOTAL_DEFAULT_COL).text() == "SFr. 100"
    assert grand_total_texts(panel) == ("SFr. 100", "SFr. 100")
