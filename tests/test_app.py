"""Headless tests for the PySide6 (Qt) UI: offscreen platform, temp database."""
import os

import pytest
from PySide6.QtCore import QMimeData, QPoint, QPointF, QSettings, Qt
from PySide6.QtGui import QDragMoveEvent, QDropEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QDialog,
    QHeaderView,
    QTabBar,
    QTableWidget,
    QTreeWidget,
)

import pinke.app as app_module
from pinke.app import (
    COLUMNS_BUTTON_STRIP,
    DB_FILENAME,
    DEFAULT_WINDOW_HEIGHT,
    DEFAULT_WINDOW_WIDTH,
    INDENT,
    TOP_LEVEL_LABEL,
    MainWindow,
    PinkeApp,
    ProjectDetailScreen,
    kind_icon,
)
from pinke.dialogs import ColumnsDialog, PreferencesDialog
from pinke.i18n import GERMAN, LANGUAGE_SETTING_KEY, set_language
from pinke.undo import UNDO_STEPS_SETTING_KEY

OVERVIEW_HEADERS = ["Name", "CBS", "Sponsor", "Project manager", "Location", "Total"]
"""All overview tree column headers, in registry order (English)."""

TOTAL_COLUMN = 5
"""Index of the Total column in the overview tree."""


@pytest.fixture
def window(tmp_path, qapp, qtbot):
    """A MainWindow on a fresh temp database; closed (and storage closed) after the test."""
    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)
    win = MainWindow(str(tmp_path / "app.db"), settings=settings)
    qtbot.addWidget(win)
    return win


def menu_action(win, menu_name, label):
    """A QAction of a menu-bar menu, found by its label."""
    for action in win.menus[menu_name].actions():
        if action.text() == label:
            return action
    return None


def toolbar_actions(win):
    """The current toolbar actions."""
    return list(win.toolbar.actions())


def action_texts(win):
    return [a.text() for a in toolbar_actions(win)]


def trigger_action(win, label):
    """Trigger the toolbar action with the given label."""
    for action in toolbar_actions(win):
        if action.text() == label:
            action.trigger()
            return
    raise AssertionError(f"no toolbar action {label!r} in {action_texts(win)}")


def table_headers(table):
    """Header labels of a QTableWidget, in column order."""
    return [table.horizontalHeaderItem(c).text() for c in range(table.columnCount())]


def table_row(table, row_index):
    """Cell texts of one table row."""
    return [table.item(row_index, c).text() for c in range(table.columnCount())]


def tree_items(tree):
    """All visible items of the overview tree in display order."""
    items = []

    def walk(item):
        items.append(item)
        if item.isExpanded():
            for index in range(item.childCount()):
                walk(item.child(index))

    for index in range(tree.topLevelItemCount()):
        walk(tree.topLevelItem(index))
    return items


def tree_row(tree, row_index):
    """Cell texts of one visible tree row."""
    item = tree_items(tree)[row_index]
    return [item.text(c) for c in range(tree.columnCount())]


def tree_headers(tree):
    """Header labels of the overview tree, in column order."""
    return [tree.headerItem().text(c) for c in range(tree.columnCount())]


def select_tree_row(tree, row_index):
    """Select a visible tree row by index (triggers the selection signals)."""
    tree.setCurrentItem(tree_items(tree)[row_index])


def item_rows(detail):
    """The visible line-item rows of the project detail tree (no entry rows)."""
    return [
        item
        for item in tree_items(detail.items_tree)
        if item.data(0, Qt.ItemDataRole.UserRole)[0] == "item"
    ]


def select_item_row(detail, row_index=0):
    """Select a visible line-item row of the detail tree by index."""
    detail.items_tree.setCurrentItem(item_rows(detail)[row_index])


def make_project(win, name="Demo"):
    """Create a project in storage and refresh the overview table."""
    project = win.storage.create_project(name)
    win.overview.refresh()
    return project


