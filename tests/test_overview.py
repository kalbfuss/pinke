"""Tests for the project overview screen: tree, folders, drag and drop, panels, columns."""
import pytest
from PySide6.QtCore import QMimeData, QPoint, QPointF, QSettings, Qt
from PySide6.QtGui import QDragMoveEvent, QDropEvent
from PySide6.QtWidgets import (
    QAbstractItemView,
    QDialog,
    QFormLayout,
    QHeaderView,
    QToolButton,
    QTreeWidget,
)
import pinke.app as app_module
from pinke.app import MainWindow
from pinke.cbs import INDENT
from pinke.dialogs import ColumnsDialog
from pinke.i18n import GERMAN, set_language
from pinke.ui_columns import COLUMNS_BUTTON_STRIP
from pinke.ui_helpers import DRAG_HANDLE_HEIGHT, MIN_DESCRIPTION_FIELD_HEIGHT
from pinke.ui_trees import kind_icon
from ui_helpers import (
    OVERVIEW_HEADERS,
    TOTAL_COLUMN,
    action_texts,
    trigger_action,
    toolbar_action,
    open_toolbar_menu,
    trigger_menu_entry,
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
    icon_image,
    pick_folder,
    overview_header,
    seeded_db_copy,
    restart_window,
)

def test_overview_lists_projects_as_tree(window):
    builtin = [t for t in window.storage.list_templates() if t.is_builtin][0]
    make_project(window, "Demo")
    tree = window.overview.tree
    assert isinstance(tree, QTreeWidget)
    assert tree.selectionBehavior() == QAbstractItemView.SelectRows
    assert tree_headers(tree) == OVERVIEW_HEADERS
    assert tree_row(tree, 0) == ["Demo", builtin.name, "", "", "", "0.00 CHF"]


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
    assert rows["Demo"][TOTAL_COLUMN] == "131.50 CHF"
    assert rows["Empty"][TOTAL_COLUMN] == "0.00 CHF"


def test_overview_totals_update_when_tab_is_shown(window):
    """Switching back to the overview refreshes the totals after edits."""
    project = make_project(window)
    detail = open_project_tab(window, project)
    window.storage.add_line_item(project.id, "a", 2, 50.0, "011")
    detail.refresh()
    # the overview still shows the stale total until it is displayed again
    assert tree_row(window.overview.tree, 0)[TOTAL_COLUMN] == "0.00 CHF"

    window.show_overview()
    assert tree_row(window.overview.tree, 0)[TOTAL_COLUMN] == "100.00 CHF"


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


def test_detail_panel_shows_all_project_fields(window):
    """The panel edits name, template, sponsor, manager, location, description."""
    project = make_project(window)
    window.storage.update_project(
        project.id,
        "Demo",
        project.cbs_template_id,
        sponsor="ACME",
        project_manager="J. Doe",
        location="Berlin",
        description="Neue Halle",
    )
    window.overview.refresh()
    select_tree_row(window.overview.tree, 0)
    panel = window.overview.panel
    assert panel.sponsor_input.text() == "ACME"
    assert panel.manager_input.text() == "J. Doe"
    assert panel.location_input.text() == "Berlin"
    assert panel.description_edit.toPlainText() == "Neue Halle"


def test_project_panel_close_hides_and_click_reopens(window):
    """Close hides the panel; clicking the row again reopens it."""
    make_project(window)
    select_tree_row(window.overview.tree, 0)
    panel = window.overview.panel
    assert not panel.isHidden()
    panel.close_button.click()
    assert panel.isHidden()
    window.overview.tree.itemClicked.emit(tree_items(window.overview.tree)[0], 0)
    assert not panel.isHidden()


def test_detail_panel_save_updates_project(window):
    """Saving edited fields stores them and refreshes the table."""
    project = make_project(window)
    select_tree_row(window.overview.tree, 0)
    panel = window.overview.panel
    panel.name_input.setText("Demo II")
    panel.sponsor_input.setText("ACME")
    panel.manager_input.setText("J. Doe")
    panel.location_input.setText("Berlin")
    panel.description_edit.setPlainText("Neue Halle")
    panel.save_button.click()
    updated = window.storage.get_project(project.id)
    assert updated.name == "Demo II"
    assert updated.sponsor == "ACME"
    assert updated.project_manager == "J. Doe"
    assert updated.location == "Berlin"
    assert updated.description == "Neue Halle"
    assert tree_row(window.overview.tree, 0)[0] == "Demo II"
    assert not panel.isHidden() and not panel.creating  # stays open in edit mode


def test_detail_panel_rejects_empty_name(window):
    """Saving with an empty name shows an error and changes nothing."""
    project = make_project(window)
    select_tree_row(window.overview.tree, 0)
    panel = window.overview.panel
    panel.name_input.setText("")
    panel.save_button.click()
    assert "empty" in panel.error_label.text()
    assert window.storage.get_project(project.id).name == "Demo"


def test_detail_panel_creates_project_with_all_fields(window):
    """Create mode stores every field and switches to edit mode."""
    window.overview.add_project()
    panel = window.overview.panel
    panel.name_input.setText("Demo")
    panel.sponsor_input.setText("ACME")
    panel.manager_input.setText("J. Doe")
    panel.location_input.setText("Berlin")
    panel.description_edit.setPlainText("Neue Halle")
    panel.save_button.click()
    project = window.storage.list_projects()[0]
    assert (
        project.sponsor,
        project.project_manager,
        project.location,
        project.description,
    ) == ("ACME", "J. Doe", "Berlin", "Neue Halle")
    assert not panel.creating and panel.project_id == project.id
    assert not panel.isHidden()


def test_detail_panel_delete_removes_project(window, monkeypatch):
    """Delete in the panel confirms, deletes, and hides the panel."""
    monkeypatch.setattr(
        app_module.QMessageBox,
        "question",
        staticmethod(lambda *a, **k: app_module.QMessageBox.Yes),
    )
    make_project(window)
    select_tree_row(window.overview.tree, 0)
    panel = window.overview.panel
    panel.delete_button.click()
    assert window.storage.list_projects() == []
    assert panel.isHidden()


def test_additional_fields_shown_as_configurable_columns(window):
    """The overview tree offers the metadata as columns (default visible)."""
    project = make_project(window)
    window.storage.update_project(
        project.id,
        project.name,
        project.cbs_template_id,
        sponsor="ACME",
        project_manager="Ada",
        location="Bern",
    )
    window.overview.refresh()
    tree = window.overview.tree
    assert tree.columnCount() == 6
    assert tree_headers(tree) == OVERVIEW_HEADERS
    row = tree_row(tree, 0)
    assert row[2] == "ACME"
    assert row[3] == "Ada"
    assert row[4] == "Bern"


@pytest.mark.slow
def test_detail_panel_texts_follow_the_active_language(window):
    """Panel labels and buttons are translated to German."""
    set_language(GERMAN)
    try:
        window.overview.retranslate()
        panel = window.overview.panel
        assert panel.name_label.text() == "Name"
        assert panel.folder_label.text() == "Ordner"
        assert panel.folder_combo.itemText(0) == "Oberste Ebene"
        assert panel.sponsor_label.text() == "Auftraggeber"
        assert panel.manager_label.text() == "Projektleiter"
        assert panel.location_label.text() == "Ort"
        assert panel.description_label.text() == "Kurzbeschreibung"
        assert panel.close_button.text() == "×"
        assert panel.close_button.toolTip() == "Schließen"
        assert panel.save_button.text() == "Speichern"
    finally:
        set_language("en")
        window.overview.retranslate()


@pytest.mark.slow
def test_detail_panel_sits_right_of_the_tree(window, qapp):
    """The detail panel is laid out to the right of the overview tree."""
    make_project(window)
    select_tree_row(window.overview.tree, 0)
    window.show()
    for _ in range(3):
        qapp.processEvents()
    tree = window.overview.tree
    container = window.overview.panel_container
    assert not container.isHidden()
    assert container.geometry().left() >= tree.geometry().right() - 2
    assert container.geometry().top() < tree.geometry().bottom()
    assert container.geometry().bottom() > tree.geometry().top()


@pytest.mark.slow
def test_description_height_persists_across_restarts(tmp_path, qtbot, qapp):
    """A user-adjusted description height is saved and restored on restart."""
    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)
    win = MainWindow(str(seeded_db_copy(tmp_path, "app.db")), settings=settings)
    qtbot.addWidget(win)
    make_project(win)
    select_tree_row(win.overview.tree, 0)
    win.show()
    for _ in range(3):
        qapp.processEvents()
    panel = win.overview.panel
    before = panel.description.height()
    drag_handle(qapp, panel.description.handle, 60)  # same effect as a user drag
    saved = int(str(settings.value("projectPanel/descriptionHeight")))
    assert saved > before + 30
    assert panel.description.height() == saved
    win2 = restart_window(win, qtbot)
    select_tree_row(win2.overview.tree, 0)
    win2.show()
    for _ in range(3):
        qapp.processEvents()
    # the push-mode field applies the saved height at construction already
    assert abs(win2.overview.panel.description.height() - saved) <= 4


def test_description_height_draggable_with_mouse(window, qapp):
    """Dragging the strip at the field's bottom edge resizes the field itself.

    The project panel's description field has no buffer pane: the field takes
    the dragged height, so growing it pushes the sections below down.
    """
    make_project(window)
    select_tree_row(window.overview.tree, 0)
    window.resize(1400, 1400)
    window.show()
    for _ in range(3):
        qapp.processEvents()
    panel = window.overview.panel
    field = panel.description
    handle = field.handle
    # the bottom edge is a visible drag grip: sized strip, resize cursor
    assert handle.height() == DRAG_HANDLE_HEIGHT
    assert handle.cursor().shape() == Qt.CursorShape.SizeVerCursor

    before = field.height()
    label_before = panel.subprojects_label.y()
    drag_handle(qapp, handle, 60)  # down: the field grows, the sections move down
    grown = field.height()
    assert grown > before + 30
    assert panel.subprojects_label.y() > label_before + 30  # pushed down
    assert panel.name_input.isVisible()  # the form is untouched by the drag

    drag_handle(qapp, handle, -60)  # up: the field shrinks again
    assert abs(field.height() - before) <= 20

    drag_handle(qapp, handle, -2000)  # extreme up: stop at the minimum height
    assert field.height() == MIN_DESCRIPTION_FIELD_HEIGHT
    assert panel.name_input.isVisible()  # nothing collapses to 0

    drag_handle(qapp, handle, 2000)  # extreme down: the field grows without a cap
    assert field.height() > before
    assert panel.subprojects_label.y() > label_before
    assert panel.name_input.isVisible()


def test_close_symbol_sits_in_the_top_right_corner(window, qapp):
    """The close button is a small symbol in the panel's top-right corner."""
    make_project(window)
    select_tree_row(window.overview.tree, 0)
    window.show()
    for _ in range(3):
        qapp.processEvents()
    panel = window.overview.panel
    button = panel.close_button
    assert button.text() == "×"
    assert button.minimumWidth() >= 24 and button.minimumHeight() >= 24  # WCAG 2.5.8
    geometry = button.geometry()
    # top-right of the scrollable content (narrower than the panel while
    # the vertical scrollbar is shown)
    assert geometry.right() >= panel.content.width() - 20
    assert geometry.top() <= 20


