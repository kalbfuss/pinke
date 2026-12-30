"""Offscreen tests for project cost-summary widgets and integration."""
from PySide6.QtCore import QPoint, QSettings, Qt
from PySide6.QtGui import QGuiApplication, QKeySequence
from PySide6.QtTest import QTest
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QHeaderView,
    QMessageBox,
    QTreeWidget,
    QTreeWidgetItem,
    QTreeWidgetItemIterator,
)

from pinke.cost_summary import SummaryColumnKey, SummaryRowKey
from pinke.cost_summary_screen import ProjectCostSummaryScreen
from pinke.ui_columns import ColumnWidths
from pinke.ui_trees import GroupHeaderBand
from ui_helpers import (
    make_folder,
    make_project,
    open_project_tab,
    select_entry,
    toolbar_action,
    tree_headers,
    trigger_action,
)


def _make_band(qtbot, *, interactive):
    """Create a visible two-column tree and its grouped header band."""
    tree = QTreeWidget()
    tree.setColumnCount(2)
    tree.setHeaderLabels(["A", "B"])
    tree.resize(400, 200)
    band = GroupHeaderBand(tree, interactive=interactive)
    band.set_groups([("Phase", 0, 1)])
    band.resize(400, band.height())
    qtbot.addWidget(tree)
    qtbot.addWidget(band)
    band.show()
    return tree, band


def _click_band(band):
    """Click the left part of the band's first labeled span."""
    _label, x, _width = band.group_rects()[0]
    QTest.mouseClick(
        band,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
        QPoint(x + 5, 5),
    )


def test_default_group_band_click_emits_group_signal(qtbot):
    """The default band keeps its existing interactive behavior."""
    _tree, band = _make_band(qtbot, interactive=True)
    clicks = []
    band.group_clicked.connect(clicks.append)

    _click_band(band)

    assert clicks == [0]
    assert band.toggle_button_rect(0) is not None


def test_noninteractive_group_band_click_does_not_change_columns(qtbot):
    """A summary-style band click emits nothing and preserves the projection."""
    tree, band = _make_band(qtbot, interactive=False)
    clicks = []
    band.group_clicked.connect(clicks.append)
    before = tree.columnCount()

    _click_band(band)

    assert clicks == []
    assert tree.columnCount() == before
    assert band.toggle_button_rect(0) is None


def test_default_band_signal_still_collapses_project_phase(window):
    """The existing project-detail phase collapse still works by default."""
    project = make_project(window)
    phase = window.storage.create_phase(project.id, "Planning")
    subproject = window.storage.create_subproject(project.id, "A")
    item = window.storage.add_line_item(project.id, "work", 1, 10, "011")
    window.storage.set_allocations(item.id, [(phase.id, subproject.id, 1)])
    detail = open_project_tab(window, project)
    before = detail.items_tree.columnCount()

    detail.group_band.group_clicked.emit(0)

    assert detail._collapsed_phases == {phase.id}
    assert detail.items_tree.columnCount() == before - 1

    detail.group_band.group_clicked.emit(0)

    assert detail._collapsed_phases == set()
    assert detail.items_tree.columnCount() == before


def _make_width_tree(qtbot, headers):
    """Create a visible tree with one content row and the given headers."""
    tree = QTreeWidget()
    tree.header().setStretchLastSection(False)
    tree.setColumnCount(len(headers))
    tree.setHeaderLabels(headers)
    tree.addTopLevelItem(QTreeWidgetItem([f"value for {header}" for header in headers]))
    tree.resize(600, 200)
    qtbot.addWidget(tree)
    tree.show()
    return tree


def _saved_widths(settings):
    """Return persisted keyed widths as integers."""
    raw = str(settings.value("columns/summary"))
    return {
        key: int(value)
        for key, value in (pair.split(":", 1) for pair in raw.split(",") if pair)
    }