def drag_handle(qapp, handle, delta_y, steps=12):
    """Drag a splitter handle vertically by delta_y pixels with real mouse events.

    The events go directly to the handle widget (the offscreen platform does
    not hit-test children), and the handle-local position is recomputed from
    the global target on every step because the handle moves during the drag.
    """
    start_global = handle.mapToGlobal(QPoint(handle.width() // 2, handle.height() // 2))
    QTest.mousePress(
        handle,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
        QPoint(handle.width() // 2, handle.height() // 2),
    )
    for i in range(1, steps + 1):
        target = start_global + QPoint(0, delta_y * i // steps)
        QTest.mouseMove(handle, handle.mapFromGlobal(target))
        qapp.processEvents()
    QTest.mouseRelease(
        handle,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
        handle.mapFromGlobal(start_global + QPoint(0, delta_y)),
    )
    qapp.processEvents()


def open_project_tab(win, project):
    """Open a project's detail tab and return its screen."""
    win.open_project(project)
    return win._project_tabs[project.id]


def fake_dialog_exec(monkeypatch, dialog_class, fill):
    """Patch a dialog class's exec: fill the fields, accept, return the result.

    Mirrors a real modal run: the result is Accepted only when the dialog's
    accept logic succeeded.
    """

    def fake_exec(dialog):
        fill(dialog)
        dialog.accept()
        return dialog.result()

    monkeypatch.setattr(dialog_class, "exec", fake_exec)


def test_build_shows_permanent_overview_tab(window):
    assert window.tabs.currentWidget() is window.overview
    assert window.tabs.count() == 1
    # the overview tab has no close button
    assert window.tabs.tabBar().tabButton(0, QTabBar.RightSide) is None
    assert not window.overview.empty_label.isHidden()


def test_native_menu_bar_with_menus(window):
    menus = {a.menu().title() for a in window.menuBar().actions()}
    for menu in ("File", "CBS", "Help"):
        assert menu in menus
    assert menu_action(window, "File", "New project") is not None
    assert menu_action(window, "File", "Quit") is not None
    assert menu_action(window, "CBS", "CBS templates") is not None
    assert menu_action(window, "Help", "About") is not None


def test_menu_quit_closes_window_and_saves_size(window, qapp):
    window.show()
    window.resize(640, 480)
    qapp.processEvents()
    menu_action(window, "File", "Quit").trigger()
    qapp.processEvents()
    assert not window.isVisible()
    assert int(window.settings.value("window/width")) == 640
    assert int(window.settings.value("window/height")) == 480


def test_menu_cbs_templates_opens_tab(window):
    menu_action(window, "CBS", "CBS templates").trigger()
    assert window.tabs.currentWidget() is window.cbs_overview
    # triggering again focuses the existing tab instead of duplicating it
    menu_action(window, "CBS", "CBS templates").trigger()
    assert window.tabs.count() == 2


def test_menu_new_project_opens_detail_panel(window):
    menu_action(window, "File", "New project").trigger()
    panel = window.overview.panel
    assert window.tabs.currentWidget() is window.overview
    assert not panel.isHidden() and panel.creating
    panel.name_input.setText("Demo")
    panel.save_button.click()
    assert [p.name for p in window.storage.list_projects()] == ["Demo"]
    assert len(tree_items(window.overview.tree)) == 1


def test_toolbar_icon_actions_per_active_tab(window):
    # project overview tab
    texts = action_texts(window)
    for label in ("Add project", "Delete", "CBS templates", "Undo", "Redo"):
        assert texts.count(label) == 1
    assert "Back" not in texts
    for action in toolbar_actions(window):
        if action.isSeparator():
            continue
        assert not action.icon().isNull()
        assert action.toolTip() == action.text()

    # project detail tab
    project = make_project(window)
    open_project_tab(window, project)
    texts = action_texts(window)
    for label in ("Add item", "Delete", "Undo", "Redo"):
        assert texts.count(label) == 1
    assert "Back" not in texts

    # CBS overview tab
    window.open_cbs_overview()
    texts = action_texts(window)
    for label in ("New", "Rename", "Open", "Delete", "Undo", "Redo"):
        assert texts.count(label) == 1

    # CBS editor tab
    template = window.storage.list_templates()[0]
    window.open_template(template)
    texts = action_texts(window)
    for label in ("Add", "Save", "Up", "Down", "In", "Out", "Delete", "Undo", "Redo"):
        assert texts.count(label) == 1
    assert "Back" not in texts


def test_two_projects_open_in_separate_tabs(window):
    p1 = make_project(window, "One")
    p2 = make_project(window, "Two")
    window.open_project(p1)
    window.open_project(p2)
    assert window.tabs.count() == 3  # overview + two project tabs
    assert window.tabs.currentWidget() is window._project_tabs[p2.id]


def test_reopening_project_focuses_existing_tab(window):
    p1 = make_project(window, "One")
    p2 = make_project(window, "Two")
    window.open_project(p1)
    window.open_project(p2)
    window.open_project(p1)
    assert window.tabs.count() == 3
    assert window.tabs.currentWidget() is window._project_tabs[p1.id]


def test_overview_tab_cannot_be_closed(window):
    project = make_project(window)
    window.open_project(project)
    window.close_tab(window.tabs.indexOf(window.overview))
    assert window.tabs.indexOf(window.overview) >= 0
    assert window.tabs.count() == 2


def test_closing_tab_unregisters_widget(window):
    project = make_project(window)
    detail = open_project_tab(window, project)
    window.close_tab(window.tabs.indexOf(detail))
    assert project.id not in window._project_tabs
    assert window.tabs.indexOf(detail) < 0
    assert window.tabs.count() == 1


def test_deleting_project_closes_its_tab(window, monkeypatch):
    monkeypatch.setattr(
        app_module.QMessageBox, "question", staticmethod(lambda *a, **k: app_module.QMessageBox.Yes)
    )
    project = make_project(window)
    window.storage.add_line_item(project.id, "a", 2, 50.0, "011")
    open_project_tab(window, project)
    window.show_overview()
    select_tree_row(window.overview.tree, 0)
    window.overview.delete_selected()
    assert window.storage.list_projects() == []
    assert project.id not in window._project_tabs
    assert window.tabs.count() == 1


def test_deleting_template_closes_its_editor_tab(window):
    window.open_cbs_overview()
    cbs = window.cbs_overview
    cbs.name_input.setText("My plan")
    cbs.new_template()
    template = [t for t in window.storage.list_templates() if t.name == "My plan"][0]
    window.open_template(template)
    assert window.tabs.count() == 3  # overview + CBS overview + editor

    cbs.refresh()
    names = [table_row(cbs.templates_table, r)[0] for r in range(cbs.templates_table.rowCount())]
    cbs.templates_table.selectRow(names.index("My plan"))
    cbs.delete_selected()
    assert template.id not in window._template_tabs
    assert window.tabs.count() == 2


def test_renamed_template_updates_tab_text(window):
    window.open_cbs_overview()
    cbs = window.cbs_overview
    cbs.name_input.setText("My plan")
    cbs.new_template()
    template = [t for t in window.storage.list_templates() if t.name == "My plan"][0]
    window.open_template(template)
    screen = window._template_tabs[template.id]
    index = window.tabs.indexOf(screen)
    assert window.tabs.tabText(index) == "My plan"

    window.storage.rename_template(template.id, "Renamed")
    screen.refresh()
    assert window.tabs.tabText(index) == "Renamed"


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


def test_detail_panel_close_hides_and_click_reopens(window):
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


def test_description_height_persists_across_restarts(tmp_path, qtbot, qapp):
    """A user-adjusted description height is saved and restored on restart."""
    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)
    win = MainWindow(str(tmp_path / "app.db"), settings=settings)
    qtbot.addWidget(win)
    make_project(win)
    select_tree_row(win.overview.tree, 0)
    win.show()
    for _ in range(3):
        qapp.processEvents()
    panel = win.overview.panel
    total = panel.splitter.height() - panel.splitter.handleWidth()
    panel.splitter.setSizes([260, total - 260])  # same effect as a user drag
    panel.splitter.splitterMoved.emit(0, 1)
    saved = int(str(settings.value("projectPanel/descriptionHeight")))
    assert abs(saved - panel.splitter.widget(0).height()) <= 2
    win.close()

    win2 = MainWindow(str(tmp_path / "app.db"), settings=settings)
    qtbot.addWidget(win2)
    select_tree_row(win2.overview.tree, 0)  # opening the panel triggers the restore
    win2.show()
    for _ in range(3):
        qapp.processEvents()
    pane = win2.overview.panel.splitter.widget(0)
    assert abs(pane.height() - saved) <= 4


def test_description_height_draggable_with_mouse(window, qapp):
    """Dragging the handle at the field's bottom edge resizes it both ways.

    Regression test: previously the form pane sat inside the splitter at its
    minimum height, so the handle could not move gradually and dragging past
    the minimum collapsed the whole form. Now the form is fixed above the
    splitter and an empty buffer pane sits below the field.
    """
    make_project(window)
    select_tree_row(window.overview.tree, 0)
    window.resize(1400, 1000)  # room for the buffer pane in both directions
    window.show()
    for _ in range(3):
        qapp.processEvents()
    panel = window.overview.panel
    splitter = panel.splitter
    field = splitter.widget(0)
    handle = splitter.handle(1)

    before = field.height()
    drag_handle(qapp, handle, 60)  # down: the field grows into the buffer
    grown = field.height()
    assert grown > before + 30
    assert panel.name_input.isVisible()  # the form is untouched by the drag

    drag_handle(qapp, handle, -60)  # up: the field shrinks again
    assert abs(field.height() - before) <= 20

    drag_handle(qapp, handle, -2000)  # extreme up: stop at the minimum
    assert 0 < field.height() < before
    assert panel.name_input.isVisible()  # nothing collapses to 0

    drag_handle(qapp, handle, 2000)  # extreme down: the buffer gives way
    assert field.height() > before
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
    assert geometry.right() >= panel.width() - 20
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


def test_panel_width_persists_across_restarts(tmp_path, qtbot, qapp):
    """A user-adjusted panel width is saved and restored on restart."""
    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)
    win = MainWindow(str(tmp_path / "app.db"), settings=settings)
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
    win.close()

    win2 = MainWindow(str(tmp_path / "app.db"), settings=settings)
    qtbot.addWidget(win2)
    select_tree_row(win2.overview.tree, 0)
    win2.show()
    for _ in range(3):
        qapp.processEvents()
    assert abs(win2.overview.panel.width() - saved) <= 8


def test_detail_has_no_input_row(window):
    project = make_project(window)
    detail = open_project_tab(window, project)
    for attribute in ("desc_input", "code_combo", "qty_input", "price_input"):
        assert not hasattr(detail, attribute)


def test_detail_add_item_via_panel(window):
    """Add item opens the panel in create mode; Save adds the line item."""
    project = make_project(window)
    detail = open_project_tab(window, project)
    assert detail.title_label.text() == "Demo"
    assert detail.total_label.text() == "Total: 0.00 CHF"

    trigger_action(window, "Add item")
    panel = detail.panel
    assert not panel.isHidden() and panel.creating
    panel.details_input.setText("a")
    panel.qty_input.setText("2")
    panel.price_input.setText("50")
    panel.save_button.click()
    assert detail.total_label.text() == "Total: 100.00 CHF"
    assert len(item_rows(detail)) == 1
    assert item_rows(detail)[0].text(2) == "a"
    assert not panel.creating  # switches to edit mode after saving

    trigger_action(window, "Add item")
    panel.details_input.setText("b")
    panel.qty_input.setText("3")
    panel.price_input.setText("10.5")
    panel.save_button.click()
    assert detail.total_label.text() == "Total: 131.50 CHF"
    assert len(item_rows(detail)) == 2


def test_detail_add_item_invalid_input_adds_nothing(window):
    """Invalid panel input shows an error, keeps the panel open, adds nothing."""
    project = make_project(window)
    detail = open_project_tab(window, project)

    detail.add_item()
    panel = detail.panel
    panel.details_input.setText("bad")
    panel.qty_input.setText("0")
    panel.price_input.setText("1")
    panel.save_button.click()
    assert window.storage.line_items_for_project(project.id) == []
    assert len(item_rows(detail)) == 0
    assert detail.total_label.text() == "Total: 0.00 CHF"
    assert "greater than zero" in panel.error_label.text()
    assert not panel.isHidden()  # the panel stays open on invalid input


def test_detail_line_items_rendered_as_tree(window):
    """Line items appear as child rows of their CBS entry in a tree widget."""
    project = make_project(window)
    detail = open_project_tab(window, project)
    window.storage.add_line_item(project.id, "a", 2, 50.0, "011")
    detail.refresh()

    tree = detail.items_tree
    assert isinstance(tree, QTreeWidget)
    assert tree.selectionBehavior() == QAbstractItemView.SelectRows
    assert tree_headers(tree) == [
        "CBS code",
        "Description",
        "Details",
        "Qty",
        "Unit price",
        "Total",
    ]
    # hierarchy 0 -> 01 -> 011 (entry) -> item row, all expanded
    rows = tree_items(tree)
    assert [row.text(0) for row in rows] == ["0", "01", "011", "011"]
    entry_row = rows[2]
    assert entry_row.text(1) == "Land acquisition"  # the CBS entry's title
    assert entry_row.text(5) == "100.00 CHF"  # aggregated subtree total
    item_row = rows[3]
    assert item_row.text(0) == "011"  # a single item keeps the plain code
    assert item_row.text(2) == "a"
    assert item_row.text(3) == "2"
    assert item_row.text(4) == "50.00 CHF"
    assert item_row.text(5) == "100.00 CHF"


def test_detail_delete_acts_on_selected_row(window):
    """Selecting a line-item row and pressing the toolbar Delete removes it."""
    project = make_project(window)
    detail = open_project_tab(window, project)
    window.storage.add_line_item(project.id, "a", 2, 50.0, "011")
    window.storage.add_line_item(project.id, "b", 3, 10.5, "011")
    detail.refresh()

    select_item_row(detail, 0)
    assert detail._selected_item_id is not None

    trigger_action(window, "Delete")
    assert len(window.storage.line_items_for_project(project.id)) == 1
    assert detail.total_label.text() == "Total: 31.50 CHF"
    assert detail._selected_item_id is None

    # Delete without a selection shows an error
    detail.delete_selected_item()
    assert "select" in detail.error_label.text()


def test_table_column_alignment(window):
    """Text columns are left-aligned, numeric columns and headers right-aligned."""
    project = make_project(window)
    window.storage.add_line_item(project.id, "a", 2, 50.0, "011")
    detail = open_project_tab(window, project)
    window.overview.refresh()

    def align_of(alignment):
        return "right" if alignment & Qt.AlignRight else "left"

    overview = window.overview.tree
    for column, expected in enumerate(
        ["left", "left", "left", "left", "left", "right"]
    ):
        assert align_of(overview.headerItem().textAlignment(column)) == expected
        assert align_of(overview.topLevelItem(0).textAlignment(column)) == expected

    tree = detail.items_tree
    for column, expected in enumerate(
        ["left", "left", "left", "right", "right", "right"]
    ):
        assert align_of(tree.headerItem().textAlignment(column)) == expected
        assert align_of(tree_items(tree)[-1].textAlignment(column)) == expected


def test_detail_selecting_row_opens_edit_panel(window):
    """Selecting a line-item row opens the panel prefilled with its values."""
    project = make_project(window)
    detail = open_project_tab(window, project)
    window.storage.add_line_item(project.id, "a", 2, 50.0, "011")
    detail.refresh()

    select_item_row(detail, 0)
    panel = detail.panel
    assert not panel.isHidden() and not panel.creating
    assert panel.item_id is not None
    assert panel.details_input.text() == "a"  # prefilled with the item's values
    assert panel.qty_input.text() == "2"
    assert panel.selected_code() == "011"

    panel.details_input.setText("edited")
    panel.qty_input.setText("1")
    panel.price_input.setText("99")
    panel.save_button.click()

    items = window.storage.line_items_for_project(project.id)
    assert len(items) == 1
    assert items[0].description == "edited"
    assert items[0].quantity == 1
    assert items[0].unit_price == 99.0
    assert detail.total_label.text() == "Total: 99.00 CHF"
    assert item_rows(detail)[0].text(2) == "edited"


def test_detail_panel_close_hides_and_click_reopens(window):
    """Close hides the panel; clicking the row again reopens it."""
    project = make_project(window)
    detail = open_project_tab(window, project)
    window.storage.add_line_item(project.id, "a", 2, 50.0, "011")
    detail.refresh()

    select_item_row(detail, 0)
    panel = detail.panel
    assert not panel.isHidden()
    panel.close_button.click()
    assert panel.isHidden()
    detail.items_tree.itemClicked.emit(item_rows(detail)[0], 0)
    assert not panel.isHidden()


def test_detail_panel_delete_removes_item(window):
    """Delete in the panel removes the line item and hides the panel."""
    project = make_project(window)
    detail = open_project_tab(window, project)
    window.storage.add_line_item(project.id, "a", 2, 50.0, "011")
    detail.refresh()

    select_item_row(detail, 0)
    panel = detail.panel
    panel.delete_button.click()
    assert window.storage.line_items_for_project(project.id) == []
    assert panel.isHidden()
    assert detail.total_label.text() == "Total: 0.00 CHF"


def test_detail_panel_allows_empty_details(window):
    """The Details field is optional; saving without it succeeds."""
    project = make_project(window)
    detail = open_project_tab(window, project)

    detail.add_item()
    panel = detail.panel
    panel.qty_input.setText("2")
    panel.price_input.setText("50")
    panel.save_button.click()
    items = window.storage.line_items_for_project(project.id)
    assert len(items) == 1
    assert items[0].description == ""
    assert panel.error_label.text() == ""


def test_tables_stretch_to_full_width(window, qapp):
    """Every table fills the available width once its tab has been active."""
    project = make_project(window)
    detail = open_project_tab(window, project)
    window.open_cbs_overview()
    window.show()
    for screen, table in (
        (window.overview, window.overview.tree),
        (detail, detail.items_tree),
        (window.cbs_overview, window.cbs_overview.templates_table),
    ):
        window.tabs.setCurrentWidget(screen)
        for _ in range(3):
            qapp.processEvents()
        header = (
            table.header()
            if isinstance(table, QTreeWidget)
            else table.horizontalHeader()
        )
        for column in range(table.columnCount()):
            assert header.sectionResizeMode(column) == QHeaderView.Interactive
        total = sum(header.sectionSize(c) for c in range(table.columnCount()))
        # both trees reserve a strip for their gear button
        strip = COLUMNS_BUTTON_STRIP if isinstance(table, QTreeWidget) else 0
        assert abs(total - (header.width() - strip)) <= 2


def test_screens_handle_missing_project(tmp_path, qapp, qtbot):
    """Views no-op gracefully when no project is selected."""
    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)
    win = MainWindow(str(tmp_path / "bare.db"), settings=settings)
    qtbot.addWidget(win)
    detail = ProjectDetailScreen(win)
    detail.refresh()
    detail.add_item()
    assert detail.project is None
    assert win.storage.list_projects() == []


def test_default_database_path_and_run_not_called():
    """The default path lives in the per-user data dir; run() is only called explicitly."""
    app = PinkeApp()
    assert app.db_path.endswith(DB_FILENAME)
    assert os.path.basename(app.db_path) == DB_FILENAME
    assert app.window is None


def test_close_closes_storage(window, qapp):
    """Closing the window closes its storage connection."""
    from sqlalchemy.exc import ResourceClosedError

    storage = window.storage
    window.close()
    with pytest.raises(ResourceClosedError):
        storage.list_projects()


def test_cbs_manager_flow(window):
    window.open_cbs_overview()
    assert window.tabs.currentWidget() is window.cbs_overview
    cbs = window.cbs_overview
    assert any(t.is_builtin for t in window.storage.list_templates())

    # each action appears exactly once in the overview toolbar
    for text in ("New", "Rename", "Open", "Delete"):
        assert action_texts(window).count(text) == 1

    # actions without a selection show an error
    cbs.rename_selected()
    assert "select" in cbs.error_label.text()

    cbs.name_input.setText("My plan")
    cbs.new_template()
    assert "My plan" in [t.name for t in window.storage.list_templates()]
    assert cbs._selected_id is not None  # the new template is selected

    cbs.name_input.setText("")
    cbs.new_template()
    assert "empty" in cbs.error_label.text()


def test_cbs_manager_table_select_rename_delete(window):
    window.open_cbs_overview()
    cbs = window.cbs_overview
    builtin = [t for t in window.storage.list_templates() if t.is_builtin][0]

    # the overview is a QTableWidget with header row and columns Template / Kind
    table = cbs.templates_table
    assert table_headers(table) == ["Template", "Kind"]
    names = [table_row(table, r)[0] for r in range(table.rowCount())]
    assert builtin.name + " (built-in)" in names
    row = table_row(table, names.index(builtin.name + " (built-in)"))
    assert row[1] == "built-in"

    # create a user template, then select its row by clicking it
    cbs.name_input.setText("My plan")
    cbs.new_template()
    cbs.refresh()
    names = [table_row(table, r)[0] for r in range(table.rowCount())]
    table.selectRow(names.index("My plan"))
    assert cbs._selected_id is not None
    assert cbs.name_input.text() == "My plan"

    # rename the selected template via the overview's name input + Rename
    cbs.name_input.setText("Renamed")
    cbs.rename_selected()
    assert "Renamed" in [t.name for t in window.storage.list_templates()]

    # built-in template cannot be deleted
    cbs.refresh()
    names = [table_row(table, r)[0] for r in range(table.rowCount())]
    table.selectRow(names.index(builtin.name + " (built-in)"))
    cbs.delete_selected()
    assert "cannot be deleted" in cbs.error_label.text()
    assert window.storage.get_template(builtin.id) is not None

    # delete the selected user template
    cbs.refresh()
    names = [table_row(table, r)[0] for r in range(table.rowCount())]
    table.selectRow(names.index("Renamed"))
    cbs.delete_selected()
    assert "Renamed" not in [t.name for t in window.storage.list_templates()]
    assert cbs._selected_id is None

    # Open without a selection shows an error
    cbs.open_selected()
    assert "select" in cbs.error_label.text()


def test_cbs_overview_double_click_opens_editor_tab(window):
    window.open_cbs_overview()
    cbs = window.cbs_overview
    builtin = [t for t in window.storage.list_templates() if t.is_builtin][0]
    names = [table_row(cbs.templates_table, r)[0] for r in range(cbs.templates_table.rowCount())]
    row = names.index(builtin.name + " (built-in)")

    cbs.templates_table.cellDoubleClicked.emit(row, 0)
    assert window.tabs.currentWidget() is window._template_tabs[builtin.id]

    # double-clicking again focuses the existing editor tab
    window.show_overview()
    cbs.templates_table.cellDoubleClicked.emit(row, 0)
    assert window.tabs.count() == 3  # overview + CBS overview + one editor tab
    assert window.tabs.currentWidget() is window._template_tabs[builtin.id]


def test_cbs_entries_screen_add_and_reject_duplicate(window):
    builtin = window.storage.list_templates()[0]
    window.open_template(builtin)
    screen = window._template_tabs[builtin.id]
    assert screen.title_label.text() == builtin.name

    screen.code_input.setText("X1")
    screen.desc_input.setText("Excavation")
    screen.add_entry()
    assert "X1" in [e.code for e in window.storage.entries_for_template(builtin.id)]

    screen.code_input.setText("X1")
    screen.add_entry()
    assert "already exists" in screen.error_label.text()


def test_cbs_entries_table_structure_and_indent(window):
    """Entries render as a Code/Description table; depth shows as code-cell indent."""
    builtin = window.storage.list_templates()[0]
    window.open_template(builtin)
    screen = window._template_tabs[builtin.id]

    # the parent picker offers "top level" plus every entry of the template
    values = [screen.parent_combo.itemText(i) for i in range(screen.parent_combo.count())]
    assert values[0] == TOP_LEVEL_LABEL
    assert "2 — Building" in values
    assert screen.selected_parent_id() is None

    # add a child entry under chapter 2 via the picker
    index = values.index("2 — Building")
    screen.parent_combo.setCurrentIndex(index)
    parent_id = screen.selected_parent_id()
    screen.code_input.setText("2X")
    screen.desc_input.setText("Custom child")
    screen.add_entry()
    entries = {e.code: e for e in window.storage.entries_for_template(builtin.id)}
    assert entries["2X"].parent_id == parent_id == entries["2"].id

    table = screen.entries_table
    assert table_headers(table) == ["Code", "Description"]
    codes = [table_row(table, r)[0] for r in range(table.rowCount())]
    assert "2" in codes  # top level at the left edge
    row_index = next(i for i, c in enumerate(codes) if c.endswith("2X"))
    row = table_row(table, row_index)
    assert row[1] == "Custom child"
    assert row[0] == INDENT + "2X"  # depth 1 -> indented code cell


def test_cbs_entries_screen_selection_editor(window):
    """Select an entry row; the toolbar buttons act on the selection."""
    template = window.storage.create_template("Editor")
    window.open_template(template)
    screen = window._template_tabs[template.id]

    # each action appears exactly once in the toolbar
    for text in ("Add", "Save", "Up", "Down", "In", "Out", "Delete"):
        assert action_texts(window).count(text) == 1

    # insert two entries via the detail form
    screen.code_input.setText("A")
    screen.desc_input.setText("Alpha")
    screen.add_entry()
    screen.code_input.setText("B")
    screen.desc_input.setText("Beta")
    screen.add_entry()
    assert [e.code for e in window.storage.entries_for_template(template.id)] == ["A", "B"]

    # selecting a row shows its details in the form below the list
    codes = [table_row(screen.entries_table, r)[0] for r in range(screen.entries_table.rowCount())]
    screen.entries_table.selectRow(codes.index("B"))
    assert screen._selected_id is not None
    assert screen.code_input.text() == "B"
    assert screen.desc_input.text() == "Beta"

    # Save applies the form to the selected entry
    screen.desc_input.setText("Beta v2")
    trigger_action(window, "Save")
    entries = {e.code: e for e in window.storage.entries_for_template(template.id)}
    assert entries["B"].description == "Beta v2"

    # Up/Down reorder the selection
    trigger_action(window, "Up")
    assert [e.code for e in window.storage.entries_for_template(template.id)] == ["B", "A"]
    trigger_action(window, "Down")
    assert [e.code for e in window.storage.entries_for_template(template.id)] == ["A", "B"]

    # In indents the selection under the previous sibling, Out reverses it
    trigger_action(window, "In")
    entries = {e.code: e for e in window.storage.entries_for_template(template.id)}
    assert entries["B"].parent_id == entries["A"].id
    trigger_action(window, "Out")
    entries = {e.code: e for e in window.storage.entries_for_template(template.id)}
    assert entries["B"].parent_id is None
    assert [e.code for e in window.storage.entries_for_template(template.id)] == ["A", "B"]

    # Delete removes the selection and clears the form
    trigger_action(window, "Delete")
    assert [e.code for e in window.storage.entries_for_template(template.id)] == ["A"]
    assert screen._selected_id is None
    assert screen.code_input.text() == ""

    # Save without a selection shows an error
    screen.save_entry()
    assert "select" in screen.error_label.text()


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


def test_detail_tree_numbers_duplicate_codes(window):
    """Items sharing a code are numbered; selection/edit/delete follow rows."""
    project = make_project(window)
    detail = open_project_tab(window, project)
    window.storage.add_line_item(project.id, "ten", 10, 1.0, "011")
    window.storage.add_line_item(project.id, "two", 2, 1.0, "011")
    detail.refresh()

    # both items sit under entry 011, numbered in storage order
    rows = item_rows(detail)
    assert [row.text(0) for row in rows] == ["011.1", "011.2"]
    assert [row.text(2) for row in rows] == ["ten", "two"]

    items = window.storage.line_items_for_project(project.id)  # insertion order
    select_item_row(detail, 0)
    assert detail._selected_item_id == items[0].id

    # the panel edits the item of the selected row
    panel = detail.panel
    assert panel.details_input.text() == "ten"
    panel.details_input.setText("TEN")
    panel.save_button.click()
    descriptions = {
        i.description for i in window.storage.line_items_for_project(project.id)
    }
    assert descriptions == {"TEN", "two"}

    # toolbar Delete removes the selected row's item
    select_item_row(detail, 0)
    trigger_action(window, "Delete")
    remaining = [
        i.description for i in window.storage.line_items_for_project(project.id)
    ]
    assert remaining == ["two"]
    # one item left: the plain code returns
    assert [row.text(0) for row in item_rows(detail)] == ["011"]


def test_detail_tree_aggregates_higher_levels(window):
    """Entry rows aggregate their subtree; the aggregation survives refreshes."""
    project = make_project(window)
    detail = open_project_tab(window, project)
    window.storage.add_line_item(project.id, "a", 2, 50.0, "011")  # under 01
    window.storage.add_line_item(project.id, "b", 1, 10.0, "012")  # under 01
    detail.refresh()

    rows = tree_items(detail.items_tree)
    by_code = {}
    for row in rows:
        kind, key = row.data(0, Qt.ItemDataRole.UserRole)
        by_code.setdefault(key, row)
    # both leaves sit under 01, whose parent 0 aggregates everything
    assert by_code["01"].text(5) == "110.00 CHF"  # 100.00 + 10.00
    assert by_code["0"].text(5) == "110.00 CHF"
    assert by_code["011"].text(5) == "100.00 CHF"
    assert by_code["012"].text(5) == "10.00 CHF"
    # entry rows carry no Details/Qty/Unit price
    assert by_code["01"].text(2) == ""
    assert by_code["01"].text(3) == ""
    assert by_code["01"].text(4) == ""

    window.storage.add_line_item(project.id, "c", 1, 1.0, "012")
    detail.refresh()
    rows = tree_items(detail.items_tree)
    by_code = {
        row.data(0, Qt.ItemDataRole.UserRole)[1]: row
        for row in rows
        if row.data(0, Qt.ItemDataRole.UserRole)[0] == "entry"
    }
    assert by_code["01"].text(5) == "111.00 CHF"  # aggregation updated
    assert by_code["012"].text(5) == "11.00 CHF"
    # the two items on 012 are numbered
    item_rows_012 = [
        row
        for row in rows
        if row.data(0, Qt.ItemDataRole.UserRole)[0] == "item"
        and row.text(0).startswith("012")
    ]
    assert [row.text(0) for row in item_rows_012] == ["012.1", "012.2"]


def test_detail_tree_expand_collapse_toolbar(window):
    """The toolbar expands and collapses all entry nodes; state survives refresh."""
    project = make_project(window)
    detail = open_project_tab(window, project)
    window.storage.add_line_item(project.id, "a", 2, 50.0, "011")
    detail.refresh()
    tree = detail.items_tree
    assert len(tree_items(tree)) == 4  # 0, 01, 011, item row

    trigger_action(window, "Collapse all")
    assert not tree.topLevelItem(0).isExpanded()
    assert len(tree_items(tree)) == 1  # only the top-level entry is visible

    detail.refresh()  # the collapsed state survives a rebuild
    assert len(tree_items(detail.items_tree)) == 1

    trigger_action(window, "Expand all")
    assert tree.topLevelItem(0).isExpanded()
    assert len(tree_items(tree)) == 4


def test_detail_tree_marks_legacy_higher_level_codes(window):
    """Stored items with a higher-level code are shown marked as legacy."""
    from pinke.storage import LineItemRow

    project = make_project(window)
    detail = open_project_tab(window, project)
    item = window.storage.add_line_item(project.id, "a", 2, 50.0, "011")
    # simulate legacy data by reassigning directly in the database
    row = window.storage._session.get(LineItemRow, item.id)
    row.cbs_code = "01"  # an entry with children
    window.storage._session.commit()
    detail.refresh()

    item_row = item_rows(detail)[0]
    assert item_row.parent().text(0) == "01"  # shown at the higher-level entry
    assert not item_row.icon(0).isNull()  # warning icon
    assert item_row.toolTip(0) == "CBS code is not a lowest-level entry"


def test_detail_panel_legacy_code_must_be_reassigned(window):
    """A legacy item keeps its higher-level code until reassigned to a leaf."""
    from pinke.storage import LineItemRow

    project = make_project(window)
    detail = open_project_tab(window, project)
    item = window.storage.add_line_item(project.id, "a", 2, 50.0, "011")
    row = window.storage._session.get(LineItemRow, item.id)
    row.cbs_code = "01"
    window.storage._session.commit()
    detail.refresh()

    select_item_row(detail, 0)
    panel = detail.panel
    assert panel.selected_code() == "01"  # the legacy code stays selected
    panel.save_button.click()  # unchanged: rejected by the leaf rule
    assert "lowest-level" in panel.error_label.text()
    assert window.storage.line_items_for_project(project.id)[0].cbs_code == "01"

    panel.code_combo.setCurrentIndex(panel.code_combo.findData("011"))
    panel.save_button.click()
    assert window.storage.line_items_for_project(project.id)[0].cbs_code == "011"
    assert panel.error_label.text() == ""


def test_detail_panel_code_picker_offers_only_lowest_level_entries(window):
    """The panel's CBS code combo lists only childless template entries."""
    from pinke.cbs import leaf_entry_codes

    project = make_project(window)
    detail = open_project_tab(window, project)
    detail.add_item()
    panel = detail.panel
    codes = [
        panel.code_combo.itemData(index)
        for index in range(panel.code_combo.count())
    ]
    template = window.storage.get_template(project.cbs_template_id)
    entries = window.storage.entries_for_template(template.id)
    assert set(codes) == leaf_entry_codes(entries)
    assert "2" not in codes and "01" not in codes  # higher levels excluded


def test_detail_panel_code_picker_retranslates_on_language_switch(window):
    """The combo's entry labels follow a language switch while the panel is open."""
    project = make_project(window)
    detail = open_project_tab(window, project)
    window.storage.add_line_item(project.id, "a", 2, 50.0, "011")
    detail.refresh()
    select_item_row(detail, 0)
    panel = detail.panel
    texts = [panel.code_combo.itemText(i) for i in range(panel.code_combo.count())]
    assert any("Land acquisition" in text for text in texts)

    set_language(GERMAN)
    try:
        detail.retranslate()
        texts = [
            panel.code_combo.itemText(i) for i in range(panel.code_combo.count())
        ]
        assert any("Grundstückserwerb" in text for text in texts)
        assert panel.selected_code() == "011"  # the selection is kept
    finally:
        set_language("en")


def test_cbs_templates_sort_and_selection(window):
    """The template table sorts by header click; selection follows the sort."""
    window.open_cbs_overview()
    cbs = window.cbs_overview
    cbs.name_input.setText("My plan")
    cbs.new_template()
    table = cbs.templates_table
    header = table.horizontalHeader()

    header.sectionClicked.emit(1)  # Kind ascending: built-in before user
    kinds = [table_row(table, r)[1] for r in range(table.rowCount())]
    assert kinds == sorted(kinds)
    assert header.isSortIndicatorShown()

    names = [table_row(table, r)[0] for r in range(table.rowCount())]
    table.selectRow(names.index("My plan"))
    assert cbs.name_input.text() == "My plan"
    assert cbs._selected_id is not None


def test_cbs_entry_table_is_not_sortable(window):
    """The entry table keeps tree order; its header is not clickable."""
    builtin = window.storage.list_templates()[0]
    window.open_template(builtin)
    screen = window._template_tabs[builtin.id]
    table = screen.entries_table
    header = table.horizontalHeader()
    assert not header.sectionsClickable()

    before = [table_row(table, r)[0] for r in range(table.rowCount())]
    header.sectionClicked.emit(0)
    after = [table_row(table, r)[0] for r in range(table.rowCount())]
    assert after == before
    assert not header.isSortIndicatorShown()


def make_settings(tmp_path):
    """A temporary QSettings INI file for window-state tests."""
    return QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)


