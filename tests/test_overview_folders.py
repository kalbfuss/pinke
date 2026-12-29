"""Tests for folder operations and drag & drop in the overview."""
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
    settle(qapp)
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
    settle(qapp)
    overview = window.overview
    root = make_folder(window, "A")
    child = make_folder(window, "B", parent_id=root.id)
    project = window.storage.create_project("P", folder_id=child.id)
    overview.refresh()
    settle(qapp, rounds=2)
    items = tree_items(overview.tree)
    assert [item.text(0) for item in items] == ["A", "B", "P"]
    assert items[0].data(0, Qt.UserRole) == ("folder", root.id)
    assert items[1].parent() is items[0]
    assert items[2].parent() is items[1]
    assert items[2].data(0, Qt.UserRole) == ("project", project.id)


def test_clicking_folder_row_shows_folder_panel(window, qapp):
    """Clicking a folder row shows the folder panel with its data."""
    window.show()
    settle(qapp)
    overview = window.overview
    folder = make_folder(window, "A", "Description")
    select_tree_row(overview.tree, 0)
    settle(qapp, rounds=2)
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
    settle(qapp)
    overview = window.overview
    folder = make_folder(window, "A")
    select_tree_row(overview.tree, 0)
    overview.add_project()
    assert overview.panel.folder_id == folder.id
    overview.panel.name_input.setText("P")
    overview.panel.save_button.click()
    settle(qapp, rounds=2)
    project = window.storage.list_projects()[0]
    assert project.folder_id == folder.id
    rows = [tree_row(overview.tree, r)[0] for r in range(len(tree_items(overview.tree)))]
    assert rows == ["A", "P"]


def test_copy_paste_project_into_folder(window, qapp):
    """Copy + Paste deep-copies the project into the selected folder."""
    window.show()
    settle(qapp)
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
    settle(qapp, rounds=2)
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
    settle(qapp)
    overview = window.overview
    source = make_folder(window, "Source")
    target = make_folder(window, "Target")
    project = window.storage.create_project("P", folder_id=source.id)
    overview.refresh()
    select_entry(window, "project", project.id)
    overview.cut_selected()
    select_entry(window, "folder", target.id)
    overview.paste_clipboard()
    settle(qapp, rounds=2)
    assert [p.id for p in window.storage.list_projects()] == [project.id]
    assert window.storage.get_project(project.id).folder_id == target.id
    assert overview._clipboard is None


def test_duplicate_project_copies_into_same_folder(window, qapp):
    """Duplicate copies the project with its line items into the same folder."""
    window.show()
    settle(qapp)
    overview = window.overview
    folder = make_folder(window, "A")
    project = window.storage.create_project("P", folder_id=folder.id)
    window.storage.add_line_item(project.id, "a", 2, 50.0, "011")
    overview.refresh()
    select_entry(window, "project", project.id)
    overview.duplicate_selected()
    settle(qapp, rounds=2)
    projects = window.storage.list_projects()
    assert len(projects) == 2
    assert all(p.folder_id == folder.id for p in projects)
    clone = [p for p in projects if p.id != project.id][0]
    assert len(window.storage.line_items_for_project(clone.id)) == 1


def test_duplicate_folder_copies_subtree(window, qapp):
    """Duplicate copies a folder with its subfolders into the same parent."""
    window.show()
    settle(qapp)
    overview = window.overview
    root = make_folder(window, "A")
    make_folder(window, "B", parent_id=root.id)
    overview.refresh()
    select_entry(window, "folder", root.id)
    overview.duplicate_selected()
    settle(qapp, rounds=2)
    folders = window.storage.list_folders()
    assert len(folders) == 4
    copies = [f for f in folders if f.name == "A" and f.id != root.id]
    assert len(copies) == 1
    assert copies[0].parent_id is None
    assert [f.name for f in folders if f.parent_id == copies[0].id] == ["B"]


def test_paste_folder_into_own_descendant_is_rejected(window, qapp):
    """Moving a folder into its own descendant is rejected with an error."""
    window.show()
    settle(qapp)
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
    settle(qapp)
    overview = window.overview
    root = make_folder(window, "A")
    project = window.storage.create_project("P", folder_id=root.id)
    overview.refresh()
    select_entry(window, "folder", root.id)
    overview.delete_selected()
    settle(qapp, rounds=2)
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
    settle(qapp)
    overview = window.overview
    overview.add_folder()
    overview.folder_panel.name_input.setText("Phase 1")
    overview.folder_panel.save_button.click()
    settle(qapp, rounds=2)
    assert window.action_undo.isEnabled()
    window.action_undo.trigger()
    settle(qapp, rounds=2)
    assert window.storage.list_folders() == []
    window.action_redo.trigger()
    settle(qapp, rounds=2)
    assert [f.name for f in window.storage.list_folders()] == ["Phase 1"]


@pytest.mark.slow
def test_folder_description_height_persists_across_restarts(tmp_path, qtbot, qapp):
    """A user-adjusted folder description height is saved and restored."""
    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)
    win = MainWindow(str(seeded_db_copy(tmp_path, "app.db")), settings=settings)
    qtbot.addWidget(win)
    folder = make_folder(win, "Folder")
    select_entry(win, "folder", folder.id)
    win.show()
    settle(qapp)
    panel = win.overview.folder_panel
    total = panel.splitter.height() - panel.splitter.handleWidth()
    panel.splitter.setSizes([200, total - 200])  # same effect as a user drag
    panel.splitter.splitterMoved.emit(0, 1)
    saved = int(str(settings.value("folderPanel/descriptionHeight")))
    assert abs(saved - panel.splitter.widget(0).height()) <= 2
    win2 = restart_window(win, qtbot)
    select_entry(win2, "folder", folder.id)  # opening the panel triggers the restore
    win2.show()
    settle(qapp)
    pane = win2.overview.folder_panel.splitter.widget(0)
    assert abs(pane.height() - saved) <= 4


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


@pytest.mark.slow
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
    settle(qapp)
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
    settle(qapp)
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
    settle(qapp)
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
