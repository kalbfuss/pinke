# Design

## Context

`pinke` is a Python/Kivy app following MVC: data and business logic in `src/pinke/models.py` and `src/pinke/cbs.py` (model), shared input rules in `src/pinke/validation.py`, persistence and coordination in `src/pinke/storage.py` (controller, SQLAlchemy-only), and the Kivy screens in `src/pinke/app.py` (view). CBS templates currently store flat entries (`cbs_entries`: template_id, code, description, unique per template), and the built-in "SIA BKP" template is seeded with only the ten top-level groups (`SIA_BKP_ENTRIES` in `cbs.py`). See proposal.md for why hierarchy and the full BKP seed are needed.

## Goals / Non-Goals

**Goals:**
- CBS entries form a tree via an optional parent entry of the same template; cycles are impossible; deleting a parent promotes children to the top level.
- Entries are listed in tree order and the entry rows of a Kostenstrukturplan are displayed left-aligned, indented by depth.
- The built-in SIA BKP template is seeded with the full BKP hierarchy from https://edict.ch/de/bkp (917 entries: 7 main chapters 0–5 and 9, 65 groups, 459 trades, 386 sub-positions; 4 levels, codes `X`, `XX`, `XXX`, `XXX.Y`), and existing databases are synchronized with this seed on startup.
- Migration stays additive: `cbs_entries.parent_id` is added to existing databases; no data is lost.

**Non-Goals:**
- Aggregating or subtotaling project costs by CBS hierarchy level (line items keep plain codes; any entry at any level remains a valid line-item code).
- Restricting line-item codes to leaf entries.
- Translating the BKP position titles: they are bundled verbatim from edict.ch in the standard's original German wording and treated as reference data of the code list; all app-authored UI text remains English.
- Drag-and-drop reordering or moving subtrees in the UI; the parent is chosen from a picker.

## Decisions

- **Hierarchy via self-reference, not code parsing.** `cbs_entries` gains a nullable `parent_id` column referencing `cbs_entries.id`. This keeps hierarchy independent of the code format, so user templates with arbitrary codes (e.g. `A1`, `A1.2`) can also be nested. Alternative considered: deriving the parent from the code string (strip last segment). Rejected — it would only work for BKP-style codes and would make user templates impossible to nest freely.
- **Pure tree helpers in the model layer.** `cbs.py` gains `sort_entries_tree(entries)` (depth-first, siblings ordered by code then id, parents before children) and `entry_depths(entries)` (id → depth). `Storage.entries_for_template` returns the entries in this tree order, so views and the code picker get a stable hierarchical order. For flat templates the order is unchanged (all entries are roots, ordered by code).
- **Parent validation in `validation.py`.** New shared rule `require_entry_parent(parent_id, template, self_id=None)`: parent must be None, or an entry of the same template, and must not be the entry itself or one of its descendants (walk the parent chain; a cycle is rejected). `Storage.add_entry`/`update_entry` accept `parent_id` and call this rule.
- **Deleting a parent promotes children.** `Storage.delete_entry` clears `parent_id` of the entry's children (sets NULL) before deleting the row, instead of cascading a delete. Line items keep their stored codes as plain text (existing rule).
- **Full BKP seed as a bundled data module.** The edict.ch listing (accessed 2026-12-26) is transcribed once into `src/pinke/bkp_seed.py` as `BKP_SEED_ENTRIES: list[tuple[str, str, str | None]]` — `(code, title, parent_code)`, 917 tuples in parents-first order; the parent code is derived from the code position (`211.0` → `211` → `21` → `2`). `SIA_BKP_ENTRIES` is removed in favor of this seed. Keeping the data in code (not fetched at runtime) keeps the app offline and deterministic.
- **Built-in template is synchronized with the seed on startup.** `Storage.__init__` runs `_sync_builtin_template()`: after the additive migration, every seed entry is inserted when its code is missing in the built-in template, and existing seed entries get the official title and `parent_id` refreshed; entries not present in the seed (user additions) are kept. Fresh databases therefore get exactly the edict.ch BKP; older databases converge to it. Parents are linked in a second pass (code → id map) after all rows exist.
- **Migration stays additive via the existing inspector.** `_migrate()` already adds missing columns through Alembic ops; `parent_id` is picked up automatically for older databases. No table is recreated, no rows are rewritten destructively.
- **Left-aligned entry rows in the view.** Kivy's `Label.halign` only takes effect when `text_size` is bound, and defaults to `auto` (single-line text appears centered). The entry rows of a Kostenstrukturplan therefore set `halign="left"` and bind `text_size` to the label width, and are indented by depth with a leading padding (depth × fixed pixels) so the tree structure is visible. Project detail rows keep their current layout.
- **MVC mapping.** `bkp_seed.py` and the extended `cbs.py` (dataclasses + pure tree helpers) are the model; `validation.py` holds the shared parent rule; `storage.py` is the controller (schema, migration, seed sync, CRUD with parent validation, tree-ordered reads); `app.py` only renders the tree (indent + left alignment) and offers the parent picker.

## Risks / Trade-offs

- [Risk] Seed sync overwrites user edits to built-in template entries (description/parent are refreshed from the seed) → Mitigation: documented behavior — the built-in template mirrors the bundled standard; user-added entries (codes not in the seed) are never touched or deleted.
- [Risk] 917 seeded entries make the entry list and code spinner long → Mitigation: both are inside ScrollViews already; the tree indentation makes the structure navigable; no pagination needed at this scale.
- [Risk] `entries_for_template` ordering changes from plain code order to tree order → Mitigation: for flat (parentless) templates the order is identical (roots sorted by code); existing tests keep passing.
- [Risk] Cycle prevention requires walking parent chains on update → Mitigation: templates are small (hundreds of entries), the walk is O(depth); validated centrally in `validation.py` and covered by tests.
- [Risk] SQLite foreign keys are off by default, so `ON DELETE` actions would not fire → Mitigation: `delete_entry` explicitly clears children's `parent_id` in the same transaction; no reliance on FK cascades.

## Migration Plan

- Fresh installs: `Base.metadata.create_all` creates `cbs_entries` with `parent_id`; `_sync_builtin_template` inserts the full 917-entry BKP hierarchy with parent links; done.
- Existing installs (pre-hierarchy databases): on `Storage.__init__`, `_migrate` adds the missing `parent_id` column (existing entries become top-level, NULL), then `_sync_builtin_template` inserts missing BKP entries and refreshes seed entries, linking parents in a second pass. Projects and line items are untouched; the database file is not recreated; no user action required.
- Rollback: the change is additive (new column, new rows in the built-in template); rolling back means ignoring `parent_id` — older app versions simply do not read it.

## Open Questions

None blocking. Deferrable: whether line-item codes should be restricted to leaf entries (currently any entry is valid, per the existing cost-breakdown-structure spec), and whether the BKP seed should later be updated to a newer edition of the code list (the seed module is the single place to replace).
