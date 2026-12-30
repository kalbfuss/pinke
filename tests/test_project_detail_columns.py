"""Tests for column widths and group columns in the project detail tree."""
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


def test_tree_group_columns_legacy_item_without_allocations(window):
    """A legacy item without stored allocations shows its full total in the
    Grand total column and dashes in the group cells without costs."""
    project = make_project(window)
    phase = window.storage.create_phase(project.id, "Planning")
    sub = window.storage.create_subproject(project.id, "Part A")
    detail = open_project_tab(window, project)
    window.storage.add_line_item(project.id, "a", 2, 50.0, "011")  # no allocations
    detail.refresh()
    item_row = item_rows(detail)[0]
    assert tree_headers(detail.items_tree)[6:] == ["Part A", "Total", "Grand total"]
    assert item_row.text(6) == "-"
    assert item_row.text(7) == "-"  # zero phase total shown as a dash
    assert item_row.text(8) == "SFr. 100"  # the whole quantity counts as unassigned


def test_items_tree_ignores_stored_column_configuration(tmp_path, qtbot, qapp):
    """A persisted column configuration for the items table (including removed
    keys like `details`/`total_default`) is ignored without error: the fixed
    columns are shown and the stored settings are not rewritten."""
    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)
    settings.setValue(
        "columns/project-itemsVisible", "code,qty,currency,details,total_default"
    )
    settings.setValue(
        "columns/project-itemsOrder",
        "code,total,description,qty,price,currency,total_default",
    )
    win = MainWindow(str(seeded_db_copy(tmp_path, "app.db")), settings=settings)
    qtbot.addWidget(win)
    project = make_project(win)
    detail = open_project_tab(win, project)
    win.show()
    qapp.processEvents()
    assert detail.column_config.visible_keys() == ["code", "description"]
    header = items_header(detail)
    assert not header.isSectionHidden(0) and not header.isSectionHidden(1)
    assert header.isSectionHidden(2)  # Qty stays hidden despite stored config
    assert header.isSectionHidden(4)  # "Local total" hidden
    assert header.isSectionHidden(5)  # Currency hidden
    assert not header.sectionsMovable()
    assert settings.value("columns/project-itemsVisible") == (
        "code,qty,currency,details,total_default"
    )
    headers = tree_headers(detail.items_tree)
    assert "Total" not in headers[:6]  # no static "Total" column
    assert headers[-1] == "Grand total"


def test_tree_group_columns_phase_without_subproject_counts_in_phase_total(window):
    """An allocation with a phase but no subproject lands only in the phase
    Total and the Grand total; one with a subproject but no phase only in the
    Grand total."""
    project = make_project(window)
    phase = window.storage.create_phase(project.id, "Planning")
    sub = window.storage.create_subproject(project.id, "Part A")
    detail = open_project_tab(window, project)
    item = window.storage.add_line_item(project.id, "a", 3, 10.0, "011")
    window.storage.set_allocations(
        item.id, [(phase.id, None, 1.0), (None, sub.id, 2.0)]
    )
    detail.refresh()
    item_row = item_rows(detail)[0]
    assert tree_headers(detail.items_tree)[6:] == ["Part A", "Total", "Grand total"]
    assert item_row.text(6) == "-"  # (Planning, Part A): no such combination
    assert item_row.text(7) == "SFr. 10"  # phase Total includes the no-subproject row
    assert item_row.text(8) == "SFr. 30"  # Grand total includes both rows


@pytest.mark.slow
def test_items_tree_dragged_width_survives_restart(tmp_path, qtbot, qapp):
    """A column width dragged in the items tree is restored after a restart."""
    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)
    win = MainWindow(str(seeded_db_copy(tmp_path, "app.db")), settings=settings)
    qtbot.addWidget(win)
    project = make_project(win)
    win.storage.add_line_item(project.id, "a", 2, 50.0, "011")
    detail = open_project_tab(win, project)
    win.show()
    settle(qapp)
    header = items_header(detail)
    description = 1
    header.resizeSection(description, 333)  # user drag
    settle(qapp)
    assert header.sectionSize(description) == 333
    win2 = restart_window(win, qtbot)
    detail2 = open_project_tab(win2, win2.storage.list_projects()[0])
    win2.show()
    settle(qapp)
    assert items_header(detail2).sectionSize(description) == 333