def test_panel_opens_at_default_width(window, qapp):
    """The panel opens at the 320 px default when never adjusted."""
    make_project(window)
    select_tree_row(window.overview.tree, 0)
    window.show()
    for _ in range(3):
        qapp.processEvents()
    assert abs(window.overview.panel.width() - 320) <= 8


def test_panel_width_minimum_is_kept(window, qapp):
    """Dragging the left edge far left stops at the 240 px minimum."""
    make_project(window)
    select_tree_row(window.overview.tree, 0)
    window.show()
    for _ in range(3):
        qapp.processEvents()
    screen = window.overview
    total = screen.splitter.width() - screen.splitter.handleWidth()
    screen.splitter.setSizes([total - 100, 100])
    for _ in range(2):
        qapp.processEvents()
    assert screen.panel.width() >= 240


@pytest.mark.slow
def test_panel_width_persists_across_restarts(tmp_path, qtbot, qapp):
    """A user-adjusted panel width is saved and restored on restart."""
    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)
    win = MainWindow(str(seeded_db_copy(tmp_path, "app.db")), settings=settings)
    qtbot.addWidget(win)
    make_project(win)
    select_tree_row(win.overview.tree, 0)
    win.show()
    for _ in range(3):
        qapp.processEvents()
    screen = win.overview
    total = screen.splitter.width() - screen.splitter.handleWidth()
    screen.splitter.setSizes([total - 420, 420])  # same effect as a user drag
    screen.splitter.splitterMoved.emit(0, 1)
    saved = int(str(settings.value("projectPanel/width")))
    assert abs(saved - screen.panel.width()) <= 2
    win2 = restart_window(win, qtbot)
    select_tree_row(win2.overview.tree, 0)
    win2.show()
    for _ in range(3):
        qapp.processEvents()
    assert abs(win2.overview.panel.width() - saved) <= 8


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


def test_column_widths_become_interactive_after_first_layout(window, qapp):
    """Without saved widths the header switches to interactive, still full-width."""
    window.show()
    qapp.processEvents()
    qapp.processEvents()
    header = window.overview.tree.header()
    assert header.sectionResizeMode(0) == QHeaderView.Interactive
    # the automatic layout (not Qt's stretchLastSection) fills the view width
    assert not header.stretchLastSection()
    total = sum(header.sectionSize(c) for c in range(header.count()))
    # the gear-button strip at the header's right end stays free
    assert abs(total - (header.width() - COLUMNS_BUTTON_STRIP)) <= 2


def test_column_widths_persist_across_restarts(tmp_path, qtbot, qapp):
    """A dragged column width is saved and restored on the next start."""
    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)
    win = MainWindow(str(seeded_db_copy(tmp_path, "app.db")), settings=settings)
    qtbot.addWidget(win)
    win.show()
    qapp.processEvents()
    qapp.processEvents()
    header = win.overview.tree.header()
    header.resizeSection(0, 333)  # same signal path as a user drag
    qapp.processEvents()
    win2 = restart_window(win, qtbot)
    win2.show()
    qapp.processEvents()
    qapp.processEvents()
    header2 = win2.overview.tree.header()
    assert header2.sectionSize(0) == 333


def test_window_resize_does_not_save_column_widths(window, qapp):
    """Merely resizing the window persists no column widths."""
    window.show()
    qapp.processEvents()
    qapp.processEvents()
    window.resize(1600, 900)
    qapp.processEvents()
    qapp.processEvents()
    assert window.settings.value("columns/overview") is None


def test_invalid_saved_column_widths_are_ignored(tmp_path, qtbot, qapp):
    """Malformed saved widths fall back to the stretch capture."""
    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)
    settings.setValue("columns/overview", "not-a-width")
    win = MainWindow(str(seeded_db_copy(tmp_path, "app.db")), settings=settings)
    qtbot.addWidget(win)
    win.show()
    qapp.processEvents()
    qapp.processEvents()
    header = win.overview.tree.header()
    assert header.sectionResizeMode(0) == QHeaderView.Interactive
    assert header.sectionSize(0) > 100


def test_column_drag_clamps_at_content_minimum(window, qapp):
    """Dragging a column far narrower stops at its content-based minimum."""
    project = make_project(window, "Ein sehr langer Projektname der breit ist")
    window.overview.refresh()
    window.show()
    qapp.processEvents()
    qapp.processEvents()
    header = window.overview.tree.header()
    header.resizeSection(0, 10)  # drag far below any content width
    qapp.processEvents()
    expected = window.overview.tree.fontMetrics().horizontalAdvance(project.name)
    assert header.sectionSize(0) >= expected


def test_widening_column_absorbs_then_overflows(window, qapp):
    """Widening lets the last column yield space, then overflows past the edge."""
    make_project(window, "Demo")
    window.overview.refresh()
    window.show()
    qapp.processEvents()
    qapp.processEvents()
    tree = window.overview.tree
    header = tree.header()
    last = header.count() - 1
    original_last = header.sectionSize(last)

    header.resizeSection(0, header.sectionSize(0) + 100)  # moderate widening
    qapp.processEvents()
    qapp.processEvents()
    assert not tree.horizontalScrollBar().isVisible()
    assert header.sectionSize(last) < original_last  # last column yielded space
    total = sum(header.sectionSize(c) for c in range(header.count()))
    # still fills the width, minus the gear-button strip
    assert abs(total - (header.width() - COLUMNS_BUTTON_STRIP)) <= 2

    header.resizeSection(0, header.width() + 500)  # widen far past the minimum
    qapp.processEvents()
    qapp.processEvents()
    qapp.processEvents()
    assert tree.horizontalScrollBar().isVisible()  # overflow, not undershoot
    total = sum(header.sectionSize(c) for c in range(header.count()))
    assert total > header.width()


def test_column_minimums_follow_content(window, qapp):
    """Content changes invalidate the cached minimums."""
    make_project(window, "kurz")
    window.overview.refresh()
    window.show()
    qapp.processEvents()
    qapp.processEvents()
    header = window.overview.tree.header()
    header.resizeSection(0, 10)
    qapp.processEvents()
    narrow_minimum = header.sectionSize(0)

    make_project(window, "X" * 80)
    window.overview.refresh()
    qapp.processEvents()
    qapp.processEvents()
    qapp.processEvents()
    header.resizeSection(0, 10)
    qapp.processEvents()
    assert header.sectionSize(0) > narrow_minimum


def test_overview_toolbar_has_folder_actions(window):
    """The overview toolbar offers the folder and clipboard actions."""
    texts = action_texts(window)
    for label in (
        "Add project",
        "New folder",
        "Delete",
        "Copy",
        "Cut",
        "Paste",
        "Duplicate",
        "Expand all",
        "Collapse all",
        "Expand to level…",
        "CBS templates",
    ):
        assert texts.count(label) == 1
    assert "Expand" not in texts
    assert "Collapse" not in texts


@pytest.mark.slow
def test_folder_panel_creates_folder(window, qapp):
    """New folder opens the folder panel; Save creates the folder."""
    overview = window.overview
    overview.add_folder()
    panel = overview.folder_panel
    assert not panel.isHidden() and panel.creating
    assert overview.panel.isHidden()  # only one panel at a time
    panel.name_input.setText("Phase 1")
    panel.description_edit.setPlainText("Erste Phase")
    panel.save_button.click()
    for _ in range(3):
        qapp.processEvents()
    folders = window.storage.list_folders()
    assert [(f.name, f.description, f.parent_id) for f in folders] == [
        ("Phase 1", "Erste Phase", None)
    ]
    assert tree_row(overview.tree, 0)[0] == "Phase 1"
    assert not panel.creating and panel.folder_id == folders[0].id  # edit mode


@pytest.mark.slow
def test_folder_panel_rejects_empty_name(window):
    """Saving a folder with an empty name shows an error and creates nothing."""
    overview = window.overview
    overview.add_folder()
    panel = overview.folder_panel
    panel.name_input.setText("")
    panel.save_button.click()
    assert "must not be empty" in panel.error_label.text()
    assert window.storage.list_folders() == []


@pytest.mark.slow
def test_nested_folders_and_projects_form_a_hierarchy(window, qapp):
    """Folders contain projects and further folders in the tree."""
    window.show()
    for _ in range(3):
        qapp.processEvents()
    overview = window.overview
    root = make_folder(window, "A")
    child = make_folder(window, "B", parent_id=root.id)
    project = window.storage.create_project("P", folder_id=child.id)
    overview.refresh()
    for _ in range(2):
        qapp.processEvents()
    items = tree_items(overview.tree)
    assert [item.text(0) for item in items] == ["A", "B", "P"]
    assert items[0].data(0, Qt.UserRole) == ("folder", root.id)
    assert items[1].parent() is items[0]
    assert items[2].parent() is items[1]
    assert items[2].data(0, Qt.UserRole) == ("project", project.id)


def test_clicking_folder_row_shows_folder_panel(window, qapp):
    """Clicking a folder row shows the folder panel with its data."""
    window.show()
    for _ in range(3):
        qapp.processEvents()
    overview = window.overview
    folder = make_folder(window, "A", "Description")
    select_tree_row(overview.tree, 0)
    for _ in range(2):
        qapp.processEvents()
    panel = overview.folder_panel
    assert not panel.isHidden()
    assert overview.panel.isHidden()
    assert panel.name_input.text() == "A"
    assert panel.description_edit.toPlainText() == "Description"
    panel.name_input.setText("A2")
    panel.save_button.click()
    assert window.storage.get_folder(folder.id).name == "A2"


def test_project_created_in_selected_folder(window, qapp):
    """Add project with a folder selected creates the project inside it."""
    window.show()
    for _ in range(3):
        qapp.processEvents()
    overview = window.overview
    folder = make_folder(window, "A")
    select_tree_row(overview.tree, 0)
    overview.add_project()
    assert overview.panel.folder_id == folder.id
    overview.panel.name_input.setText("P")
    overview.panel.save_button.click()
    for _ in range(2):
        qapp.processEvents()
    project = window.storage.list_projects()[0]
    assert project.folder_id == folder.id
    rows = [tree_row(overview.tree, r)[0] for r in range(len(tree_items(overview.tree)))]
    assert rows == ["A", "P"]


def test_collapse_and_expand_folder(window, qapp):
    """Collapsing hides the contents; the state survives a refresh."""
    window.show()
    for _ in range(3):
        qapp.processEvents()
    overview = window.overview
    folder = make_folder(window, "A")
    window.storage.create_project("P", folder_id=folder.id)
    overview.refresh()
    for _ in range(2):
        qapp.processEvents()
    assert len(tree_items(overview.tree)) == 2
    overview._items[("folder", folder.id)].setExpanded(False)
    for _ in range(2):
        qapp.processEvents()
    assert [tree_row(overview.tree, r)[0] for r in range(1)] == ["A"]
    assert len(tree_items(overview.tree)) == 1
    overview.refresh()  # a rebuild keeps the folder collapsed
    assert len(tree_items(overview.tree)) == 1
    overview.expand_all()
    assert len(tree_items(overview.tree)) == 2
    overview.collapse_all()
    assert len(tree_items(overview.tree)) == 1