def test_dynamic_column_widths_follow_keys_through_projections_and_restart(
    tmp_path, qtbot, qapp
):
    """Widths follow stable keys when columns disappear, reappear, and restart."""
    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)
    tree = _make_width_tree(qtbot, ["Row", "A", "B"])
    widths = ColumnWidths(
        tree, settings, "summary",
        column_keys=["row", "a", "b"], stretch_last=False,
    )
    qapp.processEvents()
    tree.header().resizeSection(1, 170)
    tree.header().resizeSection(2, 230)
    qapp.processEvents()

    widths.begin_update()
    tree.setColumnCount(2)
    tree.setHeaderLabels(["Row", "B"])
    widths.set_column_keys(["row", "b"])
    qapp.processEvents()

    assert tree.header().sectionSize(1) >= 230
    tree.header().resizeSection(1, 240)
    qapp.processEvents()
    persisted = _saved_widths(settings)
    assert persisted["a"] == 170
    assert persisted["b"] == 240
    assert "row" in persisted

    widths.begin_update()
    tree.setColumnCount(3)
    tree.setHeaderLabels(["Row", "A", "B"])
    widths.set_column_keys(["row", "a", "b"])
    qapp.processEvents()

    assert tree.header().sectionSize(1) >= 170
    assert tree.header().sectionSize(2) >= 240

    restarted = _make_width_tree(qtbot, ["Row", "A", "B"])
    ColumnWidths(
        restarted, settings, "summary",
        column_keys=["row", "a", "b"], stretch_last=False,
    )
    qapp.processEvents()

    assert restarted.header().sectionSize(1) >= 170
    assert restarted.header().sectionSize(2) >= 240


def test_dynamic_column_update_enforces_content_minimum(qtbot, qapp, tmp_path):
    """A changed dynamic header cannot shrink below its content minimum."""
    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)
    tree = _make_width_tree(qtbot, ["Row", "B"])
    widths = ColumnWidths(
        tree, settings, "summary", column_keys=["row", "b"], stretch_last=False
    )
    long_label = "A very long dynamic column caption " * 8

    widths.begin_update()
    tree.setHeaderLabels(["Row", long_label])
    widths.set_column_keys(["row", "b"])
    qapp.processEvents()

    minimum = tree.fontMetrics().horizontalAdvance(long_label) + ColumnWidths.CELL_PADDING
    assert tree.header().sectionSize(1) >= minimum


def _make_summary_project(window):
    """Create a typed two-phase project with direct and indirect costs."""
    template = window.storage.create_template("Summary CBS")
    root = window.storage.add_entry(
        template.id, "1", "Root", entry_type="indirect"
    )
    window.storage.add_entry(
        template.id, "11", "Direct leaf", parent_id=root.id, entry_type="direct"
    )
    window.storage.add_entry(
        template.id, "12", "Indirect leaf", parent_id=root.id, entry_type="indirect"
    )
    project = window.storage.create_project("Demo", cbs_template_id=template.id)
    first_phase = window.storage.create_phase(project.id, "Planning")
    second_phase = window.storage.create_phase(project.id, "Execution")
    subproject = window.storage.create_subproject(project.id, "A")
    direct = window.storage.add_line_item(project.id, "direct", 1, 10, "11")
    indirect = window.storage.add_line_item(project.id, "indirect", 2, 10, "12")
    window.storage.set_allocations(
        direct.id, [(first_phase.id, subproject.id, 1)]
    )
    window.storage.set_allocations(
        indirect.id, [(second_phase.id, subproject.id, 2)]
    )
    return project


def _make_summary_screen(window, qtbot):
    """Open a summary screen for the standard typed test project."""
    project = _make_summary_project(window)
    screen = ProjectCostSummaryScreen(window)
    qtbot.addWidget(screen)
    screen.open_project(project)
    return (
        screen,
        SummaryRowKey(entry_type="direct", top_level_code="1"),
        SummaryRowKey(entry_type="indirect", top_level_code="1"),
    )


def _stored_costs(window, project):
    """Return comparable stored item and allocation values."""
    items = window.storage.line_items_for_project(project.id)
    allocations = window.storage.allocations_for_project(project.id)
    return (
        [
            (item.id, item.quantity, item.unit_price, item.total_default)
            for item in items
        ],
        {
            item_id: [
                (row.phase_id, row.subproject_id, row.quantity)
                for row in rows
            ]
            for item_id, rows in allocations.items()
        },
    )


