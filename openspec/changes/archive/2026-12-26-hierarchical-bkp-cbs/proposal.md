# Proposal

## Why

CBS templates (Kostenstrukturpläne) in `pinke` are currently flat lists of entries, and the built-in SIA BKP seed contains only the ten top-level groups. Real cost breakdown structures such as the BKP are trees — main chapter, group, trade, sub-position — as published at https://edict.ch/de/bkp (accessed 2026-12-26): 7 main chapters (0–5, 9), 65 groups, 459 trades, and 386 sub-positions, 917 entries over 4 levels. Without hierarchy, users cannot organize a Kostenstrukturplan by structure, the built-in BKP does not reflect the official code list, and the entry rows of a Kostenstrukturplan are not explicitly left-aligned in the display.

## What Changes

- New capability `cbs-hierarchy`: entries of a CBS template can be organized hierarchically. Each entry may reference an optional parent entry of the same template; cyclic parent references are rejected; deleting a parent promotes its children to the top level; entries are listed in tree order (parents before children, siblings by code) and displayed indented by depth, left-aligned.
- `cbs-template-management`: the built-in SIA BKP template is seeded with the full BKP hierarchy from https://edict.ch/de/bkp (codes such as `2`, `21`, `211`, `211.0` with their official titles and parent links) and is synchronized with this bundled seed on every startup — missing entries are added, seed entries carry the official title and parent, user-added entries are kept. The built-in template remains non-deletable.
- `sqlite-persistence`: the `cbs_entries` table gains a nullable self-reference `parent_id`; the additive startup migration adds the column to existing databases and extends their built-in template with the missing BKP entries.
- UI: the entry editor gets a parent picker (top level plus all entries of the template); the entry list of a Kostenstrukturplan is rendered as an indented tree with left-aligned rows.
- The full BKP seed (917 entries) is bundled as a generated data module (`src/pinke/bkp_seed.py`) transcribed from the edict.ch code list.

## Capabilities

### New Capabilities

- `cbs-hierarchy`: hierarchical organization of CBS template entries — optional parent per entry, cycle prevention, promotion of children on parent deletion, tree-ordered listing, and indented, left-aligned entry rows in the CBS entry view.

### Modified Capabilities

- `cbs-template-management`: the built-in SIA BKP template is seeded with the full BKP hierarchy from edict.ch (not just the top-level groups) and synchronized with the bundled seed on startup.
- `sqlite-persistence`: `cbs_entries` gains the `parent_id` column; the startup migration adds the column and extends the built-in template with the missing BKP seed entries.

## Impact

- `src/pinke/bkp_seed.py` (new): the full BKP code list transcribed from https://edict.ch/de/bkp as `(code, title, parent_code)` tuples — 917 entries over 4 levels.
- `src/pinke/cbs.py`: `CbsEntry` gains `parent_id`; new pure helpers for tree ordering and depth; the top-level-only `SIA_BKP_ENTRIES` seed is replaced by the full `bkp_seed` data.
- `src/pinke/storage.py`: `cbs_entries.parent_id` column (additive migration), parent validation on add/update, tree-ordered `entries_for_template`, seed synchronization of the built-in template on startup, `add_entry`/`update_entry` accept `parent_id`, deleting a parent sets children's `parent_id` to NULL.
- `src/pinke/validation.py`: shared rule for parent references (must exist, same template, no cycles).
- `src/pinke/app.py`: parent spinner in the CBS entry editor; entry list rendered in tree order, indented by depth, with left-aligned text.
- `tests/`: new/updated tests for the seed data, model helpers, validation, storage (hierarchy, cycles, tree order, seed sync, migration), and the UI.
- Assumptions: the BKP position titles are bundled verbatim from edict.ch in the standard's original German wording — they are reference data of the code list, while all app-authored UI text stays English; every entry at any hierarchy level remains a valid CBS code for line items; the built-in template mirrors the bundled seed (seed entries are inserted/updated, extra entries are kept).