def test_first_start_uses_larger_default_size(tmp_path, qapp, qtbot):
    win = MainWindow(str(tmp_path / "a.db"), settings=make_settings(tmp_path))
    qtbot.addWidget(win)
    assert win.width() == DEFAULT_WINDOW_WIDTH
    assert win.height() == DEFAULT_WINDOW_HEIGHT


def test_window_size_is_restored(tmp_path, qapp, qtbot):
    settings = make_settings(tmp_path)
    win = MainWindow(str(tmp_path / "a.db"), settings=settings)
    qtbot.addWidget(win)
    available = win.screen().availableGeometry()
    width = max(200, available.width() // 2)
    height = max(200, available.height() // 2)
    win.resize(width, height)
    win.close()

    win2 = MainWindow(str(tmp_path / "a.db"), settings=settings)
    qtbot.addWidget(win2)
    assert win2.width() == width
    assert win2.height() == height


def test_maximized_state_is_restored(tmp_path, qapp, qtbot):
    settings = make_settings(tmp_path)
    win = MainWindow(str(tmp_path / "a.db"), settings=settings)
    qtbot.addWidget(win)
    win.showMaximized()
    assert win.isMaximized()
    win.close()

    win2 = MainWindow(str(tmp_path / "a.db"), settings=settings)
    qtbot.addWidget(win2)
    assert win2.isMaximized()


def make_window(tmp_path, qtbot, preference=None):
    """A MainWindow on fresh temp files, optionally with a saved language preference."""
    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)
    if preference is not None:
        settings.setValue(LANGUAGE_SETTING_KEY, preference)
    win = MainWindow(str(tmp_path / "app.db"), settings=settings)
    qtbot.addWidget(win)
    return win


def test_german_ui_labels(tmp_path, qapp, qtbot):
    """With German saved, menus, tabs, tables, and toolbar speak German."""
    win = make_window(tmp_path, qtbot, preference="de")

    assert win.overview.title_label.text() == "Projekte"
    assert win.overview.empty_label.text() == "Noch keine Projekte vorhanden"
    assert tree_headers(win.overview.tree) == [
        "Name",
        "CBS",
        "Auftraggeber",
        "Projektleiter",
        "Ort",
        "Gesamt",
    ]
    menus = {a.menu().title() for a in win.menuBar().actions()}
    assert menus == {"Datei", "CBS", "Hilfe"}
    assert menu_action(win, "File", "Neues Projekt") is not None
    assert menu_action(win, "File", "Einstellungen…") is not None
    assert menu_action(win, "File", "Beenden") is not None
    assert menu_action(win, "Help", "Über") is not None
    assert action_texts(win) == [
        "Projekt hinzufügen",
        "Neuer Ordner",
        "Löschen",
        "Kopieren",
        "Ausschneiden",
        "Einfügen",
        "Duplizieren",
        "Alle aufklappen",
        "Alle zuklappen",
        "CBS-Vorlagen",
        "",
        "Rückgängig",
        "Wiederholen",
    ]
    assert win.tabs.tabText(0) == "Projekte"

    project = make_project(win, "Demo")
    detail = open_project_tab(win, project)
    assert tree_headers(detail.items_tree) == [
        "CBS-Code",
        "Beschreibung",
        "Details",
        "Menge",
        "Einzelpreis",
        "Gesamt",
    ]
    assert detail.total_label.text() == "Gesamt: 0,00 CHF"  # German decimal comma
    assert action_texts(win) == [
        "Position hinzufügen",
        "Löschen",
        "Alle aufklappen",
        "Alle zuklappen",
        "",
        "Rückgängig",
        "Wiederholen",
    ]

    win.open_cbs_overview()
    assert table_headers(win.cbs_overview.templates_table) == ["Vorlage", "Art"]
    template = win.storage.list_templates()[0]
    win.open_template(template)
    screen = win._template_tabs[template.id]
    assert table_headers(screen.entries_table) == ["Code", "Beschreibung"]


def test_preferences_menu_entry_switches_language_immediately(window, monkeypatch):
    """Preferences… in the File menu applies a new language without restart."""
    assert window.overview.title_label.text() == "Projects"

    def fill(dialog):
        dialog.language_combo.setCurrentIndex(dialog.language_combo.findData("de"))

    fake_dialog_exec(monkeypatch, PreferencesDialog, fill)
    menu_action(window, "File", "Preferences…").trigger()

    assert window.settings.value(LANGUAGE_SETTING_KEY) == "de"
    assert window.overview.title_label.text() == "Projekte"
    assert tree_headers(window.overview.tree) == [
        "Name",
        "CBS",
        "Auftraggeber",
        "Projektleiter",
        "Ort",
        "Gesamt",
    ]
    assert menu_action(window, "File", "Neues Projekt") is not None
    assert action_texts(window) == [
        "Projekt hinzufügen",
        "Neuer Ordner",
        "Löschen",
        "Kopieren",
        "Ausschneiden",
        "Einfügen",
        "Duplizieren",
        "Alle aufklappen",
        "Alle zuklappen",
        "CBS-Vorlagen",
        "",
        "Rückgängig",
        "Wiederholen",
    ]


def test_language_switch_retranslates_open_tabs(window, monkeypatch):
    """Changing the language retranslates every open tab without a restart."""
    project = make_project(window, "Demo")
    detail = open_project_tab(window, project)
    window.open_cbs_overview()
    template = window.storage.list_templates()[0]
    window.open_template(template)
    screen = window._template_tabs[template.id]
    assert tree_headers(detail.items_tree)[0] == "CBS code"

    def fill(dialog):
        dialog.language_combo.setCurrentIndex(dialog.language_combo.findData("de"))

    fake_dialog_exec(monkeypatch, PreferencesDialog, fill)
    menu_action(window, "File", "Preferences…").trigger()

    assert tree_headers(detail.items_tree)[0] == "CBS-Code"
    assert detail.total_label.text() == "Gesamt: 0,00 CHF"  # German decimal comma
    assert table_headers(window.cbs_overview.templates_table) == ["Vorlage", "Art"]
    assert table_headers(screen.entries_table) == ["Code", "Beschreibung"]
    assert window.tabs.tabText(window.tabs.indexOf(window.cbs_overview)) == "CBS-Vorlagen"
    # user data keeps its original text
    assert detail.title_label.text() == "Demo"


def test_saved_german_preference_yields_german_ui_on_construction(tmp_path, qapp, qtbot):
    """A saved "de" preference wins over the system locale at startup."""
    win = make_window(tmp_path, qtbot, preference="de")
    assert win.overview.title_label.text() == "Projekte"


def test_system_preference_follows_system_locale(tmp_path, qapp, qtbot, monkeypatch):
    """The "system" preference resolves via the (stubbed) system locale."""

    class FakeLocale:
        def __init__(self, name):
            self._name = name

        def name(self):
            return self._name

    class FakeQLocale:
        locale_name = "de_CH"

        @staticmethod
        def system():
            return FakeLocale(FakeQLocale.locale_name)

    monkeypatch.setattr(app_module, "QLocale", FakeQLocale)
    win = make_window(tmp_path, qtbot, preference="system")
    assert win.overview.title_label.text() == "Projekte"

    FakeQLocale.locale_name = "fr_FR"  # no French catalog: English fallback
    win2 = make_window(tmp_path, qtbot, preference="system")
    assert win2.overview.title_label.text() == "Projects"


def test_builtin_titles_follow_language_user_data_does_not(window, monkeypatch):
    """Built-in BKP titles display in the active language; user data stays."""
    builtin = [t for t in window.storage.list_templates() if t.is_builtin][0]
    window.open_template(builtin)
    screen = window._template_tabs[builtin.id]

    # English active: the built-in entries show their English titles
    values = [screen.parent_combo.itemText(i) for i in range(screen.parent_combo.count())]
    assert "2 — Building" in values
    rows = {
        table_row(screen.entries_table, r)[0].strip(): table_row(screen.entries_table, r)
        for r in range(screen.entries_table.rowCount())
    }
    assert rows["2"][1] == "Building"

    # switch to German via the Preferences menu entry
    def fill(dialog):
        dialog.language_combo.setCurrentIndex(dialog.language_combo.findData("de"))

    fake_dialog_exec(monkeypatch, PreferencesDialog, fill)
    menu_action(window, "File", "Preferences…").trigger()

    values = [screen.parent_combo.itemText(i) for i in range(screen.parent_combo.count())]
    assert "2 — Gebäude" in values
    rows = {
        table_row(screen.entries_table, r)[0].strip(): table_row(screen.entries_table, r)
        for r in range(screen.entries_table.rowCount())
    }
    assert rows["2"][1] == "Gebäude"

    # a user template keeps its own texts in both languages
    user = window.storage.create_template("Mine")
    window.storage.add_entry(user.id, "A", "Alpha")
    window.open_template(user)
    uscreen = window._template_tabs[user.id]
    values = [uscreen.parent_combo.itemText(i) for i in range(uscreen.parent_combo.count())]
    assert "A — Alpha" in values


def language_menu_action(win, value):
    """The status bar language menu action for a preference value."""
    return win._language_actions[value]


def test_status_bar_shows_active_language_code(window):
    """The status bar indicator shows the resolved language as a code."""
    assert window.language_button.text() == "EN"
    assert window.language_button.toolTip() == "Language"
    # the menu offers the same choices as the Preferences dialog
    values = [a.data() for a in window.language_menu.actions()]
    assert values == ["system", "en", "de"]
    labels = [a.text() for a in window.language_menu.actions()]
    assert labels == ["System language", "English", "Deutsch"]
    # the saved preference (default: system) is checked
    assert language_menu_action(window, "system").isChecked()
    assert not language_menu_action(window, "de").isChecked()


def test_status_bar_indicator_with_saved_german_preference(tmp_path, qapp, qtbot):
    """A saved "de" preference shows "DE" on construction."""
    win = make_window(tmp_path, qtbot, preference="de")
    assert win.language_button.text() == "DE"
    assert language_menu_action(win, "de").isChecked()


def test_status_bar_menu_switches_language_and_persists(window):
    """Picking a language in the indicator menu applies and saves it at once."""
    language_menu_action(window, "de").trigger()
    assert window.settings.value(LANGUAGE_SETTING_KEY) == "de"
    assert window.overview.title_label.text() == "Projekte"
    assert window.language_button.text() == "DE"
    assert language_menu_action(window, "de").isChecked()
    assert not language_menu_action(window, "system").isChecked()
    # menu labels follow the new active language
    assert language_menu_action(window, "system").text() == "Systemsprache"
    assert window.language_button.toolTip() == "Sprache"

    # the preference survives a relaunch
    win2 = MainWindow(str(window.storage.path), settings=window.settings)
    assert win2.language_button.text() == "DE"
    assert win2.overview.title_label.text() == "Projekte"
    win2.close()


def test_status_bar_menu_system_choice_resolves_locale(window, monkeypatch):
    """Picking "System language" saves "system" and resolves the stubbed locale."""

    class FakeLocale:
        def name(self):
            return "de_CH"

    class FakeQLocale:
        @staticmethod
        def system():
            return FakeLocale()

    monkeypatch.setattr(app_module, "QLocale", FakeQLocale)
    language_menu_action(window, "system").trigger()
    assert window.settings.value(LANGUAGE_SETTING_KEY) == "system"
    assert window.language_button.text() == "DE"
    assert window.overview.title_label.text() == "Projekte"


def test_status_bar_indicator_follows_preferences_dialog(window, monkeypatch):
    """A language change via the Preferences dialog updates the indicator."""

    def fill(dialog):
        dialog.language_combo.setCurrentIndex(dialog.language_combo.findData("de"))

    fake_dialog_exec(monkeypatch, PreferencesDialog, fill)
    menu_action(window, "File", "Preferences…").trigger()
    assert window.language_button.text() == "DE"
    assert language_menu_action(window, "de").isChecked()


def click_language_menu_action(qtbot, win, value):
    """Open the language menu with a real click and click the given action."""
    qtbot.mouseClick(win.language_button, Qt.LeftButton)
    menu = win.language_menu
    assert menu.isVisible()
    rect = menu.actionGeometry(win._language_actions[value])
    qtbot.mouseClick(menu, Qt.LeftButton, pos=rect.center())
    QApplication.instance().processEvents()


def checked_language_values(win):
    """The preference values of all currently checked language actions."""
    return [v for v, a in win._language_actions.items() if a.isChecked()]


def test_language_menu_marks_exactly_one_choice(window, qtbot):
    """Picking choices via real mouse clicks always marks exactly one."""
    window.show()
    assert checked_language_values(window) == ["system"]

    click_language_menu_action(qtbot, window, "de")
    assert checked_language_values(window) == ["de"]
    assert window.settings.value(LANGUAGE_SETTING_KEY) == "de"

    click_language_menu_action(qtbot, window, "en")
    assert checked_language_values(window) == ["en"]
    assert window.settings.value(LANGUAGE_SETTING_KEY) == "en"

    click_language_menu_action(qtbot, window, "system")
    assert checked_language_values(window) == ["system"]
    assert window.settings.value(LANGUAGE_SETTING_KEY) == "system"


def test_language_menu_clicking_selected_choice_keeps_it(window, qtbot):
    """Clicking the already-selected choice does not unmark it."""
    window.show()
    click_language_menu_action(qtbot, window, "de")
    assert checked_language_values(window) == ["de"]

    click_language_menu_action(qtbot, window, "de")
    assert checked_language_values(window) == ["de"]
    assert window.settings.value(LANGUAGE_SETTING_KEY) == "de"
    assert window.overview.title_label.text() == "Projekte"


def test_undo_redo_actions_disabled_without_steps(window):
    """With an empty history both actions are disabled."""
    assert not window.action_undo.isEnabled()
    assert not window.action_redo.isEnabled()


def test_undo_button_reverts_change_and_redo_reapplies(window):
    """The toolbar buttons undo and redo a data change, refreshing views."""
    make_project(window, "Demo")
    assert window.action_undo.isEnabled()
    assert len(tree_items(window.overview.tree)) == 1

    window.action_undo.trigger()
    assert window.storage.list_projects() == []
    assert len(tree_items(window.overview.tree)) == 0
    assert not window.action_undo.isEnabled()
    assert window.action_redo.isEnabled()

    window.action_redo.trigger()
    assert [p.name for p in window.storage.list_projects()] == ["Demo"]
    assert len(tree_items(window.overview.tree)) == 1
    assert window.action_undo.isEnabled()
    assert not window.action_redo.isEnabled()


def test_undo_redo_shortcuts_are_standard(window):
    """Ctrl+Z undoes; Ctrl+Shift+Z and Ctrl+Y redo."""
    assert window.action_undo.shortcut().toString() == "Ctrl+Z"
    redo = [s.toString() for s in window.action_redo.shortcuts()]
    assert "Ctrl+Shift+Z" in redo
    assert "Ctrl+Y" in redo


def test_undo_refreshes_open_project_tab(window):
    """Undoing an item addition updates the open detail tab and its total."""
    project = make_project(window, "Demo")
    detail = open_project_tab(window, project)
    window.storage.add_line_item(project.id, "a", 2, 50.0, "011")
    detail.refresh()
    assert len(item_rows(detail)) == 1

    window.undo()
    assert len(item_rows(detail)) == 0
    assert detail.total_label.text() == "Total: 0.00 CHF"


def test_redo_closes_tabs_of_newly_deleted_projects(window):
    """After undo/redo, tabs whose project no longer exists are closed."""
    project = make_project(window, "Demo")
    open_project_tab(window, project)
    window.storage.delete_project(project.id)  # recorded; tab still open

    window.undo()  # project restored: the tab stays and refreshes
    assert project.id in window._project_tabs
    assert window.storage.get_project(project.id) is not None

    window.redo()  # project deleted again: the stale tab closes
    assert project.id not in window._project_tabs
    assert window.storage.get_project(project.id) is None


def test_new_change_clears_redo_history(window):
    """A new change after an undo makes redo unavailable."""
    make_project(window, "One")
    window.undo()
    assert window.action_redo.isEnabled()
    make_project(window, "Two")
    assert not window.action_redo.isEnabled()


def test_preferences_limit_trims_undo_history(window, monkeypatch):
    """Lowering the step limit in Preferences discards the oldest steps."""
    make_project(window, "One")
    make_project(window, "Two")
    make_project(window, "Three")

    def fill(dialog):
        dialog.undo_steps_spin.setValue(1)

    fake_dialog_exec(monkeypatch, PreferencesDialog, fill)
    menu_action(window, "File", "Preferences…").trigger()

    assert window.undo_stack.max_steps == 1
    assert int(window.settings.value(UNDO_STEPS_SETTING_KEY)) == 1
    window.undo()  # only the most recent step survives
    assert [p.name for p in window.storage.list_projects()] == ["One", "Two"]
    assert not window.action_undo.isEnabled()


def test_zero_limit_disables_undo_history(window, monkeypatch):
    """A limit of 0 records no steps at all."""

    def fill(dialog):
        dialog.undo_steps_spin.setValue(0)

    fake_dialog_exec(monkeypatch, PreferencesDialog, fill)
    menu_action(window, "File", "Preferences…").trigger()

    make_project(window, "Demo")
    assert not window.action_undo.isEnabled()
    window.undo()  # no-op without steps
    assert [p.name for p in window.storage.list_projects()] == ["Demo"]


def test_undo_step_limit_persists_across_restarts(tmp_path, qtbot):
    """A saved limit is applied when a new window opens."""
    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)
    settings.setValue(UNDO_STEPS_SETTING_KEY, 7)
    win = MainWindow(str(tmp_path / "app.db"), settings=settings)
    qtbot.addWidget(win)
    assert win.undo_stack.max_steps == 7