def test_summary_screen_builds_read_only_pivot_with_totals(window, qtbot):
    """The screen renders model amounts, group rows, and all total levels."""
    screen, direct_row, indirect_row = _make_summary_screen(window, qtbot)
    before = _stored_costs(window, screen.project)

    assert tree_headers(screen.tree) == [
        "Cost type / CBS element",
        "A",
        "Total",
        "A",
        "Total",
        "Grand total",
    ]
    assert screen.tree.editTriggers() == QAbstractItemView.NoEditTriggers
    assert screen.tree.topLevelItemCount() == 3

    direct_group = screen._row_items[("cost-type", "direct")]
    assert direct_group.text(1) == "SFr. 10"
    assert direct_group.text(2) == "SFr. 10"
    assert direct_group.text(3) == "-"
    assert direct_group.text(4) == "SFr. 0"
    assert direct_group.text(5) == "SFr. 10"
    assert screen._row_items[("cbs", direct_row)].text(0) == "1 — Root"

    indirect_group = screen._row_items[("cost-type", "indirect")]
    assert indirect_group.text(1) == "-"
    assert indirect_group.text(2) == "SFr. 0"
    assert indirect_group.text(3) == "SFr. 20"
    assert indirect_group.text(4) == "SFr. 20"
    assert indirect_group.text(5) == "SFr. 20"
    assert screen._row_items[("cbs", indirect_row)].text(5) == "SFr. 20"

    grand = screen._row_items[("grand-total", None)]
    assert [grand.text(column) for column in range(1, 6)] == [
        "SFr. 10", "SFr. 10", "SFr. 20", "SFr. 20", "SFr. 30"
    ]
    assert _stored_costs(window, screen.project) == before


def test_summary_switches_aggregate_and_restore_without_storage_writes(window, qtbot):
    """Both switches reproject cached facts and restore the original levels."""
    screen, direct_row, indirect_row = _make_summary_screen(window, qtbot)
    before = _stored_costs(window, screen.project)
    combined_row = SummaryRowKey(entry_type=None, top_level_code="1")

    screen.hide_cost_types_switch.setChecked(True)

    assert screen.tree.topLevelItemCount() == 2
    combined = screen._row_items[("cbs", combined_row)]
    assert combined.text(1) == "SFr. 10"
    assert combined.text(3) == "SFr. 20"
    assert combined.text(5) == "SFr. 30"

    screen.hide_phases_switch.setChecked(True)

    assert tree_headers(screen.tree) == ["CBS element", "A", "Grand total"]
    assert screen.group_band.isHidden()
    combined = screen._row_items[("cbs", combined_row)]
    assert combined.text(1) == "SFr. 30"
    assert combined.text(2) == "SFr. 30"
    assert screen._row_items[("grand-total", None)].text(1) == "SFr. 30"

    screen.hide_cost_types_switch.setChecked(False)
    screen.hide_phases_switch.setChecked(False)

    assert tree_headers(screen.tree) == [
        "Cost type / CBS element", "A", "Total", "A", "Total", "Grand total"
    ]
    assert screen._row_items[("cbs", direct_row)].text(5) == "SFr. 10"
    assert screen._row_items[("cbs", indirect_row)].text(5) == "SFr. 20"
    assert _stored_costs(window, screen.project) == before