def test_tree_zero_and_missing_costs_shown_as_dash(window):
    """Missing or zero costs in the items tree are shown as "-": a
    (phase, subproject) column without allocation, a zero phase "Total",
    a zero "Grand total", and a zero "Local total"."""
    project = make_project(window)
    phase = window.storage.create_phase(project.id, "Planning")
    sub = window.storage.create_subproject(project.id, "Part A")
    detail = open_project_tab(window, project)
    item = window.storage.add_line_item(project.id, "a", 2, 0.0, "011")  # zero total
    window.storage.set_allocations(item.id, [(phase.id, None, 2.0)])
    detail.refresh()
    item_row = item_rows(detail)[0]
    assert item_row.text(4) == "-"  # zero "Local total"
    assert item_row.text(6) == "-"  # (Planning, Part A): no allocation
    assert item_row.text(7) == "-"  # zero phase "Total"
    assert item_row.text(8) == "-"  # zero "Grand total"
    entry_row = [r for r in tree_items(detail.items_tree) if r.data(0, Qt.ItemDataRole.UserRole)[0] == "entry" and r.data(0, Qt.ItemDataRole.UserRole)[1] == "011"][0]
    assert entry_row.text(4) == "-"  # entry row: no local-currency total
    assert entry_row.text(8) == "-"  # zero aggregate


def test_tree_subprojects_without_phases_show_unnamed_group(window):
    """With subprojects but no phases, the subproject columns appear in one
    group without a phase band; the Grand total is the last column."""
    project = make_project(window)
    sub = window.storage.create_subproject(project.id, "Part A")
    detail = open_project_tab(window, project)
    item = window.storage.add_line_item(project.id, "a", 2, 10.0, "011")
    window.storage.set_allocations(item.id, [(None, sub.id, 2.0)])
    detail.refresh()
    tree = detail.items_tree
    assert tree_headers(tree)[6:] == ["Part A", "Grand total"]
    assert detail.group_band.isHidden()  # no phases -> no band
    item_row = item_rows(detail)[0]
    assert item_row.text(6) == "SFr. 20"
    assert item_row.text(7) == "SFr. 20"


def test_items_tree_has_fixed_columns_and_no_config_button(window, qapp):
    """The items tree has no gear button and no columns configuration: the
    header sections are not movable, and of the static columns only the CBS code
    and the Description are visible next to the dynamic group columns."""
    project = make_project(window)
    detail = open_project_tab(window, project)
    qapp.processEvents()
    header = items_header(detail)
    assert not hasattr(detail.column_config, "button")  # no gear symbol
    assert not header.sectionsMovable()
    assert detail.column_config.visible_keys() == ["code", "description"]
    assert not header.isSectionHidden(0)  # CBS code
    assert not header.isSectionHidden(1)  # Description
    for column in (2, 3, 4, 5):  # Qty, Unit price, Local total, Currency
        assert header.isSectionHidden(column)
    assert tree_headers(detail.items_tree)[-1] == "Grand total"  # groups unchanged
    # no visibility/order configuration is written for the items tree
    assert window.settings.value("columns/project-itemsVisible") is None
    assert window.settings.value("columns/project-itemsOrder") is None