def test_undo_redo_buttons_use_distinct_symbol_icons(window):
    """The Undo/Redo buttons carry non-null, distinct curved-arrow icons."""
    assert not window.action_undo.icon().isNull()
    assert not window.action_redo.icon().isNull()
    assert window.action_undo.icon().cacheKey() != window.action_redo.icon().cacheKey()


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
    win = MainWindow(str(tmp_path / "app.db"), settings=settings)
    qtbot.addWidget(win)
    win.show()
    qapp.processEvents()
    qapp.processEvents()
    header = win.overview.tree.header()
    header.resizeSection(0, 333)  # same signal path as a user drag
    qapp.processEvents()
    win.close()  # closeEvent syncs the settings

    win2 = MainWindow(str(tmp_path / "app.db"), settings=settings)
    qtbot.addWidget(win2)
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
    win = MainWindow(str(tmp_path / "app.db"), settings=settings)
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


# -- folders ------------------------------------------------------------


def make_folder(window, name="Folder", description="", parent_id=None):
    """Create a folder in storage and refresh the overview tree."""
    folder = window.storage.create_folder(name, description, parent_id)
    window.overview.refresh()
    return folder


def select_entry(window, kind, row_id):
    """Select a tree entry by its (kind, id) via the current item."""
    window.overview.tree.setCurrentItem(window.overview._items[(kind, row_id)])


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
        "CBS templates",
    ):
        assert texts.count(label) == 1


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