def test_overview_expand_to_level(window, qapp):
    """Expand to level shows exactly the rows up to the chosen level."""
    window.show()
    for _ in range(3):
        qapp.processEvents()
    overview = window.overview
    root = make_folder(window, "A")
    child = make_folder(window, "B", parent_id=root.id)
    window.storage.create_project("P", folder_id=child.id)
    overview.refresh()
    assert overview.max_tree_level() == 3  # A, B, P

    overview.expand_to_level(1)
    assert len(tree_items(overview.tree)) == 1  # only "A"
    overview.expand_to_level(2)
    assert [tree_row(overview.tree, r)[0] for r in range(2)] == ["A", "B"]
    overview.refresh()  # the expansion state survives a rebuild
    assert len(tree_items(overview.tree)) == 2
    overview.expand_to_level(3)
    assert len(tree_items(overview.tree)) == 3  # including the project row
    overview.expand_to_level(99)  # beyond the depth expands everything
    assert len(tree_items(overview.tree)) == 3


def test_overview_expand_to_level_action_opens_level_menu(window, qapp):
    """Expand to level opens a menu below the tool listing the tree's levels."""
    window.show()
    for _ in range(3):
        qapp.processEvents()
    overview = window.overview
    root = make_folder(window, "A")
    child = make_folder(window, "B", parent_id=root.id)
    window.storage.create_project("P", folder_id=child.id)
    overview.refresh()
    assert overview.max_tree_level() == 3  # A, B, P
    assert len(tree_items(overview.tree)) == 3

    # the tool's button opens its menu directly (instant popup, no dialog)
    button = window.toolbar.widgetForAction(toolbar_action(window, "Expand to level…"))
    assert isinstance(button, QToolButton)
    assert button.popupMode() == QToolButton.ToolButtonPopupMode.InstantPopup

    # the menu lists exactly the levels present in the tree
    menu = open_toolbar_menu(window, "Expand to level…")
    assert [entry.text() for entry in menu.actions()] == ["Level 1", "Level 2", "Level 3"]

    trigger_menu_entry(window, "Expand to level…", "Level 2")
    assert [tree_row(overview.tree, r)[0] for r in range(2)] == ["A", "B"]

    trigger_menu_entry(window, "Expand to level…", "Level 1")
    assert len(tree_items(overview.tree)) == 1  # only "A"

    trigger_menu_entry(window, "Expand to level…", "Level 3")
    assert len(tree_items(overview.tree)) == 3  # the deepest level expands all


def test_copy_paste_project_into_folder(window, qapp):
    """Copy + Paste deep-copies the project into the selected folder."""
    window.show()
    for _ in range(3):
        qapp.processEvents()
    overview = window.overview
    source = make_folder(window, "Source")
    target = make_folder(window, "Target")
    project = window.storage.create_project("P", folder_id=source.id)
    window.storage.add_line_item(project.id, "a", 2, 50.0, "011")
    overview.refresh()
    select_entry(window, "project", project.id)
    overview.copy_selected()
    select_entry(window, "folder", target.id)
    overview.paste_clipboard()
    for _ in range(2):
        qapp.processEvents()
    projects = window.storage.list_projects()
    assert len(projects) == 2
    clone = [p for p in projects if p.id != project.id][0]
    assert clone.folder_id == target.id
    assert len(window.storage.line_items_for_project(clone.id)) == 1
    # a copy stays on the clipboard for further pastes
    assert overview._clipboard == ("project", project.id, "copy")


def test_cut_paste_moves_project_and_clears_clipboard(window, qapp):
    """Cut + Paste moves the project and clears the clipboard."""
    window.show()
    for _ in range(3):
        qapp.processEvents()
    overview = window.overview
    source = make_folder(window, "Source")
    target = make_folder(window, "Target")
    project = window.storage.create_project("P", folder_id=source.id)
    overview.refresh()
    select_entry(window, "project", project.id)
    overview.cut_selected()
    select_entry(window, "folder", target.id)
    overview.paste_clipboard()
    for _ in range(2):
        qapp.processEvents()
    assert [p.id for p in window.storage.list_projects()] == [project.id]
    assert window.storage.get_project(project.id).folder_id == target.id
    assert overview._clipboard is None


def test_paste_without_clipboard_shows_hint(window):
    """Paste with an empty clipboard changes nothing and shows a hint."""
    window.overview.paste_clipboard()
    assert window.overview.error_label.text() == "clipboard is empty"


def test_duplicate_project_copies_into_same_folder(window, qapp):
    """Duplicate copies the project with its line items into the same folder."""
    window.show()
    for _ in range(3):
        qapp.processEvents()
    overview = window.overview
    folder = make_folder(window, "A")
    project = window.storage.create_project("P", folder_id=folder.id)
    window.storage.add_line_item(project.id, "a", 2, 50.0, "011")
    overview.refresh()
    select_entry(window, "project", project.id)
    overview.duplicate_selected()
    for _ in range(2):
        qapp.processEvents()
    projects = window.storage.list_projects()
    assert len(projects) == 2
    assert all(p.folder_id == folder.id for p in projects)
    clone = [p for p in projects if p.id != project.id][0]
    assert len(window.storage.line_items_for_project(clone.id)) == 1


def test_duplicate_folder_copies_subtree(window, qapp):
    """Duplicate copies a folder with its subfolders into the same parent."""
    window.show()
    for _ in range(3):
        qapp.processEvents()
    overview = window.overview
    root = make_folder(window, "A")
    make_folder(window, "B", parent_id=root.id)
    overview.refresh()
    select_entry(window, "folder", root.id)
    overview.duplicate_selected()
    for _ in range(2):
        qapp.processEvents()
    folders = window.storage.list_folders()
    assert len(folders) == 4
    copies = [f for f in folders if f.name == "A" and f.id != root.id]
    assert len(copies) == 1
    assert copies[0].parent_id is None
    assert [f.name for f in folders if f.parent_id == copies[0].id] == ["B"]


def test_paste_folder_into_own_descendant_is_rejected(window, qapp):
    """Moving a folder into its own descendant is rejected with an error."""
    window.show()
    for _ in range(3):
        qapp.processEvents()
    overview = window.overview
    root = make_folder(window, "A")
    child = make_folder(window, "B", parent_id=root.id)
    overview.refresh()
    select_entry(window, "folder", root.id)
    overview.cut_selected()
    select_entry(window, "folder", child.id)
    overview.paste_clipboard()
    assert "cycle" in overview.error_label.text()
    assert window.storage.get_folder(root.id).parent_id is None
    assert window.storage.get_folder(child.id).parent_id == root.id


def test_delete_folder_confirm_moves_projects(window, monkeypatch, qapp):
    """Deleting a folder (confirmed) removes it; projects move to the parent."""
    monkeypatch.setattr(
        app_module.QMessageBox,
        "question",
        staticmethod(lambda *a, **k: app_module.QMessageBox.Yes),
    )
    window.show()
    for _ in range(3):
        qapp.processEvents()
    overview = window.overview
    root = make_folder(window, "A")
    project = window.storage.create_project("P", folder_id=root.id)
    overview.refresh()
    select_entry(window, "folder", root.id)
    overview.delete_selected()
    for _ in range(2):
        qapp.processEvents()
    assert window.storage.list_folders() == []
    assert window.storage.get_project(project.id).folder_id is None


def test_delete_folder_cancel_keeps_everything(window, monkeypatch):
    """Cancelling the folder deletion keeps the folder and its contents."""
    monkeypatch.setattr(
        app_module.QMessageBox,
        "question",
        staticmethod(lambda *a, **k: app_module.QMessageBox.Cancel),
    )
    overview = window.overview
    root = make_folder(window, "A")
    project = window.storage.create_project("P", folder_id=root.id)
    overview.refresh()
    select_entry(window, "folder", root.id)
    overview.delete_selected()
    assert window.storage.get_folder(root.id) is not None
    assert window.storage.get_project(project.id).folder_id == root.id


def test_folder_operations_are_undoable(window, qapp):
    """Creating a folder via the panel is recorded and undoable."""
    window.show()
    for _ in range(3):
        qapp.processEvents()
    overview = window.overview
    overview.add_folder()
    overview.folder_panel.name_input.setText("Phase 1")
    overview.folder_panel.save_button.click()
    for _ in range(2):
        qapp.processEvents()
    assert window.action_undo.isEnabled()
    window.action_undo.trigger()
    for _ in range(2):
        qapp.processEvents()
    assert window.storage.list_folders() == []
    window.action_redo.trigger()
    for _ in range(2):
        qapp.processEvents()
    assert [f.name for f in window.storage.list_folders()] == ["Phase 1"]


@pytest.mark.slow
def test_folder_panel_texts_follow_the_active_language(window):
    """The folder panel labels and buttons are translated to German."""
    set_language(GERMAN)
    try:
        window.overview.retranslate()
        panel = window.overview.folder_panel
        assert panel.name_label.text() == "Name"
        assert panel.description_label.text() == "Kurzbeschreibung"
        assert panel.save_button.text() == "Speichern"
        assert panel.delete_button.text() == "Löschen"
        assert panel.close_button.toolTip() == "Schließen"
    finally:
        set_language("en")
        window.overview.retranslate()


@pytest.mark.slow
def test_folder_description_height_persists_across_restarts(tmp_path, qtbot, qapp):
    """A user-adjusted folder description height is saved and restored."""
    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)
    win = MainWindow(str(seeded_db_copy(tmp_path, "app.db")), settings=settings)
    qtbot.addWidget(win)
    folder = make_folder(win, "Folder")
    select_entry(win, "folder", folder.id)
    win.show()
    for _ in range(3):
        qapp.processEvents()
    panel = win.overview.folder_panel
    total = panel.splitter.height() - panel.splitter.handleWidth()
    panel.splitter.setSizes([200, total - 200])  # same effect as a user drag
    panel.splitter.splitterMoved.emit(0, 1)
    saved = int(str(settings.value("folderPanel/descriptionHeight")))
    assert abs(saved - panel.splitter.widget(0).height()) <= 2
    win2 = restart_window(win, qtbot)
    select_entry(win2, "folder", folder.id)  # opening the panel triggers the restore
    win2.show()
    for _ in range(3):
        qapp.processEvents()
    pane = win2.overview.folder_panel.splitter.widget(0)
    assert abs(pane.height() - saved) <= 4