def test_summary_screen_preserves_unassigned_and_zero_net_cells(window, qtbot):
    """Legacy unassigned amounts remain visible while zero details show dashes."""
    template = window.storage.create_template("Incomplete CBS")
    root = window.storage.add_entry(template.id, "1", "Root", entry_type="direct")
    window.storage.add_entry(template.id, "11", "Unassigned", parent_id=root.id)
    window.storage.add_entry(
        template.id, "12", "Zero", parent_id=root.id, entry_type="direct"
    )
    project = window.storage.create_project("Demo", cbs_template_id=template.id)
    phase = window.storage.create_phase(project.id, "Planning")
    subproject = window.storage.create_subproject(project.id, "A")
    window.storage.add_line_item(project.id, "legacy", 2, 5, "11")
    zero = window.storage.add_line_item(project.id, "zero", 1, 0, "12")
    window.storage.set_allocations(zero.id, [(phase.id, subproject.id, 1)])
    screen = ProjectCostSummaryScreen(window)
    qtbot.addWidget(screen)

    screen.open_project(project)

    unassigned_row = SummaryRowKey(entry_type=None, top_level_code="1")
    direct_row = SummaryRowKey(entry_type="direct", top_level_code="1")
    unassigned_column = SummaryColumnKey(phase_id=None, subproject_id=None)
    zero_column = SummaryColumnKey(phase_id=phase.id, subproject_id=subproject.id)
    assert ("cost-type", None) in screen._row_items
    unassigned = screen._row_items[("cbs", unassigned_row)]
    assert unassigned.text(screen._detail_column_indices[unassigned_column]) == "SFr. 10"
    zero_row = screen._row_items[("cbs", direct_row)]
    zero_index = screen._detail_column_indices[zero_column]
    assert zero_row.text(zero_index) == "-"
    grand = screen._row_items[("grand-total", None)]
    assert grand.text(zero_index) == "SFr. 0"
    assert grand.text(screen._grand_total_column) == "SFr. 10"


def test_summary_switches_and_tree_follow_keyboard_tab_order(window, qtbot, qapp):
    """Users can reach all switches and the tree without a pointer."""
    screen, _direct_row, _indirect_row = _make_summary_screen(window, qtbot)
    screen.show()
    screen.activateWindow()
    qtbot.waitUntil(lambda: screen.isActiveWindow())
    screen.hide_cost_types_switch.setFocus()
    qtbot.waitUntil(lambda: screen.hide_cost_types_switch.hasFocus())

    QTest.keyClick(QApplication.focusWidget(), Qt.Key_Tab)
    assert screen.hide_phases_switch.hasFocus()

    QTest.keyClick(QApplication.focusWidget(), Qt.Key_Tab)
    assert screen.rounding_switch.hasFocus()

    QTest.keyClick(QApplication.focusWidget(), Qt.Key_Tab)
    assert screen.tree.hasFocus()
    qapp.processEvents()


def test_summary_refresh_reloads_storage_and_preserves_switches(window, qtbot):
    """Manual refresh replaces cached facts but keeps both switch states."""
    screen, _direct_row, _indirect_row = _make_summary_screen(window, qtbot)
    project = screen.project
    old_model = screen.model
    phase = window.storage.list_phases(project.id)[0]
    subproject = window.storage.list_subprojects(project.id)[0]
    item = window.storage.add_line_item(project.id, "new", 1, 5, "11")
    window.storage.set_allocations(item.id, [(phase.id, subproject.id, 1)])
    screen.hide_cost_types_switch.setChecked(True)

    assert screen._row_items[("grand-total", None)].text(
        screen._grand_total_column
    ) == "SFr. 30"

    screen.refresh()

    assert screen.model is not old_model
    assert screen.hide_cost_types_switch.isChecked()
    assert screen._row_items[("grand-total", None)].text(
        screen._grand_total_column
    ) == "SFr. 35"


def test_summary_retranslation_uses_cached_model_and_preserves_switches(window, qtbot):
    """Language changes rebuild labels without reloading facts or resetting switches."""
    from pinke.i18n import GERMAN, set_language

    screen, _direct_row, _indirect_row = _make_summary_screen(window, qtbot)
    old_model = screen.model
    screen.hide_phases_switch.setChecked(True)
    set_language(GERMAN)

    screen.retranslate()

    assert screen.model is old_model
    assert screen.hide_phases_switch.isChecked()
    assert screen.hide_cost_types_switch.text() == "Kostenartenebene ausblenden"
    assert tree_headers(screen.tree)[0] == "Kostenart / CBS-Element"
    assert screen._row_items[("cost-type", "direct")].text(0) == "Direkt"