def test_folder_panel_rejects_empty_name(window):
    """Saving a folder with an empty name shows an error and creates nothing."""
    overview = window.overview
    overview.add_folder()
    panel = overview.folder_panel
    panel.name_input.setText("")
    panel.save_button.click()
    assert "must not be empty" in panel.error_label.text()
    assert window.storage.list_folders() == []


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


def tree_item(window, kind, row_id):
    """The overview tree item of an entry."""
    return window.overview._items[(kind, row_id)]


def visible_names(window):
    """The names of the visible overview rows in display order."""
    overview = window.overview
    return [overview._items[key].text(0) for key in overview._rows]


def test_folder_description_height_persists_across_restarts(tmp_path, qtbot, qapp):
    """A user-adjusted folder description height is saved and restored."""
    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)
    win = MainWindow(str(tmp_path / "app.db"), settings=settings)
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
    win.close()

    win2 = MainWindow(str(tmp_path / "app.db"), settings=settings)
    qtbot.addWidget(win2)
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
    win = MainWindow(str(tmp_path / "app.db"), settings=settings)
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
    win.close()

    win2 = MainWindow(str(tmp_path / "app.db"), settings=settings)
    qtbot.addWidget(win2)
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


def icon_image(icon, size=16):
    """The rendered image of an icon at a fixed size, for content comparison."""
    return icon.pixmap(size, size).toImage()


