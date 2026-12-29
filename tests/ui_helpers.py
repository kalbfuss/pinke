"""Shared helpers for the UI tests, imported by the test modules as ``ui_helpers``."""
import shutil
import sqlite3
import tempfile
import uuid
from pathlib import Path

from PySide6.QtCore import QPoint, QSettings, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QMessageBox
from pinke.app import MainWindow
from pinke.i18n import LANGUAGE_SETTING_KEY
from pinke.storage import Storage
from pinke.storage_portability import (
    TEMPLATE_EXAMPLES_SUBDIR,
    default_examples_dir,
    install_examples,
)

OVERVIEW_HEADERS = ["Name", "CBS", "Sponsor", "Project manager", "Location", "Total"]


TOTAL_COLUMN = 5

_SEEDED_DB_PATH: Path | None = None
_TEMPLATE_ONLY_EXAMPLES_DIR: Path | None = None


def _template_only_examples_dir() -> Path:
    """A temp examples dir mirroring only ``cbs templates`` (no project examples).

    The seed database represents the app state after the template examples were
    imported; the full first-start import (templates plus project examples) is
    covered by dedicated installer and main-window tests.
    """
    global _TEMPLATE_ONLY_EXAMPLES_DIR
    if _TEMPLATE_ONLY_EXAMPLES_DIR is None:
        directory = Path(tempfile.mkdtemp(prefix="pinke-test-examples-"))
        shutil.copytree(
            default_examples_dir() / TEMPLATE_EXAMPLES_SUBDIR,
            directory / TEMPLATE_EXAMPLES_SUBDIR,
        )
        _TEMPLATE_ONLY_EXAMPLES_DIR = directory
    return _TEMPLATE_ONLY_EXAMPLES_DIR


def seeded_db_copy(tmp_path, name="app.db"):
    """Copy a once-initialized database to a fresh per-test path.

    The template database is initialized lazily with the real ``Storage``
    plus the first-start template-examples import on first use per process, so
    its initial state is identical to a fresh database after first start:
    schema, currencies, the template "Examples" folder, and the built-in
    template. Copying avoids repeating the expensive import for every test
    while keeping each test's database isolated. An existing destination is
    left untouched so that reopening a persisted database keeps working.
    """
    global _SEEDED_DB_PATH
    if _SEEDED_DB_PATH is None:
        directory = Path(tempfile.mkdtemp(prefix="pinke-test-seed-"))
        _SEEDED_DB_PATH = directory / "seed.db"
        seed = Storage(_SEEDED_DB_PATH)
        install_examples(seed, _template_only_examples_dir())
        seed.close()
    destination = Path(tmp_path) / name
    if not destination.exists():
        shutil.copyfile(_SEEDED_DB_PATH, destination)
    return destination


def fresh_storage(path):
    """Open a fresh ``Storage`` at ``path`` with the first-start examples import.

    Mirrors what the application does on first start with an empty database,
    so tests see the same initial state: schema, currencies, the template
    "Examples" folder, and the built-in SIA BKP template inside it (template
    examples only — the project examples are covered by installer tests).
    """
    storage = Storage(path)
    install_examples(storage, _template_only_examples_dir())
    return storage


def seeded_storage(tmp_path, name="app.db"):
    """Open a ``Storage`` on a copy of the once-initialized seeded database.

    Faster than ``fresh_storage`` because it copies a pre-initialized database
    file instead of re-running the examples import. The initial state is
    identical: schema, currencies, the template "Examples" folder, and the
    built-in SIA BKP template.
    """
    return Storage(seeded_db_copy(tmp_path, name))


def restart_window(win, qtbot):
    """Close a window and reopen it on the same database and settings files."""
    db_path = win.storage.path
    settings = win.settings
    win.close()
    reopened = MainWindow(str(db_path), settings=settings)
    qtbot.addWidget(reopened)
    return reopened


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


def toolbar_action(win, label):
    """The toolbar action with the given label."""
    for action in toolbar_actions(win):
        if action.text() == label:
            return action
    raise AssertionError(f"no toolbar action {label!r} in {action_texts(win)}")


def trigger_action(win, label):
    """Trigger the toolbar action with the given label."""
    toolbar_action(win, label).trigger()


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