def test_folder_description_height_draggable_with_mouse(window, qapp):
    """Dragging the folder panel's splitter handle resizes the field both ways."""
    folder = make_folder(window, "Folder")
    select_entry(window, "folder", folder.id)
    window.resize(1400, 1000)  # room for the buffer pane in both directions
    window.show()
    for _ in range(3):
        qapp.processEvents()
    panel = window.overview.folder_panel
    splitter = panel.splitter
    field = splitter.widget(0)
    handle = splitter.handle(1)

    before = field.height()
    drag_handle(qapp, handle, 60)  # down: the field grows into the buffer
    assert field.height() > before + 30
    assert panel.name_input.isVisible()  # the form is untouched by the drag

    drag_handle(qapp, handle, -60)  # up: the field shrinks again
    assert abs(field.height() - before) <= 20

def test_drop_reorders_folders_within_group(window):
    """Dropping a folder above a sibling reorders the group."""
    a = make_folder(window, "A")
    make_folder(window, "B")
    c = make_folder(window, "C")
    window.overview.handle_drop(
        ("folder", c.id),
        tree_item(window, "folder", a.id),
        QAbstractItemView.AboveItem,
    )
    assert visible_names(window) == ["C", "A", "B"]


def test_drop_project_onto_folder_moves_it_into_the_folder(window):
    """Dropping a project onto a folder moves it in, appended at the end."""
    folder = make_folder(window, "F")
    first = make_project(window, "first")
    second = make_project(window, "second")
    window.overview.handle_drop(
        ("project", second.id),
        tree_item(window, "folder", folder.id),
        QAbstractItemView.OnItem,
    )
    moved = window.storage.get_project(second.id)
    assert moved.folder_id == folder.id
    assert moved.position == 0
    # dropping onto a project inserts after it within the same group
    window.overview.handle_drop(
        ("project", first.id),
        tree_item(window, "project", second.id),
        QAbstractItemView.OnItem,
    )
    assert window.storage.get_project(first.id).folder_id == folder.id
    order = sorted(
        (window.storage.get_project(p.id) for p in (first, second)),
        key=lambda p: p.position,
    )
    assert [p.name for p in order] == ["second", "first"]


def test_drop_on_viewport_moves_project_to_top_level(window):
    """Dropping on the empty viewport moves the entry to the top level."""
    folder = make_folder(window, "F")
    project = window.storage.create_project("P", folder_id=folder.id)
    window.overview.refresh()
    window.overview.handle_drop(
        ("project", project.id), None, QAbstractItemView.OnViewport
    )
    assert window.storage.get_project(project.id).folder_id is None


def test_drop_rejects_invalid_targets(window):
    """Cross-kind and cyclic drops are refused before they reach storage."""
    folder = make_folder(window, "F")
    child = make_folder(window, "child", parent_id=folder.id)
    project = make_project(window, "P")
    overview = window.overview

    # a folder cannot be dropped onto a project
    assert (
        overview.drop_target(
            ("folder", folder.id),
            tree_item(window, "project", project.id),
            QAbstractItemView.OnItem,
        )
        is None
    )
    # a project cannot be reordered against a folder anchor
    assert (
        overview.drop_target(
            ("project", project.id),
            tree_item(window, "folder", folder.id),
            QAbstractItemView.AboveItem,
        )
        is None
    )
    # a folder cannot be dropped into itself or its own descendant
    assert (
        overview.drop_target(
            ("folder", folder.id),
            tree_item(window, "folder", folder.id),
            QAbstractItemView.OnItem,
        )
        is None
    )
    assert (
        overview.drop_target(
            ("folder", folder.id),
            tree_item(window, "folder", child.id),
            QAbstractItemView.OnItem,
        )
        is None
    )

    # an invalid drop leaves the data untouched
    overview.handle_drop(
        ("folder", folder.id),
        tree_item(window, "project", project.id),
        QAbstractItemView.OnItem,
    )
    assert window.storage.get_folder(folder.id).parent_id is None
    assert window.storage.get_project(project.id).folder_id is None


def test_undo_of_a_drop(window):
    """A drop is recorded on the undo stack and can be undone and redone."""
    folder = make_folder(window, "F")
    project = make_project(window, "P")
    window.overview.handle_drop(
        ("project", project.id),
        tree_item(window, "folder", folder.id),
        QAbstractItemView.OnItem,
    )
    assert window.storage.get_project(project.id).folder_id == folder.id

    window.undo()
    assert window.storage.get_project(project.id).folder_id is None
    window.redo()
    assert window.storage.get_project(project.id).folder_id == folder.id


def test_manual_order_survives_restart(tmp_path, qtbot, qapp):
    """The drag'n'drop order is persisted and displayed after a restart."""
    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)
    win = MainWindow(str(seeded_db_copy(tmp_path, "app.db")), settings=settings)
    qtbot.addWidget(win)
    a = make_folder(win, "A")
    make_folder(win, "B")
    c = make_folder(win, "C")
    win.overview.handle_drop(
        ("folder", c.id),
        tree_item(win, "folder", a.id),
        QAbstractItemView.AboveItem,
    )
    assert visible_names(win) == ["C", "A", "B"]
    win2 = restart_window(win, qtbot)
    win2.show()
    for _ in range(3):
        qapp.processEvents()
    assert visible_names(win2) == ["C", "A", "B"]


def test_drop_event_never_reports_a_move_action(window, qapp):
    """A drop is accepted as a copy, never as a move.

    Regression test: QAbstractItemView.startDrag removes the dragged rows
    from the view when a drag completes with MoveAction on the view
    itself (clearOrRemove). Because the screen rebuilds the tree from
    storage on every drop, that removal deleted the just-rebuilt row of
    the moved entry — the entry disappeared from the tree until the next
    restart while the data stayed intact. The tree therefore restricts
    the drag to CopyAction and forces the drop action to CopyAction even
    when a move is proposed (Shift held).
    """
    folder = make_folder(window, "F")
    project = make_project(window, "P")
    window.show()
    for _ in range(3):
        qapp.processEvents()
    tree = window.overview.tree
    assert tree.defaultDropAction() == Qt.DropAction.CopyAction

    tree._dragged = ("project", project.id)
    target = tree_item(window, "folder", folder.id)
    pos = tree.visualItemRect(target).center()
    event = QDropEvent(
        QPointF(pos),
        Qt.DropAction.CopyAction | Qt.DropAction.MoveAction,
        QMimeData(),
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.ShiftModifier,  # proposes a move
    )
    assert event.proposedAction() == Qt.DropAction.MoveAction
    tree.dropEvent(event)

    assert event.isAccepted()
    assert event.dropAction() == Qt.DropAction.CopyAction
    # the drop was executed and the entry is still in tree and storage
    assert window.storage.get_project(project.id).folder_id == folder.id
    assert ("project", project.id) in window.overview._items
    assert tree.indexFromItem(tree_item(window, "project", project.id)).isValid()


