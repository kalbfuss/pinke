# Design

## Context

`pinke` is a Python/Kivy app following MVC: model in `src/pinke/models.py` + `src/pinke/cbs.py`, shared rules in `src/pinke/validation.py`, controller in `src/pinke/storage.py` (SQLAlchemy-only), views in `src/pinke/app.py`. The previous change (`hierarchical-bkp-cbs`, archived) made CBS entries a tree via `cbs_entries.parent_id`, listed in tree order with siblings sorted by code, with the full 917-entry BKP seed. The entry view (`CbsEntriesScreen`) currently offers only add (code, description, parent picker) and delete per row; `Storage.update_entry` exists but is not exposed in the UI. See proposal.md for why a full editor is needed.

## Goals / Non-Goals

**Goals:**
- The CBS entry view is a real editor: edit an entry's code/description/parent from its row, insert new entries at any hierarchy position, move entries up/down within their sibling group, and indent/outdent entries (change parent) from the row.
- Reordering and re-leveling are persisted (`cbs_entries.position`) and survive restarts; migration backfills positions so existing plans keep their order.
- Cycle and same-template parent rules keep applying to indent/outdent; line items keep their stored codes.

**Non-Goals:**
- Moving an entry across levels with the up/down buttons (that is what indent/outdent are for); drag-and-drop; multi-select; renaming templates from the entry view (already available); changing the BKP seed itself.
- Reordering by editing codes (codes stay the identity of a position; order is explicit via `position`).

## Decisions

- **Explicit sibling position column.** `cbs_entries` gains nullable `position INTEGER`. Sibling sort key in `sort_entries_tree` becomes `(position if set else +inf, code, id)`: positioned entries first by position, unpositioned ones by code. Fresh seeds and migrated databases have all positions set (backfilled in code-tree order), so the BKP order is preserved; model-level entries without positions keep the old code ordering, so existing model behavior/tests are unaffected.
- **Dense renumbering after structural changes.** `Storage._renumber_positions(template_id)` assigns positions `0..n-1` in tree order after `move_entry`/`indent_entry`/`outdent_entry`. This keeps positions unique and dense, so the sort key never ties within a sibling group. Templates hold at most a few thousand entries — renumbering is trivial.
- **Move up/down = swap with the neighbor in the sibling group.** `move_entry(entry_id, direction)` with `direction` -1 (up) / +1 (down): no-op at the edges. Siblings are taken from `entries_for_template` filtered by the same `parent_id` (contiguous in tree order).
- **Indent/outdent semantics (standard tree editor).** Indent: entry becomes the last child of its previous sibling (no-op if it is the first sibling). Outdent: entry becomes a sibling directly after its former parent (no-op for top-level entries). Both set `parent_id` through `require_entry_parent(..., self_id=entry_id)`, so cycles and foreign parents remain impossible, then renumber positions. To get the intended visual position before renumbering, indent sets the position after the new siblings' max, outdent sets it to the old parent's position + 1.
- **Insert = add at the end of the chosen sibling group.** `add_entry` assigns the new row `position = max(position in template) + 1`, which places it at the end of its sibling group in tree order; the user reorders afterwards with up/down. The add form already has the parent picker from the previous change.
- **Edit in place via the form.** Each entry row gets an Edit button that loads the entry's code, description, and parent into the form and switches the form button to "Save entry" (`self._editing_id`); saving calls the existing `update_entry(entry_id, code, description, parent_id)` (which already validates uniqueness and parent). After saving or adding, the form resets to add mode. Row actions: Edit, Up, Down, In, Out, Delete (text buttons).
- **Seed sync must not clobber order.** `_sync_builtin_template` only sets `position` on entries it inserts (max+1), never updates the position of existing entries; `_backfill_positions` runs after migration and only fills NULL positions (appended in code-tree order after the current max), so user reordering survives restarts.
- **MVC mapping.** `cbs.py`: `CbsEntry.position` + position-aware `sort_entries_tree` (model). `validation.py`: unchanged rules, reused for indent/outdent. `storage.py`: `position` column, migration backfill, `add_entry` append position, `move_entry`/`indent_entry`/`outdent_entry`/`_renumber_positions`, tree-ordered reads (controller). `app.py`: row action buttons + edit mode in the form (view).

## Risks / Trade-offs

- [Risk] Position column changes sibling ordering semantics (code → position) → Mitigation: backfill in code-tree order at migration and seeding, and unpositioned entries still fall back to code order, so nothing visibly changes until the user reorders.
- [Risk] Renumbering on every move could surprise if positions were partially NULL → Mitigation: backfill runs at startup; all storage writes set positions, so NULLs only exist pre-migration.
- [Risk] Indent under previous sibling could surprise if the previous sibling is in another subtree — impossible: siblings share the same parent by definition.
- [Risk] 917-entry BKP list makes per-row buttons heavy → Mitigation: rows are simple BoxLayouts in an existing ScrollView; six small text buttons per row are fine at this scale.

## Migration Plan

- Fresh installs: `cbs_entries` is created with `position`; the BKP seed is inserted in seed order with increasing positions; no action needed.
- Existing installs: `_migrate` adds the `position` column (NULL); `_backfill_positions` then assigns dense positions in current tree order (code-based) per template, preserving the visible order; `_sync_builtin_template` appends missing seed entries at the end of their sibling group. No data loss, no file recreation, no user action.
- Rollback: additive column; older app versions ignore `position` and fall back to code ordering.

## Open Questions

None blocking. Deferrable: whether moving up/down should eventually wrap around at the edges (currently a no-op per spec), and whether the BKP seed order should become user-editable in the built-in template (currently allowed like any template, with sync keeping titles/parents but not order).