def project_total_text(detail):
    """The project root row's "Grand total" cell text of the detail tree."""
    root = tree_items(detail.items_tree)[0]
    return root.text(detail._grand_total_column)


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


def make_settings(tmp_path):
    """A temporary QSettings INI file for window-state tests."""
    return QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)


def make_window(tmp_path, qtbot, preference=None):
    """A MainWindow on fresh temp files, optionally with a saved language preference."""
    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)
    if preference is not None:
        settings.setValue(LANGUAGE_SETTING_KEY, preference)
    win = MainWindow(str(seeded_db_copy(tmp_path)), settings=settings)
    qtbot.addWidget(win)
    return win


def language_menu_action(win, value):
    """The status bar language menu action for a preference value."""
    return win._language_actions[value]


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


def make_folder(window, name="Folder", description="", parent_id=None):
    """Create a folder in storage and refresh the overview tree."""
    folder = window.storage.create_folder(name, description, parent_id)
    window.overview.refresh()
    return folder


def select_entry(window, kind, row_id):
    """Select a tree entry by its (kind, id) via the current item."""
    window.overview.tree.setCurrentItem(window.overview._items[(kind, row_id)])


def tree_item(window, kind, row_id):
    """The overview tree item of an entry."""
    return window.overview._items[(kind, row_id)]


def visible_names(window):
    """The names of the visible overview rows in display order."""
    overview = window.overview
    return [overview._items[key].text(0) for key in overview._rows]


def pick_folder(panel, folder_id):
    """Select a folder in the project panel's folder picker (None = top level)."""
    for index in range(panel.folder_combo.count()):
        if panel.folder_combo.itemData(index) == folder_id:
            panel.folder_combo.setCurrentIndex(index)
            return
    raise AssertionError(f"folder {folder_id} not in the picker")


def overview_header(window):
    """The overview tree's header view."""
    return window.overview.tree.header()


def items_header(detail):
    """The line-item tree's header view."""
    return detail.items_tree.header()


def settle(qapp, rounds=3):
    """Process events so debounced layout passes run."""
    for _ in range(rounds):
        qapp.processEvents()


def confirm_dialog(monkeypatch, answer, recorder=None):
    """Patch ``QMessageBox.question`` to always answer ``answer``.

    When ``recorder`` is a list, each shown (title, text) is appended.
    """

    def fake_question(parent, title, text, *args, **kwargs):
        if recorder is not None:
            recorder.append((title, text))
        return answer

    monkeypatch.setattr(
        QMessageBox, "question", staticmethod(fake_question)
    )


class FakeLocale:
    """A QLocale stand-in with a fixed name."""

    def __init__(self, name):
        self._name = name

    def name(self):
        return self._name


class FakeQLocale:
    """A QLocale stand-in whose system locale is configurable."""

    locale_name = "en_US"

    @staticmethod
    def system():
        return FakeLocale(FakeQLocale.locale_name)


def execute_sql(db, statement, parameters=()):
    """Execute and commit one statement on a closed test database."""
    conn = sqlite3.connect(db)
    try:
        conn.execute(statement, parameters)
        conn.commit()
    finally:
        conn.close()


def fetch_sql_rows(db, statement, parameters=()):
    """Fetch all matching rows from a test database and close the connection."""
    conn = sqlite3.connect(db)
    try:
        return conn.execute(statement, parameters).fetchall()
    finally:
        conn.close()


def fetch_sql_row(db, statement, parameters=()):
    """Fetch one row from a test database and close the connection."""
    rows = fetch_sql_rows(db, statement, parameters)
    return rows[0] if rows else None


def assert_canonical_uuid4(value: str) -> None:
    """Assert that a value is a canonical RFC 4122 UUID version 4 string."""
    parsed = uuid.UUID(value)
    assert parsed.version == 4
    assert parsed.variant == uuid.RFC_4122
    assert str(parsed) == value


def migrated_storage(tmp_path, name, schema_sql):
    """Create a legacy DB from ``schema_sql`` and return an open Storage on it.

    The caller is responsible for closing the returned storage.
    """
    db = Path(tmp_path) / name
    conn = sqlite3.connect(db)
    try:
        conn.executescript(schema_sql)
        conn.commit()
    finally:
        conn.close()
    return Storage(db)