def test_cost_summary_action_opens_from_overview_and_focuses_existing(window):
    """The overview action opens one summary tab and reuses it on reopening."""
    project = make_project(window, "Demo")
    select_entry(window, "project", project.id)

    trigger_action(window, "Cost summary")

    screen = window._summary_tabs[project.id]
    assert window.tabs.currentWidget() is screen
    assert project.id not in window._project_tabs
    assert window.tabs.tabText(window.tabs.indexOf(screen)) == "Demo — Cost summary"
    assert toolbar_action(window, "Refresh") is not None
    tab_count = window.tabs.count()

    window.open_cost_summary(project.id)

    assert window._summary_tabs[project.id] is screen
    assert window.tabs.currentWidget() is screen
    assert window.tabs.count() == tab_count


def test_cost_summary_action_opens_from_project_detail(window):
    """The detail action opens a summary for the same project."""
    project = make_project(window, "Demo")
    open_project_tab(window, project)

    trigger_action(window, "Cost summary")

    screen = window._summary_tabs[project.id]
    assert screen.selected_project_id() == project.id
    assert window.tabs.currentWidget() is screen
    assert window.selected_project_id() == project.id


def test_cost_summary_action_rejects_missing_and_folder_selection(window, monkeypatch):
    """The overview action reports missing or non-project selections."""
    warnings = []
    monkeypatch.setattr(
        QMessageBox, "warning", staticmethod(lambda *args: warnings.append(args))
    )

    trigger_action(window, "Cost summary")
    folder = make_folder(window, "Folder")
    select_entry(window, "folder", folder.id)
    trigger_action(window, "Cost summary")

    assert len(warnings) == 2
    assert all("Select a project first." in args[2] for args in warnings)
    assert window._summary_tabs == {}


def test_summary_and_detail_tabs_close_independently(window):
    """Closing either project view leaves the other view open and registered."""
    project = make_project(window, "Demo")
    detail = open_project_tab(window, project)
    window.open_cost_summary(project.id)
    summary = window._summary_tabs[project.id]

    window.close_tab(window.tabs.indexOf(detail))

    assert project.id not in window._project_tabs
    assert window._summary_tabs[project.id] is summary
    assert window.tabs.indexOf(summary) >= 0

    detail = open_project_tab(window, project)
    window.close_tab(window.tabs.indexOf(summary))

    assert project.id not in window._summary_tabs
    assert window._project_tabs[project.id] is detail
    assert window.tabs.indexOf(detail) >= 0


def test_summary_refresh_action_and_reopen_are_explicit_reload_paths(window):
    """General refreshes stay stale; Refresh and reopening reload current facts."""
    project = _make_summary_project(window)
    window.open_cost_summary(project.id)
    screen = window._summary_tabs[project.id]
    screen.hide_phases_switch.setChecked(True)
    initial_model = screen.model
    phase = window.storage.list_phases(project.id)[0]
    subproject = window.storage.list_subprojects(project.id)[0]
    item = window.storage.add_line_item(project.id, "new", 1, 5, "11")
    window.storage.set_allocations(item.id, [(phase.id, subproject.id, 1)])

    window.refresh_views()

    assert screen.model is initial_model
    assert screen._row_items[("grand-total", None)].text(
        screen._grand_total_column
    ) == "SFr. 30"

    trigger_action(window, "Refresh")

    refreshed_model = screen.model
    assert refreshed_model is not initial_model
    assert screen.hide_phases_switch.isChecked()
    assert screen._row_items[("grand-total", None)].text(
        screen._grand_total_column
    ) == "SFr. 35"

    item = window.storage.add_line_item(project.id, "again", 1, 1, "11")
    window.storage.set_allocations(item.id, [(phase.id, subproject.id, 1)])
    window.refresh_views()
    assert screen.model is refreshed_model
    assert screen._row_items[("grand-total", None)].text(
        screen._grand_total_column
    ) == "SFr. 35"

    tab_count = window.tabs.count()
    window.open_cost_summary(project.id)

    assert window._summary_tabs[project.id] is screen
    assert window.tabs.count() == tab_count
    assert screen.model is not refreshed_model
    assert screen._row_items[("grand-total", None)].text(
        screen._grand_total_column
    ) == "SFr. 36"