def test_items_tree_restores_persisted_widths_but_never_below_content(
    tmp_path, qtbot, qapp
):
    """Saved widths under columns/project-items are restored on start, but a
    column is never narrower than its content: a saved width below the content
    minimum is raised to the minimum."""
    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)
    settings.setValue(
        "columns/project-items",
        "code:400,description:20,qty:60,price:80,total:120,currency:70",
    )
    win = MainWindow(str(seeded_db_copy(tmp_path, "app.db")), settings=settings)
    qtbot.addWidget(win)
    project = make_project(win)
    win.storage.add_line_item(
        project.id, "a very long line item description text", 2, 50.0, "011"
    )
    detail = open_project_tab(win, project)
    win.show()
    settle(qapp)
    header = items_header(detail)
    widths = detail.column_widths
    assert header.sectionSize(0) == 400  # saved width restored
    # description: saved 20 px is below the content minimum -> raised to it
    assert header.sectionSize(1) == widths._minimum(1)
    assert header.sectionSize(1) > 20


def test_columned_views_have_no_cell_padding_stylesheet(window):
    """The spacing between columns comes from the column width, not from
    stylesheet cell padding: no columned view (overview tree, items tree,
    allocation table, make_table tables incl. dialogs) carries a padding
    rule, so header and content share the same column boundaries."""
    project = make_project(window)
    detail = open_project_tab(window, project)
    plain = make_table(["Code", "Label"], sortable=False)
    views = [
        window.overview.tree,
        detail.items_tree,
        detail.panel.alloc_table,
        plain,
    ]
    for view in views:
        assert "padding" not in view.styleSheet()
        assert "QAbstractItemView::item" not in view.styleSheet()
        assert "QHeaderView::section" not in view.styleSheet()


def test_items_tree_columns_fit_content_in_a_wide_window(window, qapp):
    """In a wide window the items tree does not stretch its last column to
    fill the width: every visible column is exactly as wide as its content
    (header label plus cell texts) needs."""
    project = make_project(window)
    window.storage.add_line_item(project.id, "a", 2, 50.0, "011")
    detail = open_project_tab(window, project)
    window.show()
    window.resize(1600, 900)
    settle(qapp)
    header = items_header(detail)
    widths = detail.column_widths
    assert header.sectionResizeMode(0) == QHeaderView.Interactive
    visible = _visible_columns(header)
    assert len(visible) > 1
    for column in visible:
        assert header.sectionSize(column) == widths._minimum(column)
    # the content-fitted columns leave unused space at the right
    used = sum(header.sectionSize(c) for c in visible)
    assert used < header.width()


def test_items_tree_column_grows_with_long_content(window, qapp):
    """A longer line-item description widens the Description column so the
    text is fully shown; the width follows the content automatically."""
    project = make_project(window)
    window.storage.add_line_item(project.id, "short", 1, 10.0, "011")
    detail = open_project_tab(window, project)
    window.show()
    settle(qapp)
    header = items_header(detail)
    widths = detail.column_widths
    description = 1  # the "Description" column
    before = header.sectionSize(description)
    assert before == widths._minimum(description)
    long_text = "A very long line item description that needs much more room"
    window.storage.add_line_item(project.id, long_text, 1, 20.0, "011")
    detail.refresh()
    settle(qapp)
    after = header.sectionSize(description)
    assert after == widths._minimum(description)
    assert after > before


def test_column_minimum_width_gives_content_spacing(window, qapp):
    """The content-based minimum column width is the content plus the spacing
    allowance: content fully visible, sufficient distance to the neighboring
    columns, and never narrower than the content."""
    project = make_project(window)
    window.storage.add_line_item(project.id, "a", 2, 50.0, "011")
    detail = open_project_tab(window, project)
    window.show()
    settle(qapp)
    tree = detail.items_tree
    header = items_header(detail)
    widths = detail.column_widths
    metrics = tree.fontMetrics()
    assert ColumnWidths.CELL_PADDING >= 16  # sufficient gap (~8 px per side)
    for column in _visible_columns(header):
        label = header.model().headerData(column, Qt.Orientation.Horizontal)
        widest = metrics.horizontalAdvance(str(label)) if label else 0
        for item in tree_items(tree):
            widest = max(widest, metrics.horizontalAdvance(item.text(column)))
        # never narrower than the content, plus the spacing allowance
        assert widths._minimum(column) >= widest + ColumnWidths.CELL_PADDING