def test_drag_move_event_forces_copy_action(window, qapp):
    """Drag moves accept valid targets as copies and ignore invalid ones."""
    folder = make_folder(window, "F")
    project = make_project(window, "P")
    window.show()
    for _ in range(3):
        qapp.processEvents()
    tree = window.overview.tree
    tree._dragged = ("project", project.id)
    actions = Qt.DropAction.CopyAction | Qt.DropAction.MoveAction

    # over the folder (valid target), Shift proposing a move
    pos = tree.visualItemRect(tree_item(window, "folder", folder.id)).center()
    event = QDragMoveEvent(
        QPointF(pos),
        actions,
        QMimeData(),
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.ShiftModifier,
    )
    tree.dragMoveEvent(event)
    assert event.isAccepted()
    assert event.dropAction() == Qt.DropAction.CopyAction

    # a folder dragged onto a project is invalid: the move is ignored
    tree._dragged = ("folder", folder.id)
    pos = tree.visualItemRect(tree_item(window, "project", project.id)).center()
    event = QDragMoveEvent(
        QPointF(pos), actions, QMimeData(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier
    )
    tree.dragMoveEvent(event)
    assert not event.isAccepted()


def test_indicator_position_edge_zones(window, qapp):
    """Edge zones of a row mean above/below, the middle means onto it."""
    folder = make_folder(window, "F")
    make_project(window, "P")
    window.show()
    for _ in range(3):
        qapp.processEvents()
    tree = window.overview.tree
    item = tree_item(window, "project", window.storage.list_projects()[0].id)
    rect = tree.visualItemRect(item)
    x = rect.center().x()

    top = tree._indicator_position(QPoint(x, rect.top() + 1))
    middle = tree._indicator_position(rect.center())
    bottom = tree._indicator_position(QPoint(x, rect.bottom() - 1))
    empty = tree._indicator_position(QPoint(x, tree.viewport().height() - 2))

    assert top == QAbstractItemView.DropIndicatorPosition.AboveItem
    assert middle == QAbstractItemView.DropIndicatorPosition.OnItem
    assert bottom == QAbstractItemView.DropIndicatorPosition.BelowItem
    assert empty == QAbstractItemView.DropIndicatorPosition.OnViewport


def test_kind_icon_distinguishes_entry_kinds(qapp):
    """The folder and project standard icons are non-null and differ."""
    folder_icon = kind_icon("folder")
    project_icon = kind_icon("project")
    assert not folder_icon.isNull()
    assert not project_icon.isNull()
    assert icon_image(folder_icon) != icon_image(project_icon)


@pytest.mark.slow
def test_overview_rows_show_kind_icons(window, qapp):
    """Folder rows carry the folder icon, project rows the project icon."""
    folder = make_folder(window, "F")
    project = make_project(window, "P")
    window.show()
    for _ in range(3):
        qapp.processEvents()

    folder_item = tree_item(window, "folder", folder.id)
    project_item = tree_item(window, "project", project.id)
    assert not folder_item.icon(0).isNull()
    assert not project_item.icon(0).isNull()
    assert icon_image(folder_item.icon(0)) == icon_image(kind_icon("folder"))
    assert icon_image(project_item.icon(0)) == icon_image(kind_icon("project"))
    assert icon_image(folder_item.icon(0)) != icon_image(project_item.icon(0))


def test_overview_row_icons_survive_refresh(window, qapp):
    """Rebuilding the tree sets the kind icons again on every row."""
    folder = make_folder(window, "F")
    project = make_project(window, "P")
    window.show()
    for _ in range(3):
        qapp.processEvents()

    window.overview.refresh()
    for _ in range(3):
        qapp.processEvents()

    folder_item = tree_item(window, "folder", folder.id)
    project_item = tree_item(window, "project", project.id)
    assert icon_image(folder_item.icon(0)) == icon_image(kind_icon("folder"))
    assert icon_image(project_item.icon(0)) == icon_image(kind_icon("project"))


def test_project_panel_offers_a_currency_picker(window):
    """The project panel lists the configured currencies, defaulting to CHF."""
    trigger_action(window, "Add project")
    panel = window.overview.panel
    codes = [
        panel.currency_combo.itemData(i) for i in range(panel.currency_combo.count())
    ]
    assert codes == ["CHF", "EUR", "USD"]
    assert panel.selected_currency_code() == "CHF"
    assert panel.currency_label.text() == "Currency"


@pytest.mark.slow
def test_project_panel_saves_the_picked_currency(window):
    """Saving the panel stores the picked primary currency."""
    trigger_action(window, "Add project")
    panel = window.overview.panel
    panel.name_input.setText("Demo")
    index = panel.currency_combo.findData("USD")
    panel.currency_combo.setCurrentIndex(index)
    panel.save_button.click()
    project = window.storage.list_projects()[0]
    assert project.currency_code == "USD"


@pytest.mark.slow
def test_project_panel_shows_the_projects_currency(window):
    """Editing a project preselects its stored primary currency."""
    project = make_project(window)
    window.storage.update_project(
        project.id, project.name, project.cbs_template_id, currency_code="EUR"
    )
    select_entry(window, "project", project.id)
    panel = window.overview.panel
    assert panel.selected_currency_code() == "EUR"


def test_overview_total_uses_the_projects_currency(window):
    """The overview Total column renders each project's own currency."""
    usd = make_project(window, "Dollar")
    window.storage.update_project(
        usd.id, usd.name, usd.cbs_template_id, currency_code="USD"
    )
    eur = make_project(window, "Euro")
    window.storage.update_project(
        eur.id, eur.name, eur.cbs_template_id, currency_code="EUR"
    )
    for project in (usd, eur):
        window.storage.add_line_item(project.id, "a", 2, 50.0, "011")
    window.overview.refresh()

    rows = {
        tree_row(window.overview.tree, r)[0]: tree_row(window.overview.tree, r)
        for r in range(len(tree_items(window.overview.tree)))
    }
    assert rows["Dollar"][TOTAL_COLUMN] == "$100.00"
    assert rows["Euro"][TOTAL_COLUMN] == "100.00 €"


@pytest.mark.slow
def test_project_panel_folder_picker_lists_the_hierarchy(window):
    """The picker lists the top level and all folders, indented by depth."""
    root = make_folder(window, "A")
    child = make_folder(window, "B", parent_id=root.id)
    other = make_folder(window, "C")
    window.overview.add_project()
    combo = window.overview.panel.folder_combo
    assert [combo.itemText(i) for i in range(combo.count())] == [
        "top level",
        "A",
        INDENT + "B",
        "C",
    ]
    assert [combo.itemData(i) for i in range(combo.count())] == [
        None,
        root.id,
        child.id,
        other.id,
    ]


def test_project_panel_folder_picker_preselects_the_context(window):
    """Create mode preselects the target folder, edit mode the current one."""
    folder = make_folder(window, "A")
    project = window.storage.create_project("P", folder_id=folder.id)
    window.overview.refresh()

    select_entry(window, "folder", folder.id)
    window.overview.add_project()
    assert window.overview.panel.selected_folder_id() == folder.id

    select_entry(window, "project", project.id)
    panel = window.overview.panel
    assert not panel.creating
    assert panel.selected_folder_id() == folder.id

    top = window.storage.create_project("T")
    window.overview.refresh()
    select_entry(window, "project", top.id)
    assert window.overview.panel.selected_folder_id() is None
    assert window.overview.panel.folder_combo.currentIndex() == 0


def test_project_panel_create_uses_the_picked_folder(window, qapp):
    """Save creates the project inside the picked folder."""
    make_folder(window, "A")
    target = make_folder(window, "B")
    window.overview.add_project()
    panel = window.overview.panel
    pick_folder(panel, target.id)
    panel.name_input.setText("P")
    panel.save_button.click()
    for _ in range(2):
        qapp.processEvents()
    project = window.storage.list_projects()[0]
    assert project.folder_id == target.id


def test_project_panel_create_at_top_level_when_picked(window, qapp):
    """Picking the top-level entry overrides the folder context."""
    folder = make_folder(window, "A")
    select_entry(window, "folder", folder.id)
    window.overview.add_project()
    panel = window.overview.panel
    assert panel.selected_folder_id() == folder.id  # context preselected
    pick_folder(panel, None)
    panel.name_input.setText("P")
    panel.save_button.click()
    for _ in range(2):
        qapp.processEvents()
    assert window.storage.list_projects()[0].folder_id is None


def test_project_panel_save_moves_the_project_and_is_undoable(window, qapp):
    """Saving a different folder moves the project, appended at the end."""
    source = make_folder(window, "A")
    target = make_folder(window, "B")
    project = window.storage.create_project("P", folder_id=source.id)
    other = window.storage.create_project("Q", folder_id=target.id)
    window.overview.refresh()

    select_entry(window, "project", project.id)
    panel = window.overview.panel
    pick_folder(panel, target.id)
    panel.save_button.click()
    for _ in range(2):
        qapp.processEvents()

    moved = window.storage.get_project(project.id)
    assert moved.folder_id == target.id
    assert moved.position == 1  # appended after "Q"
    assert window.storage.get_project(other.id).position == 0

    window.action_undo.trigger()
    for _ in range(2):
        qapp.processEvents()
    restored = window.storage.get_project(project.id)
    assert restored.folder_id == source.id
    assert restored.position == 0


def test_project_panel_save_without_folder_change_keeps_the_position(window, qapp):
    """Editing only fields must not reorder the project within its folder."""
    folder = make_folder(window, "A")
    first = window.storage.create_project("P", folder_id=folder.id)
    second = window.storage.create_project("R", folder_id=folder.id)
    window.overview.refresh()

    select_entry(window, "project", first.id)
    panel = window.overview.panel
    panel.name_input.setText("P2")
    panel.save_button.click()
    for _ in range(2):
        qapp.processEvents()

    assert window.storage.get_project(first.id).folder_id == folder.id
    assert window.storage.get_project(first.id).position == 0
    assert window.storage.get_project(second.id).position == 1


def test_overview_default_columns_hide_cbs(window):
    """Default visible columns: Name, Sponsor, Project manager, Location, Total."""
    header = overview_header(window)
    hidden = [c for c in range(header.count()) if header.isSectionHidden(c)]
    assert hidden == [1]  # only the CBS column is hidden by default
    assert not header.isSectionHidden(0)  # Name is always visible


def test_columns_button_sits_at_the_header_right(window):
    """The gear button rests at the right end of the header row."""
    button = window.overview.columns_button
    tree = window.overview.tree
    assert button.toolTip() == "Configure columns"
    assert button.x() + button.width() == tree.width() - 2
    assert button.y() == 0


def test_columns_dialog_applies_and_persists(tmp_path, qtbot, qapp, monkeypatch):
    """Accepting the dialog hides the column, stores it, and survives a restart."""
    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)
    win = MainWindow(str(seeded_db_copy(tmp_path, "app.db")), settings=settings)
    qtbot.addWidget(win)

    def fill(dialog):
        items = {
            dialog.list.item(row).text(): dialog.list.item(row)
            for row in range(dialog.list.count())
        }
        name_item = items["Name"]
        assert name_item.checkState() == Qt.Checked
        name_item.setCheckState(Qt.Unchecked)
        assert name_item.checkState() == Qt.Checked  # the locked column stays checked
        items["Location"].setCheckState(Qt.Unchecked)
        items["CBS"].setCheckState(Qt.Checked)

    fake_dialog_exec(monkeypatch, ColumnsDialog, fill)
    win.overview.columns_button.click()

    header = win.overview.tree.header()
    assert header.isSectionHidden(4)  # Location hidden
    assert not header.isSectionHidden(1)  # CBS shown
    assert settings.value("columns/overviewVisible") == "name,cbs,sponsor,manager,total"
    win2 = restart_window(win, qtbot)
    header2 = win2.overview.tree.header()
    assert header2.isSectionHidden(4)
    assert not header2.isSectionHidden(1)


def test_columns_dialog_cancel_keeps_the_columns(window, monkeypatch):
    """Rejecting the dialog changes nothing."""
    monkeypatch.setattr(ColumnsDialog, "exec", lambda self: QDialog.Rejected)
    window.overview.columns_button.click()
    header = overview_header(window)
    assert [c for c in range(header.count()) if header.isSectionHidden(c)] == [1]
    assert window.settings.value("columns/overviewVisible") is None


def test_name_column_stays_visible_without_a_saved_choice(tmp_path, qtbot):
    """A stored configuration without Name still shows Name first."""
    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)
    settings.setValue("columns/overviewVisible", "cbs,total")
    win = MainWindow(str(seeded_db_copy(tmp_path, "app.db")), settings=settings)
    qtbot.addWidget(win)
    header = win.overview.tree.header()
    hidden = [c for c in range(header.count()) if header.isSectionHidden(c)]
    assert hidden == [2, 3, 4]  # Name, CBS, and Total visible


def test_hiding_the_sorted_column_resets_the_sort(window, monkeypatch):
    """Hiding the sort column falls back to the manual order."""
    make_project(window, "Bravo")
    make_project(window, "Alpha")
    tree = window.overview.tree
    tree.header().sectionClicked.emit(TOTAL_COLUMN)
    assert tree.header().isSortIndicatorShown()

    def fill(dialog):
        for row in range(dialog.list.count()):
            item = dialog.list.item(row)
            if item.text() == "Total":
                item.setCheckState(Qt.Unchecked)

    fake_dialog_exec(monkeypatch, ColumnsDialog, fill)
    window.overview.columns_button.click()
    assert overview_header(window).isSectionHidden(TOTAL_COLUMN)
    assert not tree.header().isSortIndicatorShown()
    assert [tree_row(tree, r)[0] for r in range(2)] == ["Bravo", "Alpha"]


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


def test_reordering_moves_the_column_with_its_data(window, qapp):
    """Moving a header section moves the column with its cells."""
    project = make_project(window)
    window.storage.update_project(
        project.id, project.name, project.cbs_template_id, sponsor="ACME"
    )
    window.overview.refresh()
    tree = window.overview.tree
    header = tree.header()
    header.moveSection(header.visualIndex(2), 1)  # Sponsor to visual position 1
    qapp.processEvents()
    assert header.visualIndex(2) == 1
    assert header.visualIndex(1) == 2  # CBS shifted right
    # the data stays with the logical column, now displayed second
    assert tree_row(tree, 0)[2] == "ACME"
    assert window.settings.value("columns/overviewOrder") == (
        "name,sponsor,cbs,manager,location,total"
    )


def test_name_column_cannot_be_moved_from_first(window, qapp):
    """Name stays first when dragged away or when another column is dragged forward."""
    header = window.overview.tree.header()
    header.moveSection(header.visualIndex(0), 3)  # Name dragged away
    qapp.processEvents()
    assert header.visualIndex(0) == 0  # pulled back to the front

    header.moveSection(header.visualIndex(2), 0)  # Sponsor dragged to the front
    qapp.processEvents()
    assert header.visualIndex(0) == 0  # Name still first
    assert header.visualIndex(2) == 1  # Sponsor directly after it


