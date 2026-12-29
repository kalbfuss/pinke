"""Tests for the project overview tree: listing, sorting, columns, selection."""
import pytest
from PySide6.QtCore import QMimeData, QPointF, QSettings, Qt
from PySide6.QtGui import QDragMoveEvent, QDropEvent
from PySide6.QtWidgets import (
    QAbstractItemView,
    QMessageBox,
    QTreeWidget,
)
import pinke.app as app_module
from pinke.app import MainWindow
from pinke.cbs import INDENT
from pinke.i18n import format_timestamp
from ui_helpers import (
    OVERVIEW_HEADERS,
    TOTAL_COLUMN,
    confirm_dialog,
    trigger_action,
    tree_items,
    tree_row,
    tree_headers,
    select_tree_row,
    make_project,
    drag_handle,
    open_project_tab,
    fake_dialog_exec,
    make_folder,
    select_entry,
    tree_item,
    visible_names,
    pick_folder,
    overview_header,
    seeded_db_copy,
    restart_window,
    settle,
)


def test_overview_lists_projects_as_tree(window):
    builtin = [t for t in window.storage.list_templates() if t.is_builtin][0]
    make_project(window, "Demo")
    tree = window.overview.tree
    assert isinstance(tree, QTreeWidget)
    assert tree.selectionBehavior() == QAbstractItemView.SelectRows
    assert tree_headers(tree) == OVERVIEW_HEADERS
    assert tree_row(tree, 0) == ["Demo", builtin.name, "", "", "", "SFr. 0"]


def test_overview_shows_total_column(window):
    """Each project row shows its total cost in the Total column."""
    project = make_project(window, "Demo")
    window.storage.add_line_item(project.id, "a", 2, 50.0, "011")
    window.storage.add_line_item(project.id, "b", 3, 10.5, "011")
    make_project(window, "Empty")
    window.overview.refresh()

    tree = window.overview.tree
    assert tree_headers(tree) == OVERVIEW_HEADERS
    rows = {
        tree_row(tree, r)[0]: tree_row(tree, r)
        for r in range(len(tree_items(tree)))
    }
    assert rows["Demo"][TOTAL_COLUMN] == "SFr. 132"
    assert rows["Empty"][TOTAL_COLUMN] == "SFr. 0"


def test_overview_totals_update_when_tab_is_shown(window):
    """Switching back to the overview refreshes the totals after edits."""
    project = make_project(window)
    detail = open_project_tab(window, project)
    window.storage.add_line_item(project.id, "a", 2, 50.0, "011")
    detail.refresh()
    # the overview still shows the stale total until it is displayed again
    assert tree_row(window.overview.tree, 0)[TOTAL_COLUMN] == "SFr. 0"

    window.show_overview()
    assert tree_row(window.overview.tree, 0)[TOTAL_COLUMN] == "SFr. 100"


def test_overview_double_click_opens_project_tab(window):
    project = make_project(window)
    window.overview.tree.itemDoubleClicked.emit(tree_items(window.overview.tree)[0], 0)
    assert window.tabs.currentWidget() is window._project_tabs[project.id]


def test_overview_delete_requires_selection(window):
    make_project(window)
    window.overview.delete_selected()
    assert "select" in window.overview.error_label.text()
    assert len(window.storage.list_projects()) == 1


def test_overview_delete_cancel_keeps_project(window, monkeypatch):
    monkeypatch.setattr(
        app_module.QMessageBox, "question", staticmethod(lambda *a, **k: app_module.QMessageBox.Cancel)
    )
    project = make_project(window)
    select_tree_row(window.overview.tree, 0)
    window.overview.delete_selected()
    assert window.storage.get_project(project.id) is not None


def test_add_project_action_opens_panel_and_refreshes(window):
    trigger_action(window, "Add project")
    panel = window.overview.panel
    assert not panel.isHidden() and panel.creating
    panel.name_input.setText("Demo")
    panel.save_button.click()
    assert [p.name for p in window.storage.list_projects()] == ["Demo"]
    assert len(tree_items(window.overview.tree)) == 1
    assert tree_row(window.overview.tree, 0)[0] == "Demo"


def test_clicking_project_row_shows_detail_panel(window):
    """Clicking a row opens the editable detail panel below the table."""
    project = make_project(window)
    select_tree_row(window.overview.tree, 0)
    panel = window.overview.panel
    assert not panel.isHidden() and not panel.creating
    assert panel.project_id == project.id
    assert panel.name_input.text() == "Demo"