def test_tree_group_columns_show_phase_and_subproject_totals(window):
    """Two-level grouping: a phase band above the header, one column per subproject
    headed with its name, a phase "Total" column, and the "Grand total" last."""
    project = make_project(window)
    phase = window.storage.create_phase(project.id, "Planning")
    sub = window.storage.create_subproject(project.id, "Part A")
    detail = open_project_tab(window, project)
    item = window.storage.add_line_item(project.id, "a", 5, 10.0, "011")
    window.storage.set_allocations(
        item.id, [(phase.id, sub.id, 2.0), (None, None, 3.0)]
    )
    detail.refresh()

    tree = detail.items_tree
    # columns: 6 = (Planning, Part A) headed "Part A", 7 = phase "Total", 8 = "Grand total"
    assert tree_headers(tree) == [
        "CBS code",
        "Description",
        "Qty",
        "Unit price",
        "Local total",
        "Currency",
        "Part A",
        "Total",
        "Grand total",
    ]
    # the first level (phase) is a labeled band above the column headers
    assert not detail.group_band.isHidden()
    assert [label for label, _x, _w in detail.group_band.group_rects()] == ["Planning"]
    # the band span covers the phase's columns 6..7 (subproject + phase Total)
    _label, x, width = detail.group_band.group_rects()[0]
    assert x == tree.frameWidth() + tree.header().sectionViewportPosition(6)
    assert width == sum(tree.header().sectionSize(c) for c in (6, 7))
    rows = tree_items(tree)
    item_row = rows[-1]
    assert item_row.text(6) == "SFr. 20"  # (Planning, Part A): 2 x 10
    assert item_row.text(7) == "SFr. 20"  # phase Total: only the Planning allocation
    assert item_row.text(8) == "SFr. 50"  # Grand total: all allocations (2+3) x 10
    entry_row = rows[2]  # the "011" entry row aggregates its subtree
    assert entry_row.text(6) == "SFr. 20"
    assert entry_row.text(7) == "SFr. 20"
    assert entry_row.text(8) == "SFr. 50"
    # headers of the group columns are right-aligned like the numeric columns
    assert tree.headerItem().textAlignment(6) & Qt.AlignRight
    assert tree.headerItem().textAlignment(7) & Qt.AlignRight
    assert tree.headerItem().textAlignment(8) & Qt.AlignRight


def test_tree_two_level_grouping_multiple_phases(window):
    """Each phase gets its own band span with its subproject columns + Total;
    the Grand total is the last column on the far right."""
    project = make_project(window)
    p1 = window.storage.create_phase(project.id, "Planning")
    p2 = window.storage.create_phase(project.id, "Execution")
    s1 = window.storage.create_subproject(project.id, "Part A")
    s2 = window.storage.create_subproject(project.id, "Part B")
    detail = open_project_tab(window, project)
    item = window.storage.add_line_item(project.id, "a", 6, 10.0, "011")
    window.storage.set_allocations(
        item.id,
        [(p1.id, s1.id, 1.0), (p2.id, s2.id, 2.0), (p2.id, None, 3.0)],
    )
    detail.refresh()

    tree = detail.items_tree
    # 6 static + P1: s1, s2, Total (6..8) + P2: s1, s2, Total (9..11) + Grand (12)
    assert tree_headers(tree)[6:] == [
        "Part A",
        "Part B",
        "Total",
        "Part A",
        "Part B",
        "Total",
        "Grand total",
    ]
    assert [label for label, _x, _w in detail.group_band.group_rects()] == [
        "Planning",
        "Execution",
    ]
    item_row = item_rows(detail)[0]
    assert item_row.text(6) == "SFr. 10"  # (P1, A): 1 x 10
    assert item_row.text(7) == "-"  # (P1, B): nothing
    assert item_row.text(8) == "SFr. 10"  # P1 Total
    assert item_row.text(9) == "-"  # (P2, A): nothing
    assert item_row.text(10) == "SFr. 20"  # (P2, B): 2 x 10
    assert item_row.text(11) == "SFr. 50"  # P2 Total: (P2,B) 20 + (P2,None) 30
    assert item_row.text(12) == "SFr. 60"  # Grand total: all allocations