def test_column_order_persists_across_restarts(tmp_path, qtbot, qapp):
    """A dragged column order is restored on the next start."""
    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)
    win = MainWindow(str(seeded_db_copy(tmp_path, "app.db")), settings=settings)
    qtbot.addWidget(win)
    win.show()
    qapp.processEvents()
    header = win.overview.tree.header()
    header.moveSection(header.visualIndex(5), 1)  # Total to visual position 1
    qapp.processEvents()
    win2 = restart_window(win, qtbot)
    header2 = win2.overview.tree.header()
    assert header2.visualIndex(5) == 1  # Total still second
    assert header2.visualIndex(0) == 0  # Name still first


def test_column_widths_follow_the_column_identity(tmp_path, qtbot, qapp):
    """A resized column keeps its width across reordering and a restart."""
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
    header.moveSection(header.visualIndex(2), 1)  # reorder after resizing
    qapp.processEvents()
    win2 = restart_window(win, qtbot)
    win2.show()
    qapp.processEvents()
    qapp.processEvents()
    header2 = win2.overview.tree.header()
    assert header2.visualIndex(2) == 1  # order restored
    assert header2.sectionSize(2) == 333  # width followed the identity


def test_sorting_works_on_a_moved_column(window, qapp):
    """Sorting by a moved column still uses that column's values."""
    high = make_project(window, "High")
    low = make_project(window, "Low")
    window.storage.add_line_item(high.id, "x", 2, 50.0, "011")
    window.storage.add_line_item(low.id, "x", 1, 10.0, "011")
    window.overview.refresh()
    tree = window.overview.tree
    header = tree.header()
    header.moveSection(header.visualIndex(TOTAL_COLUMN), 1)  # Total second
    qapp.processEvents()

    header.sectionClicked.emit(TOTAL_COLUMN)
    assert [tree_row(tree, r)[0] for r in range(2)] == ["Low", "High"]
    assert header.sortIndicatorSection() == TOTAL_COLUMN


def test_columns_dialog_reorders_and_persists(window, monkeypatch):
    """Moving rows in the dialog reorders the header and stores the order."""
    header = window.overview.tree.header()

    def fill(dialog):
        # move the Total row (last) up to position 1
        dialog.list.setCurrentRow(dialog.list.count() - 1)
        for _ in range(dialog.list.count() - 2):
            dialog.up_button.click()

    fake_dialog_exec(monkeypatch, ColumnsDialog, fill)
    window.overview.columns_button.click()

    assert header.visualIndex(TOTAL_COLUMN) == 1
    assert header.visualIndex(0) == 0  # Name still first
    assert window.settings.value("columns/overviewOrder") == (
        "name,total,cbs,sponsor,manager,location"
    )


def test_columns_dialog_keeps_name_first(window, monkeypatch):
    """The Name row cannot be moved, and no row can move above it."""
    captured = {}

    def fill(dialog):
        dialog.list.setCurrentRow(0)  # the Name row
        assert not dialog.down_button.isEnabled()
        dialog.down_button.click()
        captured["after_name_down"] = dialog.ordered_keys()
        dialog.list.setCurrentRow(1)  # the first movable row
        assert not dialog.up_button.isEnabled()
        dialog.up_button.click()
        captured["after_row1_up"] = dialog.ordered_keys()

    fake_dialog_exec(monkeypatch, ColumnsDialog, fill)
    window.overview.columns_button.click()

    default = ["name", "cbs", "sponsor", "manager", "location", "total"]
    assert captured["after_name_down"] == default
    assert captured["after_row1_up"] == default




def _confirm_subproject_deletion(monkeypatch, answer):
    """Patch the delete confirmation to always answer `answer`."""
    monkeypatch.setattr(
        "PySide6.QtWidgets.QMessageBox.question",
        staticmethod(lambda *a, **k: answer),
    )


def test_overview_add_subproject_via_dialog(window, monkeypatch):
    """The subprojects section's Add button opens a dialog; accept creates the subproject."""
    from pinke.dialogs import SubprojectDialog

    project = make_project(window)
    select_tree_row(window.overview.tree, 0)
    panel = window.overview.panel
    assert not panel.isHidden()
    # the section sits above the Save/Delete buttons and shows No. + Name only
    assert tree_headers(panel.subprojects_tree) == ["Pos.", "Name"]
    assert panel.subprojects_label.text() == "Subprojects"
    assert panel.add_subproject_button.text() == "Add"
    assert panel.edit_subproject_button.text() == "Edit"
    assert panel.delete_subproject_button.text() == "Delete"
    assert tree_items(panel.subprojects_tree) == []

    def fill(dialog):
        assert dialog.windowTitle() == "Add subproject"
        dialog.name_input.setText("Part A")
        dialog.description_edit.setPlainText("first part")

    fake_dialog_exec(monkeypatch, SubprojectDialog, fill)
    panel.add_subproject_button.click()
    subs = window.storage.list_subprojects(project.id)
    assert [(s.name, s.description, s.position) for s in subs] == [("Part A", "first part", 0)]
    rows = tree_items(panel.subprojects_tree)
    assert [(r.text(0), r.text(1)) for r in rows] == [("01", "Part A")]
    assert rows[0].data(0, Qt.ItemDataRole.UserRole) == ("subproject", subs[0].id)

    # a second subproject via the dialog gets "02"
    def fill2(dialog):
        dialog.name_input.setText("Part B")

    fake_dialog_exec(monkeypatch, SubprojectDialog, fill2)
    panel.add_subproject_button.click()
    rows = tree_items(panel.subprojects_tree)
    assert [(r.text(0), r.text(1)) for r in rows] == [("01", "Part A"), ("02", "Part B")]


def test_overview_subproject_dialog_rejects_empty_name(window, monkeypatch):
    """Accepting the dialog with an empty name creates nothing, shows an error."""
    from pinke.dialogs import SubprojectDialog

    project = make_project(window)
    select_tree_row(window.overview.tree, 0)
    panel = window.overview.panel

    def fill(dialog):
        dialog.name_input.setText("   ")

    fake_dialog_exec(monkeypatch, SubprojectDialog, fill)  # accept() fails validation
    panel.add_subproject_button.click()
    assert window.storage.list_subprojects(project.id) == []
    assert tree_items(panel.subprojects_tree) == []


def test_overview_subprojects_tree_column_modes(window):
    """The Pos. column fits its content; the Name column takes the rest."""
    from PySide6.QtWidgets import QHeaderView

    make_project(window)
    select_tree_row(window.overview.tree, 0)
    header = window.overview.panel.subprojects_tree.header()
    assert header.sectionResizeMode(0) == QHeaderView.ResizeMode.ResizeToContents
    assert header.sectionResizeMode(1) == QHeaderView.ResizeMode.Stretch


def test_overview_subprojects_section_gap_under_short_description(window, qapp):
    """A normal gap between the Short description field's bottom edge and the sections."""
    make_project(window)
    select_tree_row(window.overview.tree, 0)
    window.show()
    for _ in range(3):
        qapp.processEvents()
    panel = window.overview.panel
    layout = panel.content_layout
    assert layout.spacing() == 0  # no implicit gaps; spacers mark the wanted ones
    desc = layout.indexOf(panel.description)
    field_spacer = layout.itemAt(desc + 1)  # normal gap under the field's drag grip
    assert field_spacer is not None and field_spacer.widget() is None and field_spacer.layout() is None
    assert layout.indexOf(panel.subprojects_label) == desc + 2
    label_spacer = layout.itemAt(desc + 3)  # gap between label and tree
    assert label_spacer is not None and label_spacer.widget() is None and label_spacer.layout() is None
    assert layout.indexOf(panel.subprojects_tree) == desc + 4
    buttons_item = layout.itemAt(desc + 5)  # Add/Edit/Delete row follows the tree directly
    assert buttons_item is not None and buttons_item.layout() is not None
    # the description field itself carries no buffer pane: its height is fixed
    assert panel.description.splitter is None
    assert panel.description.height() == panel.description.maximumHeight()
    # the label->tree gap and the field->label gap equal the
    # "Short description" label->edit gap (the style default)
    ref_gap = panel.description.edit.y() - (
        panel.description.label.y() + panel.description.label.height()
    )
    field_bottom = panel.description.y() + panel.description.height()
    assert abs(panel.subprojects_label.y() - field_bottom - ref_gap) <= 1
    sub_gap = panel.subprojects_tree.y() - (
        panel.subprojects_label.y() + panel.subprojects_label.height()
    )
    assert abs(sub_gap - ref_gap) <= 1
    # a normal spacer separates the subprojects section from the phases section
    spacer = layout.itemAt(desc + 6)
    assert spacer is not None and spacer.widget() is None and spacer.layout() is None
    assert layout.indexOf(panel.phases_label) == desc + 7
    phases_label_spacer = layout.itemAt(desc + 8)  # same label->tree gap here
    assert (
        phases_label_spacer is not None
        and phases_label_spacer.widget() is None
        and phases_label_spacer.layout() is None
    )
    assert layout.indexOf(panel.phases_tree) == desc + 9
    phase_buttons = layout.itemAt(desc + 10)
    assert phase_buttons is not None and phase_buttons.layout() is not None
    phase_gap = panel.phases_tree.y() - (
        panel.phases_label.y() + panel.phases_label.height()
    )
    assert abs(phase_gap - ref_gap) <= 1
    buttons_bottom = panel.add_subproject_button.y() + panel.add_subproject_button.height()
    assert panel.phases_label.y() > buttons_bottom  # visible gap between the sections
    # gaps are kept elsewhere: a spacer item sits between the form and the description
    form_spacer = layout.itemAt(desc - 1)
    assert form_spacer is not None and form_spacer.widget() is None and form_spacer.layout() is None


def test_rebuilt_detail_view_structure(window, qapp):
    """The rebuilt detail view lists its elements in the specified order."""
    make_project(window)
    select_tree_row(window.overview.tree, 0)
    window.show()
    for _ in range(3):
        qapp.processEvents()
    panel = window.overview.panel
    layout = panel.content_layout

    def widget_at(index):
        item = layout.itemAt(index)
        return item.widget() if item is not None else None

    # scroll area wraps the content; horizontal scrollbar stays off
    assert panel.scroll_area.widget() is panel.content
    assert (
        panel.scroll_area.horizontalScrollBarPolicy()
        == Qt.ScrollBarPolicy.ScrollBarAlwaysOff
    )
    # top to bottom: close button, gap, form, gap, description editor, gap,
    # subprojects label, gap, table, buttons, gap, phases label, gap, table,
    # buttons, gap, error label, gap, Save/Delete row, stretch
    assert widget_at(0) is panel.close_button
    form = widget_at(2)
    assert form is not None and isinstance(form.layout(), QFormLayout)
    assert layout.indexOf(panel.description) == 4
    assert layout.indexOf(panel.subprojects_label) == 6
    assert layout.indexOf(panel.subprojects_tree) == 8
    assert layout.indexOf(panel.phases_label) == 11
    assert layout.indexOf(panel.phases_tree) == 13
    assert widget_at(16) is panel.error_label
    action_row = layout.itemAt(layout.count() - 2).layout()
    assert action_row is not None
    assert action_row.indexOf(panel.save_button) >= 0  # Save/Delete last
    assert action_row.indexOf(panel.delete_button) >= 0
    # the form fields in the requested order
    form_layout = form.layout()
    assert form_layout.rowCount() == 7
    expected_fields = [
        panel.name_input,
        panel.folder_combo,
        panel.template_combo,
        panel.currency_combo,
        panel.sponsor_input,
        panel.manager_input,
        panel.location_input,
    ]
    for row, field in enumerate(expected_fields):
        item = form_layout.itemAt(row, QFormLayout.ItemRole.FieldRole)
        assert item is not None and item.widget() is field
    # both tables: two columns, "Pos." content-fitted, "Name" stretching
    for tree in (panel.subprojects_tree, panel.phases_tree):
        assert tree.columnCount() == 2
        header = tree.header()
        assert header.sectionResizeMode(0) == QHeaderView.ResizeMode.ResizeToContents
        assert header.sectionResizeMode(1) == QHeaderView.ResizeMode.Stretch
    # each section's button row: Add, Edit, Delete in order
    for row_index, add, edit, delete in (
        (9, panel.add_subproject_button, panel.edit_subproject_button, panel.delete_subproject_button),
        (14, panel.add_phase_button, panel.edit_phase_button, panel.delete_phase_button),
    ):
        row = layout.itemAt(row_index).layout()
        assert row is not None
        assert row.indexOf(add) == 0
        assert row.indexOf(edit) == 1
        assert row.indexOf(delete) == 2


