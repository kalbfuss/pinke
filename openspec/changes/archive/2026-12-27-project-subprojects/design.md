# Design

## Context

`Project` (models.py) has no children besides line items. `ProjectRow`
carries `line_items` / `exchange_rates` relationships with
`cascade="all, delete-orphan"`; new tables are created on old databases by
`Base.metadata.create_all(checkfirst=True)` in `Storage.__init__`, and
versioned rows (`__versioned__ = {}`) get their history table at
`configure_mappers()` time. `snapshot()`/`restore()` iterate
`DATA_ROW_CLASSES` plus the explicit `DELETE_ORDER`/`INSERT_ORDER`/
`UPDATE_ORDER` tuples; `UndoableStorage.MUTATING_METHODS` lists mutating
storage methods for undo/redo. The project detail screen
(`ProjectDetailScreen`) lays out header, total label, a horizontal splitter
(items tree | panel container), error label; its toolbar actions come from
`MainWindow._toolbar_actions`. Editor panels (`EditorPanelBase` subclasses
in panels.py) live in the right panel container and are pure
presentation/input; the screen reads `field_values()` and calls storage.
`FolderEditorPanel` is the closest analog for a Name + Description entity
(its `DescriptionField` height persists under `folderPanel/descriptionHeight`).

## Goals / Non-Goals

**Goals:** subprojects (name required, description optional) belong to a
project, are numbered sequentially within the project (displayed two-digit
`01`, `02`, …, consistent with line-item numbering; computed from list
order so it renumbers after deletions), and can be created in the project
detail view via a toolbar action that opens a Name/Description panel.
The detail view lists them above the items tree. Persisted, versioned,
undoable, cascade-deleted with the project.

**Non-Goals:** no editing or deleting of subprojects in this change (creation
and display only), no line items or totals per subproject, no subproject
nesting, no overview-tree representation, no columns configuration for the
subprojects tree.

## Decisions

1. **Model/storage:** `Subproject(project_id, name, id=None, description="")`.
   `SubprojectRow`: `__tablename__ = "subprojects"`, `__versioned__ = {}`,
   `id`, `project_id` FK `projects.id` ondelete CASCADE, `name`
   (non-null), `description` (server_default ""), `project` relationship;
   `ProjectRow.subprojects` relationship with `cascade="all, delete-orphan"`.
   Add `SubprojectRow` to `DATA_ROW_CLASSES`, `DELETE_ORDER` (before
   `ProjectRow`), `INSERT_ORDER` (after `ProjectRow`), `UPDATE_ORDER`.
   Storage methods: `create_subproject(project_id, name, description="")` —
   `require_non_empty(name, "subproject name")`, project must exist —
   and `list_subprojects(project_id)` ordered by `id` (creation order);
   `_to_subproject` mapper. Register `"create_subproject"` in
   `MUTATING_METHODS`.
2. **Numbering:** derived at display time from `list_subprojects` position
   (`f"{index + 1:02d}"`), not stored — same renumbering semantics as
   line-item numbering.
3. **Detail view layout:** wrap the left side in a vertical `QSplitter`
   (`left_splitter`): top = subprojects tree, bottom = `items_tree`; the
   horizontal `splitter` then holds `left_splitter` and `panel_container`.
   The subprojects tree is a `ConfiguredTree` with headers
   `["No.", "Name", "Description"]`, `setRootIsDecorated(False)`, no edit
   triggers, minimum height so it cannot collapse away; rows carry
   `("subproject", id)` as UserRole data. A `QLabel` "Subprojects" sits above
   it. Refreshed in `refresh()` via `_refresh_subprojects()`.
4. **Create panel:** `SubprojectEditorPanel(EditorPanelBase)` in panels.py,
   constructed with `(storage, settings, parent)` and placed in
   `panel_container` next to the line-item panel (only one visible at a
   time). Fields: Name `QLineEdit`, Description `DescriptionField` with new
   keys `SUBPROJECT_DESCRIPTION_HEIGHT_SETTING_KEY =
   "subprojectPanel/descriptionHeight"` and `DEFAULT_SUBPROJECT_DESCRIPTION_HEIGHT`
   (same default as the folder field). Save + Close buttons (Delete hidden:
   deletion is out of scope). `show_new()` clears the fields; `field_values()`
   returns `{"name", "description"}`. The screen's
   `_save_subproject_panel()` calls `storage.create_subproject(...)`, shows
   `ValidationError` in the panel, and on success refreshes and closes the
   panel. `add_subproject()` (toolbar) hides the line-item panel, shows the
   subproject panel in create mode and the container; `panel_width.watch_panel`
   also watches the new panel.
5. **Toolbar:** `app.py` `_toolbar_actions` for `ProjectDetailScreen` gains
   `(tr("Add subproject"), QStyle.SP_FileIcon, widget.add_subproject)` after
   "Add item".
6. **i18n:** new msgids "Subprojects", "Add subproject", "No.",
   "Subproject name" (placeholder), "subproject name" (validation field,
   declared in `i18n._declare_variable_msgids`); German: "Unterprojekte",
   "Unterprojekt hinzufügen", "Nr.", "Name des Unterprojekts",
   "Unterprojektname". Standard pybabel extract/update/compile flow.
7. **Tests:** storage (create/list order/validation/foreign project/cascade on
   `delete_project`, snapshot+restore roundtrip), versioning
   (`subprojects_version` history rows; add the table to the test's
   `HISTORY_TABLES`), undo (create_subproject recorded), detail view
   (toolbar action opens panel, save creates + list shows `01`/name/description,
   second subproject `02`, empty name shows error, existing subprojects listed
   after open/refresh), i18n msgid coverage, German label test.