def test_items_tree_drag_resizes_clamps_and_persists(window, qapp):
    """Dragging a column boundary of the items tree (any column, including
    the last) applies the dragged width — it does not snap back — clamps at
    the content minimum (never narrower than the content), and persists the
    registry columns under columns/project-items."""
    project = make_project(window)
    window.storage.add_line_item(project.id, "a", 2, 50.0, "011")
    detail = open_project_tab(window, project)
    window.show()
    settle(qapp)
    header = items_header(detail)
    widths = detail.column_widths
    visible = _visible_columns(header)
    for column in (visible[1], visible[-1]):  # a middle and the last column
        minimum = widths._minimum(column)
        header.resizeSection(column, minimum + 200)  # simulate a user drag
        settle(qapp)
        assert header.sectionSize(column) == minimum + 200  # applied, no snap-back
        header.resizeSection(column, 1)  # drag far below the content minimum
        settle(qapp)
        assert header.sectionSize(column) == minimum  # clamped at the minimum
        header.resizeSection(column, minimum + 200)
        settle(qapp)
    saved = str(window.settings.value("columns/project-items"))
    assert "description:" in saved  # registry columns persisted by key


def test_group_columns_work_with_persisted_column_widths(tmp_path, qtbot, qapp):
    """Regression: with persisted column widths (interactive header mode), the
    dynamic group columns beyond the column registry must not crash the width
    machinery — the tree renders, drags persist only registry columns, and
    saving from the panel keeps the tree populated."""
    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)
    settings.setValue(
        "columns/project-items",
        "code:100,description:180,qty:60,price:80,total:120,currency:70",
    )
    win = MainWindow(str(seeded_db_copy(tmp_path, "app.db")), settings=settings)
    qtbot.addWidget(win)
    project = make_project(win)
    phase = win.storage.create_phase(project.id, "Planning")
    sub = win.storage.create_subproject(project.id, "Part A")
    item = win.storage.add_line_item(project.id, "a", 2, 50.0, "011")
    win.storage.set_allocations(item.id, [(phase.id, sub.id, 2.0)])
    detail = open_project_tab(win, project)
    win.show()
    settle(qapp)
    # the tree renders although group columns exist beyond the registry
    assert [row.text(0) for row in tree_items(detail.items_tree)] == [
        "Project",
        "0",
        "01",
        "011",
        "011.01",
    ]
    # a width drag persists only the registry columns (no IndexError, and no
    # order setting: the items tree's columns are fixed, not movable)
    header = items_header(detail)
    assert not header.sectionsMovable()
    header.resizeSection(1, 300)  # user drag of the Description column
    qapp.processEvents()
    assert win.settings.value("columns/project-itemsOrder") is None
    persisted = win.settings.value("columns/project-items")
    keys = {pair.split(":")[0] for pair in persisted.split(",")}
    assert keys <= {"code", "description", "qty", "price", "total", "currency"}
    # saving a new item from the panel keeps the tree populated
    detail.add_item()
    panel = detail.panel
    panel.description_input.setText("b")
    panel.price_input.setText("10")
    panel._select_code("011")
    fill_complete_row(panel, phase, sub, "3")
    panel.save_button.click()
    settle(qapp)
    assert panel.error_label.text() == ""
    codes = [row.text(0) for row in tree_items(detail.items_tree)]
    assert "011.01" in codes and "011.02" in codes
    assert len(win.storage.line_items_for_project(project.id)) == 2