def test_overview_sort_by_header_click(window):
    """First click sorts ascending with arrow, second click descending."""
    make_project(window, "Bravo")
    make_project(window, "Alpha")
    make_project(window, "Charlie")
    tree = window.overview.tree
    header = tree.header()

    # natural order is the manual (creation) order, no sort indicator yet
    assert [tree_row(tree, r)[0] for r in range(3)] == ["Bravo", "Alpha", "Charlie"]
    assert not header.isSortIndicatorShown()

    header.sectionClicked.emit(0)
    assert header.isSortIndicatorShown()
    assert header.sortIndicatorSection() == 0
    assert header.sortIndicatorOrder() == Qt.AscendingOrder
    assert [tree_row(tree, r)[0] for r in range(3)] == ["Alpha", "Bravo", "Charlie"]

    header.sectionClicked.emit(0)
    assert header.sortIndicatorOrder() == Qt.DescendingOrder
    assert [tree_row(tree, r)[0] for r in range(3)] == ["Charlie", "Bravo", "Alpha"]

    # clicking another column switches to ascending by that column
    header.sectionClicked.emit(TOTAL_COLUMN)
    assert header.sortIndicatorSection() == TOTAL_COLUMN
    assert header.sortIndicatorOrder() == Qt.AscendingOrder


def test_overview_sort_by_total_keeps_row_mapping(window):
    """Sorting by Total reorders rows; double-click opens the right project."""
    p_high = make_project(window, "High")
    p_low = make_project(window, "Low")
    window.storage.add_line_item(p_high.id, "x", 2, 50.0, "011")  # 100.00
    window.storage.add_line_item(p_low.id, "x", 1, 10.0, "011")  # 10.00
    window.overview.refresh()
    tree = window.overview.tree

    tree.header().sectionClicked.emit(TOTAL_COLUMN)  # Total ascending
    assert [tree_row(tree, r)[0] for r in range(2)] == ["Low", "High"]

    # double-click on the first (sorted) row opens the low project's tab
    tree.itemDoubleClicked.emit(tree_items(tree)[0], 0)
    assert window.tabs.currentWidget() is window._project_tabs[p_low.id]

    # selection acts on the sorted row's project
    window.show_overview()
    select_tree_row(tree, 1)  # "High" after ascending sort
    assert window.overview._selected == ("project", p_high.id)


def test_window_resize_does_not_save_column_widths(window, qapp):
    """Merely resizing the window persists no column widths."""
    window.show()
    qapp.processEvents()
    qapp.processEvents()
    window.resize(1600, 900)
    qapp.processEvents()
    qapp.processEvents()
    assert window.settings.value("columns/overview") is None


def test_overview_has_fixed_columns_and_no_config_button(window, qapp):
    """The overview has no gear button and no columns configuration: the header
    sections are not movable, and the fixed visible columns are Name, Sponsor,
    Project manager, and Total (CBS and Location are always hidden)."""
    make_project(window, "Demo")
    window.overview.refresh()
    qapp.processEvents()
    header = overview_header(window)
    assert not hasattr(window.overview.column_config, "button")  # no gear symbol
    assert not header.sectionsMovable()
    assert window.overview.column_config.visible_keys() == [
        "name",
        "sponsor",
        "manager",
        "total",
    ]
    visible = [c for c in range(header.count()) if not header.isSectionHidden(c)]
    assert visible == [0, 2, 3, 5]  # Name, Sponsor, Project manager, Total
    assert header.isSectionHidden(1)  # CBS
    assert header.isSectionHidden(4)  # Location
    # no visibility/order configuration is written for the overview
    assert window.settings.value("columns/overviewVisible") is None
    assert window.settings.value("columns/overviewOrder") is None


def test_overview_ignores_stored_column_configuration(tmp_path, qtbot, qapp):
    """A persisted column configuration for the overview is ignored without
    error: the fixed columns are shown and the stored settings are not
    rewritten."""
    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)
    settings.setValue("columns/overviewVisible", "name,cbs,total")
    settings.setValue(
        "columns/overviewOrder", "total,name,cbs,sponsor,manager,location"
    )
    win = MainWindow(str(seeded_db_copy(tmp_path, "app.db")), settings=settings)
    qtbot.addWidget(win)
    make_project(win, "Demo")
    win.show()
    qapp.processEvents()
    header = overview_header(win)
    assert win.overview.column_config.visible_keys() == [
        "name",
        "sponsor",
        "manager",
        "total",
    ]
    visible = [c for c in range(header.count()) if not header.isSectionHidden(c)]
    assert visible == [0, 2, 3, 5]
    assert not header.sectionsMovable()
    # the stored settings are left untouched
    assert settings.value("columns/overviewVisible") == "name,cbs,total"
    assert settings.value("columns/overviewOrder") == (
        "total,name,cbs,sponsor,manager,location"
    )


