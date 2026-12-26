# Proposal

## Why

The CBS (Kostenstrukturplan) entry view currently only allows adding and deleting entries. Users cannot correct a typo in a code or description, cannot insert an entry at a chosen position, cannot reorder entries, and cannot change an entry's hierarchy level after creation — the parent can only be set once, when adding. For a working Kostenstrukturplan, the entry view must be a real editor: edit, insert, reorder (up/down), and indent/outdent line entries.

## What Changes

- `cbs-hierarchy`: entries gain an explicit, persisted sibling position (`cbs_entries.position`). New requirements: move an entry up/down among its siblings (no-op at the edges, persisted across restarts), indent an entry (becomes the last child of its previous sibling), and outdent an entry (becomes a sibling right after its former parent). Cycles remain rejected via the existing parent validation. The tree-order listing now sorts siblings by position (default order at seed/migration time: by code, so the BKP seed keeps its order).
- `cbs-template-management`: the entry view becomes an editor — each entry row gets actions to edit (loads code, description, and parent into the form; save updates the entry), move up, move down, indent, outdent, and delete. The add form inserts a new entry at any hierarchy position (top level or under a chosen parent).
- `sqlite-persistence`: `cbs_entries` gains a nullable `position` column; the additive startup migration adds it and backfills existing entries with positions in their current (code-based) tree order, so existing plans keep their order. New entries are appended at the end of their sibling group.
- UI: per-row buttons in `CbsEntriesScreen` (Edit, Up, Down, In, Out, Delete); the form switches between "add" and "save" mode.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `cbs-hierarchy`: entries are reorderable via an explicit sibling position, and can be indented/outdented (change of parent) after creation; tree order sorts siblings by position; move/indent/outdent are persisted.
- `cbs-template-management`: the entry list of a template can be edited in place — edit an entry's code/description/parent, insert new entries at any position, reorder and re-level entries from the row actions.
- `sqlite-persistence`: `cbs_entries` gains the `position` column; migration adds the column and backfills positions in the current tree order.

## Impact

- `src/pinke/cbs.py`: `CbsEntry` gains `position: int | None = None`; `sort_entries_tree` sorts siblings by `(position, code, id)` with unpositioned entries last (code order), preserving current behavior when no positions are set.
- `src/pinke/storage.py`: `cbs_entries.position` column; `_backfill_positions()` after migration (existing rows get dense positions in current tree order); `add_entry` appends at the end of its sibling group; new `move_entry(entry_id, direction)`, `indent_entry(entry_id)`, `outdent_entry(entry_id)` with parent validation and position renumbering; `entries_for_template`/`_to_template` use the position-aware tree order.
- `src/pinke/validation.py`: unchanged (existing `require_entry_parent` guards indent/outdent).
- `src/pinke/app.py`: `CbsEntriesScreen` rows get Edit/Up/Down/In/Out/Delete buttons; the form supports an edit mode (pre-filled fields, save via `update_entry`).
- `tests/`: new/updated tests for position ordering, move/indent/outdent (incl. edge no-ops, persistence, cycle safety), migration backfill, and the UI editor.
- Assumptions: "move up/down" reorders within the entry's own sibling group only (cross-level moves are done via indent/outdent); indent makes the entry the last child of its previous sibling, outdent places it directly after its former parent; "insert" means adding a new entry at any hierarchy level via the parent picker, positioned at the end of its sibling group (then movable); editing covers code, description, and parent.