def test_project_panel_scrolls_vertically_when_window_is_short(window, qapp):
    """A short window gives the project detail view a vertical scrollbar.

    All elements stay reachable by scrolling; the horizontal scrollbar stays
    off, and a tall window shows no vertical scrollbar at all.
    """
    make_project(window)
    select_tree_row(window.overview.tree, 0)
    panel = window.overview.panel
    window.resize(1400, 1400)
    window.show()
    for _ in range(3):
        qapp.processEvents()
    vbar = panel.scroll_area.verticalScrollBar()
    assert vbar.maximum() == 0  # everything fits: no scrollbar
    assert (
        panel.scroll_area.horizontalScrollBarPolicy()
        == Qt.ScrollBarPolicy.ScrollBarAlwaysOff
    )

    window.resize(1000, 420)  # too short for form + description + both sections
    for _ in range(3):
        qapp.processEvents()
    assert vbar.maximum() > 0  # content taller than the viewport: scrollable
    vbar.setValue(vbar.maximum())
    qapp.processEvents()
    save_pos = panel.save_button.mapTo(panel.scroll_area.viewport(), QPoint(0, 0))
    assert 0 <= save_pos.y() <= panel.scroll_area.viewport().height()  # reachable


def test_subproject_dialog_is_large_enough(window):
    """The add/edit subproject dialog has a comfortable minimum size."""
    from pinke.dialogs import SubprojectDialog

    project = make_project(window)
    dialog = SubprojectDialog(window.storage, project.id, window)
    assert dialog.minimumWidth() >= 480
    assert dialog.minimumHeight() >= 320
    dialog.deleteLater()


def test_overview_edit_subproject_via_button(window, monkeypatch):
    """The Edit button opens the dialog prefilled; accept updates the subproject."""
    from pinke.dialogs import SubprojectDialog

    project = make_project(window)
    first = window.storage.create_subproject(project.id, "Part A", "old text")
    window.storage.create_subproject(project.id, "Part B")
    select_tree_row(window.overview.tree, 0)
    panel = window.overview.panel
    panel.subprojects_tree.setCurrentItem(tree_items(panel.subprojects_tree)[0])

    def fill(dialog):
        assert dialog.windowTitle() == "Edit subproject"
        assert dialog.name_input.text() == "Part A"  # prefilled
        assert dialog.description_edit.toPlainText() == "old text"  # prefilled
        dialog.name_input.setText("Part A renamed")
        dialog.description_edit.setPlainText("new text")

    fake_dialog_exec(monkeypatch, SubprojectDialog, fill)
    panel.edit_subproject_button.click()
    subs = window.storage.list_subprojects(project.id)
    assert [(s.name, s.description, s.position) for s in subs] == [
        ("Part A renamed", "new text", 0),
        ("Part B", "", 1),
    ]
    assert subs[0].id == first.id  # editing keeps the id and position
    rows = tree_items(panel.subprojects_tree)
    assert [(r.text(0), r.text(1)) for r in rows] == [("01", "Part A renamed"), ("02", "Part B")]


def test_overview_edit_subproject_via_double_click(window, monkeypatch):
    """Double-clicking a subproject row is equivalent to clicking Edit."""
    from pinke.dialogs import SubprojectDialog

    project = make_project(window)
    window.storage.create_subproject(project.id, "Part A")
    select_tree_row(window.overview.tree, 0)
    panel = window.overview.panel
    row = tree_items(panel.subprojects_tree)[0]
    panel.subprojects_tree.setCurrentItem(row)  # a real click selects the row first

    def fill(dialog):
        assert dialog.windowTitle() == "Edit subproject"
        assert dialog.name_input.text() == "Part A"
        dialog.name_input.setText("Part A edited")

    fake_dialog_exec(monkeypatch, SubprojectDialog, fill)
    panel.subprojects_tree.itemDoubleClicked.emit(row, 1)
    subs = window.storage.list_subprojects(project.id)
    assert [(s.name, s.position) for s in subs] == [("Part A edited", 0)]
    assert [r.text(1) for r in tree_items(panel.subprojects_tree)] == ["Part A edited"]


def test_overview_edit_subproject_without_selection_shows_error(window):
    """Edit without a selected subproject row shows an error, opens no dialog."""
    project = make_project(window)
    window.storage.create_subproject(project.id, "Part A")
    select_tree_row(window.overview.tree, 0)
    panel = window.overview.panel
    panel.subprojects_tree.setCurrentItem(None)
    panel.edit_subproject_button.click()
    assert window.overview.error_label.text() == "select a subproject first"


def test_overview_project_panel_lists_phases(window):
    """Selecting a project lists its phases (Pos. + Name) with Add/Edit/Delete buttons."""
    project = make_project(window)
    window.storage.create_phase(project.id, "Phase A", "d1")
    window.storage.create_phase(project.id, "Phase B")
    select_tree_row(window.overview.tree, 0)
    panel = window.overview.panel
    assert panel.phases_label.text() == "Project phases"
    assert tree_headers(panel.phases_tree) == ["Pos.", "Name"]
    assert panel.add_phase_button.text() == "Add"
    assert panel.edit_phase_button.text() == "Edit"
    assert panel.delete_phase_button.text() == "Delete"
    rows = tree_items(panel.phases_tree)
    assert [(r.text(0), r.text(1)) for r in rows] == [("01", "Phase A"), ("02", "Phase B")]


def test_overview_add_phase_via_dialog(window, monkeypatch):
    """The phases section's Add button opens a dialog; accept creates the phase."""
    from pinke.dialogs import PhaseDialog

    project = make_project(window)
    select_tree_row(window.overview.tree, 0)
    panel = window.overview.panel

    def fill(dialog):
        assert dialog.windowTitle() == "Add phase"
        dialog.name_input.setText("Phase A")
        dialog.description_edit.setPlainText("first phase")

    fake_dialog_exec(monkeypatch, PhaseDialog, fill)
    panel.add_phase_button.click()
    phases = window.storage.list_phases(project.id)
    assert [(p.name, p.description, p.position) for p in phases] == [
        ("Phase A", "first phase", 0)
    ]
    rows = tree_items(panel.phases_tree)
    assert [(r.text(0), r.text(1)) for r in rows] == [("01", "Phase A")]
    assert rows[0].data(0, Qt.ItemDataRole.UserRole) == ("phase", phases[0].id)


def test_overview_edit_phase_via_button_and_double_click(window, monkeypatch):
    """Edit button and row double-click both open the prefilled dialog; accept updates."""
    from pinke.dialogs import PhaseDialog

    project = make_project(window)
    first = window.storage.create_phase(project.id, "Phase A", "old text")
    window.storage.create_phase(project.id, "Phase B")
    select_tree_row(window.overview.tree, 0)
    panel = window.overview.panel
    panel.phases_tree.setCurrentItem(tree_items(panel.phases_tree)[0])

    def fill(dialog):
        assert dialog.windowTitle() == "Edit phase"
        assert dialog.name_input.text() == "Phase A"  # prefilled
        assert dialog.description_edit.toPlainText() == "old text"  # prefilled
        dialog.name_input.setText("Phase A renamed")

    fake_dialog_exec(monkeypatch, PhaseDialog, fill)
    panel.edit_phase_button.click()
    phases = window.storage.list_phases(project.id)
    assert [(p.name, p.description, p.position) for p in phases] == [
        ("Phase A renamed", "old text", 0),
        ("Phase B", "", 1),
    ]
    assert phases[0].id == first.id  # editing keeps the id and position
    assert [r.text(1) for r in tree_items(panel.phases_tree)] == ["Phase A renamed", "Phase B"]

    # double-clicking the second row is equivalent to clicking Edit
    def fill2(dialog):
        assert dialog.windowTitle() == "Edit phase"
        assert dialog.name_input.text() == "Phase B"
        dialog.name_input.setText("Phase B edited")

    fake_dialog_exec(monkeypatch, PhaseDialog, fill2)
    row = tree_items(panel.phases_tree)[1]
    panel.phases_tree.setCurrentItem(row)  # a real click selects the row first
    panel.phases_tree.itemDoubleClicked.emit(row, 1)
    assert [p.name for p in window.storage.list_phases(project.id)] == [
        "Phase A renamed",
        "Phase B edited",
    ]


def test_overview_delete_phase_button(window, monkeypatch):
    """The phases Delete button removes the selected phase after confirmation; renumbers."""
    from PySide6.QtWidgets import QMessageBox

    _confirm_subproject_deletion(monkeypatch, QMessageBox.Yes)  # same confirm patch
    project = make_project(window)
    a = window.storage.create_phase(project.id, "Phase A")
    window.storage.create_phase(project.id, "Phase B")
    select_tree_row(window.overview.tree, 0)
    panel = window.overview.panel
    panel.phases_tree.setCurrentItem(tree_items(panel.phases_tree)[0])
    panel.delete_phase_button.click()
    phases = window.storage.list_phases(project.id)
    assert [(p.name, p.position) for p in phases] == [("Phase B", 0)]
    assert a.id not in [p.id for p in phases]
    assert [(r.text(0), r.text(1)) for r in tree_items(panel.phases_tree)] == [("01", "Phase B")]
    # cancelling the confirmation keeps the phase
    _confirm_subproject_deletion(monkeypatch, QMessageBox.Cancel)
    panel.phases_tree.setCurrentItem(tree_items(panel.phases_tree)[0])
    panel.delete_phase_button.click()
    assert len(window.storage.list_phases(project.id)) == 1