def test_summary_project_rename_updates_titles_without_recomputing(window):
    """General view refreshes update project names but keep cached amounts."""
    project = _make_summary_project(window)
    window.open_cost_summary(project.id)
    screen = window._summary_tabs[project.id]
    old_model = screen.model

    window.storage.update_project(project.id, "Renamed", project.cbs_template_id)
    window.refresh_views()

    assert screen.model is old_model
    assert screen.title_label.text() == "Renamed"
    assert window.tabs.tabText(window.tabs.indexOf(screen)) == "Renamed — Cost summary"
    assert screen._row_items[("grand-total", None)].text(
        screen._grand_total_column
    ) == "SFr. 30"


def test_summary_language_change_retranslates_without_recomputing(window):
    """Language changes update summary labels, tab title, and Refresh tooltip."""
    from pinke.i18n import GERMAN, set_language

    project = _make_summary_project(window)
    window.open_cost_summary(project.id)
    screen = window._summary_tabs[project.id]
    old_model = screen.model
    screen.hide_cost_types_switch.setChecked(True)
    set_language(GERMAN)

    window.apply_language()

    assert screen.model is old_model
    assert screen.hide_cost_types_switch.isChecked()
    assert screen.hide_cost_types_switch.text() == "Kostenartenebene ausblenden"
    assert window.tabs.tabText(window.tabs.indexOf(screen)) == "Demo — Kostenübersicht"
    assert toolbar_action(window, "Aktualisieren") is not None


def test_summary_tab_closes_when_project_is_deleted(window):
    """Stale-tab cleanup removes summaries for deleted projects."""
    project = _make_summary_project(window)
    detail = open_project_tab(window, project)
    window.open_cost_summary(project.id)
    summary = window._summary_tabs[project.id]

    window.storage.delete_project(project.id)
    window.refresh_views()

    assert project.id not in window._project_tabs
    assert project.id not in window._summary_tabs
    assert window.tabs.indexOf(detail) == -1
    assert window.tabs.indexOf(summary) == -1


def _column_content_width(tree, column):
    """The content minimum of a column: widest cell or header plus padding."""
    metrics = tree.fontMetrics()
    width = metrics.horizontalAdvance(tree.headerItem().text(column))
    iterator = QTreeWidgetItemIterator(tree)
    while iterator.value() is not None:
        width = max(width, metrics.horizontalAdvance(iterator.value().text(column)))
        iterator += 1
    return width + ColumnWidths.CELL_PADDING


def _tree_row_count(tree):
    """The number of all rows in the tree, including children."""
    count = 0
    iterator = QTreeWidgetItemIterator(tree)
    while iterator.value() is not None:
        count += 1
        iterator += 1
    return count


def test_summary_columns_are_content_fitted_and_do_not_stretch(window, qtbot, qapp):
    """Columns fit their content plus padding; extra window width stays empty."""
    screen, _direct_row, _indirect_row = _make_summary_screen(window, qtbot)
    screen.show()
    screen.column_widths.refresh_layout()
    qapp.processEvents()
    header = screen.tree.header()

    assert header.sectionResizeMode(0) == QHeaderView.Interactive
    for column in range(header.count()):
        assert header.sectionSize(column) >= _column_content_width(
            screen.tree, column
        )

    grand_column = header.count() - 1
    fitted = header.sectionSize(grand_column)
    screen.resize(2400, 900)
    qapp.processEvents()

    # no column absorbs the extra width; the right side stays empty
    assert header.sectionSize(grand_column) == fitted
    assert sum(header.sectionSize(c) for c in range(header.count())) < header.width()

    # a dragged width survives a projection rebuild
    header.resizeSection(1, header.sectionSize(1) + 80)
    qapp.processEvents()
    dragged = header.sectionSize(1)
    screen.hide_cost_types_switch.setChecked(True)
    qapp.processEvents()
    assert header.sectionSize(1) >= dragged