def test_kind_icon_distinguishes_entry_kinds(qapp):
    """The folder and project standard icons are non-null and differ."""
    folder_icon = kind_icon("folder")
    project_icon = kind_icon("project")
    assert not folder_icon.isNull()
    assert not project_icon.isNull()
    assert icon_image(folder_icon) != icon_image(project_icon)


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


def test_detail_screen_amounts_use_the_projects_currency(window):
    """The detail tab renders line items and total with the project currency."""
    project = make_project(window)
    window.storage.update_project(
        project.id, project.name, project.cbs_template_id, currency_code="USD"
    )
    window.storage.add_line_item(project.id, "a", 2, 50.0, "011")
    project = window.storage.get_project(project.id)
    detail = open_project_tab(window, project)
    detail.refresh()

    assert detail.total_label.text() == "Total: $100.00"
    item_row = item_rows(detail)[0]
    assert item_row.text(4) == "$50.00"
    assert item_row.text(5) == "$100.00"


def test_detail_screen_amounts_follow_a_currency_change(window):
    """Changing the primary currency re-renders the detail tab's amounts."""
    project = make_project(window)
    window.storage.add_line_item(project.id, "a", 1, 10.0, "011")
    detail = open_project_tab(window, project)
    assert detail.total_label.text() == "Total: 10.00 CHF"

    window.storage.update_project(
        project.id, project.name, project.cbs_template_id, currency_code="EUR"
    )
    detail.project = window.storage.get_project(project.id)
    detail.refresh()
    assert detail.total_label.text() == "Total: 10.00 €"