def test_overview_phase_drag_reorder_renumbers_and_saved_first_on_save(window):
    """A phase drag renumbers the list immediately; Save stores the order first."""
    project = make_project(window)
    window.storage.create_phase(project.id, "Phase A")
    window.storage.create_phase(project.id, "Phase B")
    window.storage.create_phase(project.id, "Phase C")
    select_tree_row(window.overview.tree, 0)
    panel = window.overview.panel
    tree = panel.phases_tree
    assert [r.text(1) for r in tree_items(tree)] == ["Phase A", "Phase B", "Phase C"]

    # simulate a drag of "Phase A" to the end
    item = tree.takeTopLevelItem(0)
    tree.insertTopLevelItem(2, item)
    tree.setCurrentItem(item)
    tree.reordered.emit()  # what ReorderableTree emits after a completed move
    assert [r.text(1) for r in tree_items(tree)] == ["Phase B", "Phase C", "Phase A"]
    assert [r.text(0) for r in tree_items(tree)] == ["01", "02", "03"]  # renumbered at once
    assert panel.pending_phase_order() is not None
    # not stored yet
    assert [p.name for p in window.storage.list_phases(project.id)] == [
        "Phase A", "Phase B", "Phase C",
    ]

    panel.save_button.click()  # Save stores the phase order first, then the project
    assert [(p.name, p.position) for p in window.storage.list_phases(project.id)] == [
        ("Phase B", 0),
        ("Phase C", 1),
        ("Phase A", 2),
    ]
    assert panel.pending_phase_order() is None


def test_overview_phases_hidden_in_create_mode(window):
    """The project panel in create mode (Add project) shows no phases section."""
    make_project(window)
    trigger_action(window, "Add project")
    panel = window.overview.panel
    assert panel.creating
    assert panel.phases_tree.isHidden()
    assert panel.phases_label.isHidden()
    assert panel.add_phase_button.isHidden()
    assert panel.edit_phase_button.isHidden()
    assert panel.delete_phase_button.isHidden()


def test_overview_delete_subproject_button(window, monkeypatch):
    """The Delete button removes the selected subproject after confirmation; list renumbers."""
    from PySide6.QtWidgets import QMessageBox

    _confirm_subproject_deletion(monkeypatch, QMessageBox.Yes)
    project = make_project(window)
    a = window.storage.create_subproject(project.id, "Part A")
    window.storage.create_subproject(project.id, "Part B")
    select_tree_row(window.overview.tree, 0)
    panel = window.overview.panel
    assert [r.text(1) for r in tree_items(panel.subprojects_tree)] == ["Part A", "Part B"]

    # no selection -> error, nothing happens
    panel.subprojects_tree.setCurrentItem(None)
    panel.delete_subproject_button.click()
    assert window.overview.error_label.text() == "select a subproject first"
    assert len(window.storage.list_subprojects(project.id)) == 2

    # select "Part A" and delete it
    panel.subprojects_tree.setCurrentItem(tree_items(panel.subprojects_tree)[0])
    panel.delete_subproject_button.click()
    subs = window.storage.list_subprojects(project.id)
    assert [(s.name, s.position) for s in subs] == [("Part B", 0)]
    rows = tree_items(panel.subprojects_tree)
    assert [(r.text(0), r.text(1)) for r in rows] == [("01", "Part B")]
    assert a.id not in [s.id for s in subs]

    # cancelling the confirmation keeps the subproject
    _confirm_subproject_deletion(monkeypatch, QMessageBox.Cancel)
    panel.subprojects_tree.setCurrentItem(tree_items(panel.subprojects_tree)[0])
    panel.delete_subproject_button.click()
    assert len(window.storage.list_subprojects(project.id)) == 1


def _drag_reorder(panel, from_index, to_index):
    """Simulate a drag'n'drop move of a top-level row in the subprojects tree."""
    tree = panel.subprojects_tree
    item = tree.takeTopLevelItem(from_index)
    tree.insertTopLevelItem(to_index, item)
    tree.setCurrentItem(item)
    tree.reordered.emit()  # what ReorderableTree.dropEvent emits after a real drop


def test_subprojects_tree_drop_onto_row_never_loses_a_row(window, monkeypatch, qapp):
    """Dropping the lower row onto the upper one swaps them; no row vanishes.

    Regression test: a plain InternalMove tree nests a row dropped onto
    another row as its child, so with rootIsDecorated(False) it disappeared
    from the list; moving the row manually in dropEvent made the view's
    post-drag source-row removal delete a second row. The drop must go
    through the model with the invisible root as parent instead.

    Emulates the full real-drag sequence offscreen: the view's dropEvent
    inserts the dragged row at the drop position via dropMimeData, then
    startDrag removes the source row (MoveAction) — tracked here through a
    persistent index, exactly like the view does.
    """
    from PySide6.QtCore import QPersistentModelIndex, QPointF, Qt
    from PySide6.QtGui import QDropEvent
    from PySide6.QtWidgets import QAbstractItemView

    project = make_project(window)
    window.storage.create_subproject(project.id, "Part A")
    window.storage.create_subproject(project.id, "Part B")
    select_tree_row(window.overview.tree, 0)
    tree = window.overview.panel.subprojects_tree
    assert [r.text(1) for r in tree_items(tree)] == ["Part A", "Part B"]
    ids_before = [r.data(0, Qt.ItemDataRole.UserRole) for r in tree_items(tree)]
    tree.setMinimumHeight(200)
    tree.setMaximumHeight(400)
    window.show()
    qapp.processEvents()

    # drag the lower row ("Part B", row 1) onto the upper row ("Part A", row 0)
    model = tree.model()
    dragged = QPersistentModelIndex(model.index(1, 0))
    mime = model.mimeData([model.index(1, c) for c in range(model.columnCount())])
    target_rect = tree.visualItemRect(tree.topLevelItem(0))
    event = QDropEvent(
        QPointF(target_rect.center()), Qt.DropAction.MoveAction, mime,
        Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier,
    )
    monkeypatch.setattr(
        tree, "dropIndicatorPosition",
        lambda: QAbstractItemView.DropIndicatorPosition.OnItem,
    )
    tree.dropEvent(event)  # model inserts "Part B" at top-level row 0
    qapp.processEvents()
    assert event.isAccepted() and event.dropAction() == Qt.DropAction.MoveAction
    assert tree.topLevelItemCount() == 3  # copy inserted; source removed next
    # startDrag cleanup: remove the dragged source row (persistent index shifted)
    model.removeRow(dragged.row(), dragged.parent())
    qapp.processEvents()
    # both rows still there, now swapped; the panel marked the order pending
    assert tree.topLevelItemCount() == 2
    assert [r.text(1) for r in tree_items(tree)] == ["Part B", "Part A"]
    # the displayed numbers follow the new list order immediately
    assert [r.text(0) for r in tree_items(tree)] == ["01", "02"]
    assert [r.data(0, Qt.ItemDataRole.UserRole) for r in tree_items(tree)] == [
        ids_before[1], ids_before[0]
    ]  # the subproject ids travel with their rows
    assert window.overview.panel.pending_subproject_order() is not None
    # nothing stored yet; Save persists the swapped order
    window.overview.panel.save_button.click()
    subs = window.storage.list_subprojects(project.id)
    assert [(s.name, s.position) for s in subs] == [("Part B", 0), ("Part A", 1)]


def test_overview_subproject_drag_reorder_saved_first_on_save(window):
    """Drag'n'drop reorder is pending until the panel's Save stores it first."""
    project = make_project(window)
    window.storage.create_subproject(project.id, "Part A")
    window.storage.create_subproject(project.id, "Part B")
    window.storage.create_subproject(project.id, "Part C")
    select_tree_row(window.overview.tree, 0)
    panel = window.overview.panel
    tree = panel.subprojects_tree
    assert [r.text(1) for r in tree_items(tree)] == ["Part A", "Part B", "Part C"]

    _drag_reorder(panel, 0, 2)  # move "Part A" to the end
    assert [r.text(1) for r in tree_items(tree)] == ["Part B", "Part C", "Part A"]
    # the numbers follow the new list order immediately; storage stays pending
    assert [r.text(0) for r in tree_items(tree)] == ["01", "02", "03"]
    assert panel.pending_subproject_order() is not None
    # not stored yet
    assert [s.name for s in window.storage.list_subprojects(project.id)] == [
        "Part A", "Part B", "Part C",
    ]

    panel.name_input.setText("Demo renamed")
    panel.save_button.click()  # Save stores the subproject order first, then the project
    subs = window.storage.list_subprojects(project.id)
    assert [(s.name, s.position) for s in subs] == [("Part B", 0), ("Part C", 1), ("Part A", 2)]
    assert window.storage.get_project(project.id).name == "Demo renamed"
    assert panel.pending_subproject_order() is None
    # the reopened panel shows the new order with renumbered rows
    assert [r.text(1) for r in tree_items(panel.subprojects_tree)] == ["Part B", "Part C", "Part A"]
    assert [r.text(0) for r in tree_items(panel.subprojects_tree)] == ["01", "02", "03"]


def test_overview_project_panel_lists_existing_subprojects(window):
    """Selecting a project lists its subprojects (position + name) in the detail panel."""
    project = make_project(window)
    window.storage.create_subproject(project.id, "Part A", "d1")
    window.storage.create_subproject(project.id, "Part B")
    select_tree_row(window.overview.tree, 0)
    rows = tree_items(window.overview.panel.subprojects_tree)
    assert [(r.text(0), r.text(1)) for r in rows] == [("01", "Part A"), ("02", "Part B")]


def test_overview_subprojects_hidden_in_create_mode(window):
    """The project panel in create mode (Add project) shows no subprojects section."""
    make_project(window)
    trigger_action(window, "Add project")
    panel = window.overview.panel
    assert panel.creating
    assert panel.subprojects_tree.isHidden()
    assert panel.subprojects_label.isHidden()
    assert panel.add_subproject_button.isHidden()
    assert panel.delete_subproject_button.isHidden()


def test_subproject_ui_labels_follow_the_active_language(window):
    """The subprojects section is translated to German."""
    set_language(GERMAN)
    try:
        window.apply_language()  # retranslate the existing window
        project = make_project(window)
        select_tree_row(window.overview.tree, 0)
        panel = window.overview.panel
        assert panel.subprojects_label.text() == "Unterprojekte"
        assert tree_headers(panel.subprojects_tree) == ["Pos.", "Name"]
        assert panel.add_subproject_button.text() == "Hinzufügen"
        assert panel.edit_subproject_button.text() == "Bearbeiten"
        assert panel.delete_subproject_button.text() == "Löschen"
        assert panel.phases_label.text() == "Projektphasen"
        assert tree_headers(panel.phases_tree) == ["Pos.", "Name"]
        assert panel.add_phase_button.text() == "Hinzufügen"
        assert panel.edit_phase_button.text() == "Bearbeiten"
        assert panel.delete_phase_button.text() == "Löschen"
        # no selection -> German error
        panel.delete_subproject_button.click()
        assert window.overview.error_label.text() == "Zuerst ein Unterprojekt auswählen"
        panel.delete_phase_button.click()
        assert window.overview.error_label.text() == "Zuerst eine Phase auswählen"
    finally:
        set_language("en")