def test_summary_phase_collapse_removes_detail_columns_and_restores(window, qtbot):
    """A band toggle collapses a phase to its Total column and back."""
    screen, direct_row, _indirect_row = _make_summary_screen(window, qtbot)
    before = _stored_costs(window, screen.project)
    full_headers = tree_headers(screen.tree)
    assert full_headers == [
        "Cost type / CBS element", "A", "Total", "A", "Total", "Grand total",
    ]

    screen.group_band.group_clicked.emit(0)

    assert tree_headers(screen.tree) == [
        "Cost type / CBS element", "Total", "A", "Total", "Grand total",
    ]
    direct_group = screen._row_items[("cost-type", "direct")]
    assert direct_group.text(1) == "SFr. 10"  # the collapsed phase's Total
    assert direct_group.text(2) == "-"
    assert screen._row_items[("grand-total", None)].text(4) == "SFr. 30"
    assert _stored_costs(window, screen.project) == before

    screen.group_band.group_clicked.emit(0)

    assert tree_headers(screen.tree) == full_headers
    assert screen._row_items[("cbs", direct_row)].text(5) == "SFr. 10"

    # opening a project resets the session-only collapse state
    screen.group_band.group_clicked.emit(0)
    assert len(tree_headers(screen.tree)) == 5
    screen.open_project(screen.project)
    assert tree_headers(screen.tree) == full_headers


def test_summary_copy_places_html_and_tsv_on_the_clipboard(window, qtbot, qapp):
    """Copy puts numeric cells with format attributes and TSV on the clipboard."""
    screen, _direct_row, _indirect_row = _make_summary_screen(window, qtbot)

    screen.copy_table()

    clipboard = QGuiApplication.clipboard()
    text = clipboard.text()
    lines = text.rstrip("\n").split("\n")
    assert lines[0].split("\t") == ["", "Planning", "", "Execution", "", ""]
    assert lines[1].split("\t") == tree_headers(screen.tree)
    assert len(lines) == 2 + _tree_row_count(screen.tree)
    # amounts transfer as symbol-free numbers, dashes stay text
    assert lines[-1].split("\t") == [
        "Grand total", "10", "10", "20", "20", "30",
    ]
    assert "SFr." not in text
    assert "-" in lines[2].split("\t")

    html = clipboard.mimeData().html()
    assert html.startswith(
        '<table xmlns:x="urn:schemas-microsoft-com:office:excel">'
    )
    assert html.endswith("</table>")
    assert '<th rowspan="2">Cost type / CBS element</th>' in html
    assert '<th colspan="2">Planning</th>' in html
    assert '<th colspan="2">Execution</th>' in html
    assert '<th colspan="1"></th>' in html  # the uncovered Grand total column
    # amount cells carry the invariant value and the format attributes;
    # the currency lives in the format code, not in the cell text
    assert 'sdval="30"' in html
    assert 'x:num="30"' in html
    assert 'sdnum="1033;0;&quot;SFr. &quot;#,##0"' in html
    assert "style='mso-number-format:\"\\\"SFr. \\\"#,##0\"'" in html
    assert ">30</td>" in html
    assert "<td>SFr." not in html
    assert "<td>-</td>" in html  # dash cells stay text

    # with the phase level hidden the copy has a single header row
    screen.hide_phases_switch.setChecked(True)
    screen.copy_table()
    lines = QGuiApplication.clipboard().text().rstrip("\n").split("\n")
    assert lines[0].split("\t") == ["Cost type / CBS element", "A", "Grand total"]
    assert len(lines) == 1 + _tree_row_count(screen.tree)
    assert "rowspan" not in QGuiApplication.clipboard().mimeData().html()


def test_summary_copy_action_is_wired_in_toolbar_and_edit_menu(window, qtbot):
    """The summary tab offers Copy in the toolbar, Edit menu, and shortcut."""
    project = _make_summary_project(window)
    window.open_cost_summary(project.id)

    action = toolbar_action(window, "Copy")
    assert QKeySequence(QKeySequence.StandardKey.Copy) in action.shortcuts()
    assert any(
        candidate is action and candidate.isEnabled()
        for candidate in window.menu_edit.actions()
    )

    trigger_action(window, "Copy")

    assert "Grand total" in QGuiApplication.clipboard().text()


