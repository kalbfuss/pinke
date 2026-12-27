# Design

## Context

The subprojects tree in `ProjectEditorPanel` was a `ReorderableTree` with
headers ["No.", "Name"] and default header behavior; subprojects could only
be added and deleted, via `SubprojectDialog` (create only, default size).

## Goals / Non-Goals

**Goals:** first column headed "Pos." showing two-digit positions, its width
fitted to the content with "Name" stretching over the remaining width; an
"Edit" button (and row double-click) opening a prefilled dialog that updates
the subproject immediately (like Delete); the add/edit dialog comfortably
large (min 480x320).

**Non-Goals:** no inline editing in the tree itself, no change to the
pending-reorder/Save flow, no multi-select editing.

## Decisions

1. **Columns:** set `header().setSectionResizeMode(0, ResizeToContents)` and
   `(1, Stretch)` on the subprojects tree right after construction — the tree
   is not managed by `ColumnWidths`, so no conflict with persisted widths.
   Header key "Pos." stays translatable via `retranslate_tree` (declared in
   `i18n._declare_variable_msgids`).
2. **Edit flow:** mirrors `_delete_subproject`: read the selected row's id
   (`selected_subproject_id`), look the subproject up, require a selection
   ("select a subproject first"), open `SubprojectDialog(..., subproject=…)`.
   The dialog prefills name/description, titles itself "Edit subproject", and
   `save_subproject` calls the new `Storage.update_subproject` (validated
   non-empty name via the shared `require_non_empty`, description stripped,
   id/position untouched) instead of `create_subproject`. Registered in
   `MUTATING_METHODS` so edits are undoable. On accept the panel refreshes.
   `itemDoubleClicked` on the subprojects tree is connected to the same
   handler (a real click selects the row first, so the handler sees the
   selection).
3. **Dialog size:** `setMinimumSize(480, 320)` in the dialog constructor.
4. **Tests:** updated header/button assertions (en + de); new tests cover
   resize modes, dialog minimum size, edit via button and via double-click
   (fake `exec` drives `accept`), edit without selection, storage
   `update_subproject` (incl. validation and unknown id), and undo recording.
   Targeted: overview subproject tests 13 passed, storage/undo/i18n 125
   passed; full suite 409 passed.