def test_overview_sorts_by_a_metadata_column(window):
    """Header clicks sort by the Sponsor column like any other column."""
    first = make_project(window, "P1")
    second = make_project(window, "P2")
    window.storage.update_project(
        first.id, first.name, first.cbs_template_id, sponsor="Zeta"
    )
    window.storage.update_project(
        second.id, second.name, second.cbs_template_id, sponsor="Alpha"
    )
    window.overview.refresh()
    tree = window.overview.tree
    tree.header().sectionClicked.emit(2)  # Sponsor ascending
    assert [tree_row(tree, r)[0] for r in range(2)] == ["P2", "P1"]


def test_column_drag_clamps_at_content_minimum_and_still_persists(window, qapp):
    """Column resizing still works: a drag below the content minimum clamps at
    the minimum (content plus spacing allowance, never narrower than the
    content), and a normal drag applies and persists exactly as before."""
    make_project(window, "Demo")
    window.show()
    qapp.processEvents()
    qapp.processEvents()
    header = overview_header(window)
    widths = window.overview.column_widths
    minimum = widths._minimum(2)  # Sponsor
    assert widths.CELL_PADDING >= 16  # sufficient spacing allowance
    assert minimum >= widths.CELL_PADDING  # content + allowance
    header.resizeSection(2, 1)  # drag far below the content minimum
    qapp.processEvents()
    assert header.sectionSize(2) == minimum  # clamped, never below
    header.resizeSection(2, 333)  # a normal drag still applies
    qapp.processEvents()
    assert header.sectionSize(2) == 333
    assert "sponsor:333" in str(window.settings.value("columns/overview"))


@pytest.mark.slow
def test_column_width_persists_across_restart_by_key(tmp_path, qtbot, qapp):
    """A dragged overview column width is persisted by column key and restored
    with the column on the next start."""
    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)
    win = MainWindow(str(seeded_db_copy(tmp_path, "app.db")), settings=settings)
    qtbot.addWidget(win)
    win.show()
    qapp.processEvents()
    qapp.processEvents()
    header = win.overview.tree.header()
    header.resizeSection(2, 333)  # Sponsor (logical column 2)
    qapp.processEvents()
    assert "sponsor:333" in str(settings.value("columns/overview"))
    win2 = restart_window(win, qtbot)
    win2.show()
    qapp.processEvents()
    qapp.processEvents()
    header2 = win2.overview.tree.header()
    assert header2.sectionSize(2) == 333  # width restored with the column


def test_public_project_selection_and_target_folder_ids(window):
    """Public providers distinguish projects, folders, and missing selection."""
    assert window.overview.selected_project_id() is None
    assert window.target_folder_id() is None
    folder = make_folder(window, "Folder")
    project = make_project(window, "Demo")

    select_entry(window, "folder", folder.id)
    assert window.overview.selected_project_id() is None
    assert window.overview.target_folder_id() == folder.id
    assert window.target_folder_id() == folder.id

    select_entry(window, "project", project.id)
    assert window.overview.selected_project_id() == project.id
    assert window.target_folder_id() == project.folder_id


def test_error_labels_wrap_long_messages(window):
    """Long validation messages wrap onto multiple lines, not clipped."""
    from pinke.uistyle import make_error_label

    label = make_error_label()
    assert label.wordWrap()

    # the real case: the template-change guard message in the project panel
    project = make_project(window, "Demo")
    window.storage.add_line_item(project.id, "a", 1, 10.0, "011")
    other = window.storage.create_template("Other")
    select_tree_row(window.overview.tree, 0)
    panel = window.overview.panel
    assert panel.error_label.wordWrap()
    panel.template_combo.setCurrentIndex(panel.template_combo.findData(other.id))
    panel.save_button.click()
    assert "line items" in panel.error_label.text()
    assert panel.error_label.wordWrap()