def test_summary_copy_follows_the_active_locale(window, qtbot, qapp):
    """Copy uses the active language's decimal separator and locale id."""
    from pinke.i18n import GERMAN, set_language

    screen, _direct_row, _indirect_row = _make_summary_screen(window, qtbot)
    item = window.storage.add_line_item(screen.project.id, "frac", 1, 10.5, "11")
    phase = window.storage.list_phases(screen.project.id)[0]
    subproject = window.storage.list_subprojects(screen.project.id)[0]
    window.storage.set_allocations(item.id, [(phase.id, subproject.id, 1)])
    screen.refresh()

    set_language(GERMAN)
    screen.copy_table()

    text = QGuiApplication.clipboard().text()
    html = QGuiApplication.clipboard().mimeData().html()
    # the fractional item sums with the existing direct item to 20.5
    assert "20,5" in text  # German decimal separator, no grouping, no symbol
    assert "SFr." not in text
    assert 'sdval="20.5"' in html  # locale-independent value
    assert 'sdnum="1031;0;' in html  # German MS locale id


def test_summary_rounding_option_rounds_to_preference_multiple(window, qtbot):
    """The option rounds cells to the preference multiple; totals sum them."""
    from pinke.i18n import ROUNDING_SETTING_KEY

    screen, _direct_row, _indirect_row = _make_summary_screen(window, qtbot)
    item = window.storage.add_line_item(screen.project.id, "big", 1, 12300, "11")
    phase = window.storage.list_phases(screen.project.id)[0]
    subproject = window.storage.list_subprojects(screen.project.id)[0]
    window.storage.set_allocations(item.id, [(phase.id, subproject.id, 1)])
    screen.refresh()

    screen.rounding_switch.setChecked(True)

    direct_group = screen._row_items[("cost-type", "direct")]
    # Planning/A detail: 10 + 12300 = 12310 rounds to 10000; Execution/A: 20 -> 0
    assert direct_group.text(1) == "SFr. 10,000"
    assert direct_group.text(2) == "SFr. 10,000"  # Planning total
    assert direct_group.text(3) == "-"
    assert direct_group.text(4) == "SFr. 0"  # Execution total
    assert screen._row_items[("grand-total", None)].text(5) == "SFr. 10,000"

    # the copy carries the rounded values
    screen.copy_table()
    text = QGuiApplication.clipboard().text()
    assert "10000" in text
    assert "12310" not in text

    # a changed preference amount applies on the next rebuild
    window.settings.setValue(ROUNDING_SETTING_KEY, 100)
    screen.rounding_switch.setChecked(False)
    screen.rounding_switch.setChecked(True)
    assert screen._row_items[("cost-type", "direct")].text(1) == "SFr. 12,300"

    # unchecking restores the exact values
    screen.rounding_switch.setChecked(False)
    assert screen._row_items[("cost-type", "direct")].text(1) == "SFr. 12,310"


def test_summary_rounding_totals_survive_level_switch_toggles(window, qtbot):
    """Hiding levels sums rounded cells; totals stay put while rounding."""
    screen, _direct_row, _indirect_row = _make_summary_screen(window, qtbot)
    phases = window.storage.list_phases(screen.project.id)
    subproject = window.storage.list_subprojects(screen.project.id)[0]
    extra = (
        ("direct planning", 2600, "11", phases[0].id),
        ("direct execution", 2600, "11", phases[1].id),
        ("indirect planning", 2600, "12", phases[0].id),
    )
    for description, price, code, phase_id in extra:
        item = window.storage.add_line_item(
            screen.project.id, description, 1, price, code
        )
        window.storage.set_allocations(item.id, [(phase_id, subproject.id, 1)])
    screen.refresh()
    screen.rounding_switch.setChecked(True)

    def grand_total() -> str:
        return screen._row_items[("grand-total", None)].text(
            screen._grand_total_column
        )

    # facts: 2610 -> 5000, 2600 -> 5000, 2600 -> 5000, 20 -> 0
    assert grand_total() == "SFr. 15,000"

    screen.hide_phases_switch.setChecked(True)
    assert grand_total() == "SFr. 15,000"
    screen.hide_phases_switch.setChecked(False)

    screen.hide_cost_types_switch.setChecked(True)
    assert grand_total() == "SFr. 15,000"
    screen.hide_phases_switch.setChecked(True)
    assert grand_total() == "SFr. 15,000"
