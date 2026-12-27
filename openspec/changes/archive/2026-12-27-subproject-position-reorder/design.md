# Design

## Context

Subprojects (from `project-subprojects`, moved to the overview detail view by
`subprojects-in-overview-detail`) currently have no stored position — the
displayed number is the row index in `list_subprojects` (by id) — and the
overview's panel container holds a "Subprojects" pane (label + 3-column tree)
below the project panel; creation is a toolbar action opening a
`SubprojectEditorPanel` side panel. The app's ordered lists (projects,
folders, CBS entries) store a dense 0-based `position`, append on create via
`_append_position`, renumber via `_renumber_group`, and sort via
`manual_order_key`; the overview tree reorders by drag'n'drop. Dialogs
(`CurrencyDialog` in dialogs.py) follow a form + error label + OK/Cancel
pattern with a `save_*` method that tests can drive via `fake_dialog_exec`.

## Goals / Non-Goals

**Goals:** `Subproject.position` persisted and auto-assigned (append on
create, dense renumber on delete/reorder, backfilled on old DBs in creation
order); the subprojects table shows only position (two digits) and name;
Add/Delete buttons on the subprojects section, placed above the project
panel's Save/Delete buttons; Add opens a modal dialog; drag'n'drop reorders
the list (pending until Save); the panel's Save persists subproject changes
first.

**Non-Goals:** no subproject editing (name/description stay create-only),
no costs per subproject, no change to the overview tree's own drag'n'drop.

## Decisions

1. **Model/storage:** `Subproject.position: int | None = None`;
   `SubprojectRow.position = Column(Integer, nullable=True)` (auto-migrated
   by `_migrate`'s add_column, backfilled by a new
   `_backfill_subproject_positions()` ordering by id — creation order —
   only for NULL positions). `create_subproject` sets
   `position=self._append_position(SubprojectRow, SubprojectRow.project_id,
   project_id)`; `list_subprojects` sorts by `manual_order_key`.
   `delete_subproject(id)` deletes and renumbers the group densely
   (`_renumber_group`), returns False when missing. `reorder_subprojects(
   project_id, ordered_ids)` validates the project exists and the id set is
   exactly the project's subprojects (else `ValidationError`), then assigns
   dense positions in the given order. Both registered in
   `MUTATING_METHODS`.
2. **Panel:** the subprojects section moves INTO `ProjectEditorPanel`,
   between the description field and the error/button row: label
   "Subprojects", a 2-column `ConfiguredTree(["No.", "Name"])` with
   `InternalMove` drag'n'drop (min height 80, max 140 — keeps the
   description drag buffer working), and an Add/Delete button row. Visible
   only in `show_project`; hidden in `show_new`. Display number is
   `f"{position + 1:02d}"`. `rowsMoved` marks a pending order
   (`_pending_order`, read from the tree's UserRole ids);
   `pending_subproject_order()` / `clear_pending_subproject_order()` expose
   it. `refresh_subprojects()` rebuilds from storage and clears the pending
   order. `SubprojectEditorPanel` is deleted.
3. **Dialog:** `SubprojectDialog(storage, project_id, parent)` in dialogs.py,
   mirroring `CurrencyDialog`: window title "Add subproject", Name line edit
   (placeholder "Subproject name"), Description `QPlainTextEdit`, error
   label, OK/Cancel button box; `save_subproject()` validates + creates,
   `accept()` stays open on error. The overview's Add handler runs the dialog
   and refreshes the tree on accept.
4. **Delete:** overview handler: no selection → screen error label
   "select a subproject first"; else `confirm_yes_no("Delete subproject",
   'Delete the subproject "{label}"?')`, then `delete_subproject` +
   `refresh_subprojects`.
5. **Save:** `ProjectListScreen._save_panel` first calls
   `reorder_subprojects(project_id, pending)` when a pending order exists
   (error shown in the panel on failure), then the existing project save.
   The overview's `panel_container` returns to panel + folder_panel only.
6. **Toolbar:** the overview's "Add subproject" action is removed from
   `app.py` (the table's Add button replaces it).
7. **i18n:** new msgids "Delete subproject", 'Delete the subproject
   "{label}"?', "select a subproject first", "invalid subproject order";
   German: "Unterprojekt löschen", "Unterprojekt „{label}“ wirklich
   löschen?", "Zuerst ein Unterprojekt auswählen", "Ungültige
   Unterprojekt-Reihenfolge".
8. **Tests:** storage (positions on create, order, delete renumber, reorder +
   validation, backfill after NULLing positions + reopen), versioning
   (reorder/delete write UPDATE/DELETE), undo (delete + reorder recorded),
   dialog tests (save + validation), overview UI (2-column tree, dialog
   create via `fake_dialog_exec`, delete with patched confirmation, drag
   reorder pending + Save-first ordering, hidden in create mode, German
   labels), `test_main_window.py` toolbar lists lose the action.