def pick_folder(panel, folder_id):
    """Select a folder in the project panel's folder picker (None = top level)."""
    for index in range(panel.folder_combo.count()):
        if panel.folder_combo.itemData(index) == folder_id:
            panel.folder_combo.setCurrentIndex(index)
            return
    raise AssertionError(f"folder {folder_id} not in the picker")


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


def overview_header(window):
    """The overview tree's header view."""
    return window.overview.tree.header()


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
    win = MainWindow(str(tmp_path / "app.db"), settings=settings)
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
    win.close()

    win2 = MainWindow(str(tmp_path / "app.db"), settings=settings)
    qtbot.addWidget(win2)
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
    win = MainWindow(str(tmp_path / "app.db"), settings=settings)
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
    win = MainWindow(str(tmp_path / "app.db"), settings=settings)
    qtbot.addWidget(win)
    win.show()
    qapp.processEvents()
    header = win.overview.tree.header()
    header.moveSection(header.visualIndex(5), 1)  # Total to visual position 1
    qapp.processEvents()
    win.close()

    win2 = MainWindow(str(tmp_path / "app.db"), settings=settings)
    qtbot.addWidget(win2)
    header2 = win2.overview.tree.header()
    assert header2.visualIndex(5) == 1  # Total still second
    assert header2.visualIndex(0) == 0  # Name still first


