"""Tests for subprojects and phases in the overview panel."""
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


def _drag_reorder(panel, from_index, to_index):
    """Simulate a drag'n'drop move of a top-level row in the subprojects tree."""
    tree = panel.subprojects_tree
    item = tree.takeTopLevelItem(from_index)
    tree.insertTopLevelItem(to_index, item)
    tree.setCurrentItem(item)
    tree.reordered.emit()  # what ReorderableTree.dropEvent emits after a real drop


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

    confirm_dialog(monkeypatch, QMessageBox.Yes)  # same confirm patch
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
    confirm_dialog(monkeypatch, QMessageBox.Cancel)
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


def test_overview_delete_subproject_button(window, monkeypatch):
    """The Delete button removes the selected subproject after confirmation; list renumbers."""

    confirm_dialog(monkeypatch, QMessageBox.Yes)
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
    confirm_dialog(monkeypatch, QMessageBox.Cancel)
    panel.subprojects_tree.setCurrentItem(tree_items(panel.subprojects_tree)[0])
    panel.delete_subproject_button.click()
    assert len(window.storage.list_subprojects(project.id)) == 1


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
