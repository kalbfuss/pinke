# Proposal

## Why

Subprojects currently have no stored order (the displayed number is derived
from row ids), the subprojects table shows a Description column, and creation
happens through a toolbar action opening a side panel. The subproject section
should behave like the rest of the app's ordered lists: a persisted
`position` attribute (auto-assigned in list order), a compact table showing
only Position (two digits) and Name, Add/Delete buttons directly on the
table (Add opens a dialog), drag'n'drop reordering in the list, and the
panel's Save persisting subproject changes first.

## What Changes

- **Data model / storage:** `Subproject` gains `position` (DB column
  `subprojects.position`, auto-migrated + backfilled on old databases in
  creation order, dense 0-based like the other manual orders). Creation
  appends at the end (`_append_position`); `list_subprojects` orders by
  position. New storage methods `delete_subproject` (deletes and renumbers
  the remaining positions densely) and `reorder_subprojects(project_id,
  ordered_ids)` (persists a drag'n'drop order; validates the id set), both
  registered in `UndoableStorage.MUTATING_METHODS`.
- **Subprojects table:** shows only "No." (position + 1, two digits, e.g.
  "01") and "Name" — the Description column is removed from the tree. The
  section (label, tree, Add/Delete buttons) moves into the project detail
  panel of the overview, above the panel's Save/Delete buttons; it is visible
  in edit mode only. The tree supports drag'n'drop (`InternalMove`); the
  new order is kept as a pending change in the panel.
- **Create via dialog:** the Add button opens a modal `SubprojectDialog`
  (Name, Description, OK/Cancel; empty name rejected with an error in the
  dialog) which creates the subproject immediately on OK. The toolbar action
  "Add subproject" and the side `SubprojectEditorPanel` are removed — the
  table's Add button replaces them.
- **Delete:** the Delete button asks for confirmation, deletes the selected
  subproject immediately, and the list renumbers.
- **Save order:** when the project panel's Save is pressed, pending
  subproject changes (the drag'n'drop order) are stored FIRST via
  `reorder_subprojects`, then the project itself is saved.
- **i18n:** new msgids "Delete subproject", 'Delete the subproject "{label}"?',
  "select a subproject first", "invalid subproject order".

## Capabilities

### New Capabilities
(none)

### Modified Capabilities
- `project-management`: "Create and list subprojects in the project detail
  view" — table columns reduced to No./Name, Add/Delete buttons on the
  table above Save/Delete, Add opens a dialog, drag'n'drop reordering,
  Save persists subproject changes first.
- `sqlite-persistence`: "Persist subprojects" — position column, delete
  with renumbering, reorder.

## Impact

- `src/pinke/models.py`, `src/pinke/storage.py` (position column, backfill,
  delete/reorder methods, ordering), `src/pinke/undo.py`.
- `src/pinke/panels.py` (subprojects section inside `ProjectEditorPanel`
  with 2-column drag'n'drop tree + Add/Delete buttons + pending order;
  `SubprojectEditorPanel` removed), `src/pinke/dialogs.py`
  (`SubprojectDialog`), `src/pinke/overview.py` (pane/panel wiring removed,
  dialog + delete handlers, Save persists subproject order first),
  `src/pinke/app.py` (toolbar action removed).
- `src/pinke/locale/`: new msgids + German.
- Tests: storage positions/delete/reorder/backfill, versioning, undo,
  overview UI (dialog create, delete, drag reorder + Save-first), dialog
  tests, toolbar label lists.
- Specs `project-management`, `sqlite-persistence` updated.