def test_column_widths_follow_the_column_identity(tmp_path, qtbot, qapp):
    """A resized column keeps its width across reordering and a restart."""
    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)
    win = MainWindow(str(tmp_path / "app.db"), settings=settings)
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
    win.close()

    win2 = MainWindow(str(tmp_path / "app.db"), settings=settings)
    qtbot.addWidget(win2)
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


def items_header(detail):
    """The line-item tree's header view."""
    return detail.items_tree.header()


def test_items_default_columns_show_all_six(window):
    """All six line-item columns are visible by default; CBS code is first."""
    project = make_project(window)
    detail = open_project_tab(window, project)
    header = items_header(detail)
    hidden = [c for c in range(header.count()) if header.isSectionHidden(c)]
    assert hidden == []
    assert header.visualIndex(0) == 0  # CBS code first


def test_items_columns_dialog_applies_and_persists(tmp_path, qtbot, qapp, monkeypatch):
    """Accepting the dialog hides a column, stores it, and survives a restart."""
    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)
    win = MainWindow(str(tmp_path / "app.db"), settings=settings)
    qtbot.addWidget(win)
    project = make_project(win)
    detail = open_project_tab(win, project)

    def fill(dialog):
        items = {
            dialog.list.item(row).text(): dialog.list.item(row)
            for row in range(dialog.list.count())
        }
        code_item = items["CBS code"]
        assert code_item.checkState() == Qt.Checked
        code_item.setCheckState(Qt.Unchecked)
        assert code_item.checkState() == Qt.Checked  # the locked column stays checked
        items["Details"].setCheckState(Qt.Unchecked)

    fake_dialog_exec(monkeypatch, ColumnsDialog, fill)
    detail.column_config.button.click()

    header = items_header(detail)
    assert header.isSectionHidden(2)  # Details hidden
    assert not header.isSectionHidden(1)  # Description shown
    assert settings.value("columns/project-itemsVisible") == (
        "code,description,qty,price,total"
    )
    win.close()

    win2 = MainWindow(str(tmp_path / "app.db"), settings=settings)
    qtbot.addWidget(win2)
    detail2 = open_project_tab(win2, win2.storage.list_projects()[0])
    header2 = items_header(detail2)
    assert header2.isSectionHidden(2)
    assert not header2.isSectionHidden(1)


def test_items_column_order_persists_across_restarts(tmp_path, qtbot, qapp):
    """A dragged items-column order is restored; CBS code stays first."""
    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)
    win = MainWindow(str(tmp_path / "app.db"), settings=settings)
    qtbot.addWidget(win)
    project = make_project(win)
    detail = open_project_tab(win, project)
    win.show()
    qapp.processEvents()
    header = items_header(detail)
    header.moveSection(header.visualIndex(5), 1)  # Total to visual position 1
    qapp.processEvents()
    assert header.visualIndex(0) == 0  # CBS code still first
    assert win.settings.value("columns/project-itemsOrder") == (
        "code,total,description,details,qty,price"
    )
    win.close()

    win2 = MainWindow(str(tmp_path / "app.db"), settings=settings)
    qtbot.addWidget(win2)
    detail2 = open_project_tab(win2, win2.storage.list_projects()[0])
    header2 = items_header(detail2)
    assert header2.visualIndex(5) == 1  # Total still second
    assert header2.visualIndex(0) == 0  # CBS code still first


def test_items_locked_column_cannot_be_moved_from_first(window, qapp):
    """CBS code stays first when dragged away or another column moves forward."""
    project = make_project(window)
    detail = open_project_tab(window, project)
    header = items_header(detail)
    header.moveSection(header.visualIndex(0), 3)  # CBS code dragged away
    qapp.processEvents()
    assert header.visualIndex(0) == 0  # pulled back to the front

    header.moveSection(header.visualIndex(2), 0)  # Details dragged to the front
    qapp.processEvents()
    assert header.visualIndex(0) == 0  # CBS code still first
    assert header.visualIndex(2) == 1  # Details directly after it


def test_item_panel_labels_follow_the_active_language(window):
    """The line-item panel's labels are translated to German."""
    set_language(GERMAN)
    try:
        project = make_project(window)
        detail = open_project_tab(window, project)
        detail.add_item()
        panel = detail.panel
        assert panel.code_label.text() == "CBS-Code"
        assert panel.details_label.text() == "Details"
        assert panel.qty_label.text() == "Menge"
        assert panel.price_label.text() == "Einzelpreis"
        assert panel.save_button.text() == "Speichern"
        assert panel.delete_button.text() == "Löschen"
    finally:
        set_language("en")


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
