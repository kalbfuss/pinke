# Tasks

## 1. Leaf-code validation

- [x] Add `leaf_entry_codes()` to cbs.py.
- [x] Enforce the lowest-level rule in `require_cbs_code` with a new
  error message; update validation tests.
- [x] Targeted run: validation and storage tests.

## 2. Hierarchical items tree (app.py)

- [x] Replace the items QTableWidget in ProjectDetailScreen with a
  QTreeWidget using the same ITEM_COLUMNS registry and ColumnConfig
  (existing project-items settings keys); drop the TableSort.
- [x] Build the tree in refresh(): visible entries (costed subtrees plus
  ancestors), entry rows with aggregated subtree Total, line-item child
  rows with numbering `<code>.n` for duplicates, warning icon for legacy
  higher-level codes.
- [x] Expand/collapse: session collapsed-state set, Expand all / Collapse
  all toolbar actions for the project detail tab.
- [x] Selection opens the panel only for item rows; Delete on an entry
  node shows the selection error.
- [x] Targeted run: project detail screen tests.

## 3. Detail panel leaf picker

- [x] Restrict the panel's CBS code combo to lowest-level entries; keep a
  legacy higher-level code as an extra selected entry in edit mode.

## 4. i18n cycle

- [x] pybabel extract/update; add German msgstrs for the new msgids;
  compile both domains; run the catalog test.

## 5. Test migration and new tests

- [x] Migrate line-item fixtures from parent codes to leaf codes across
  the test suite; adapt table tests to the tree (tree helpers).
- [x] New tests: leaf-only validation (add/edit), numbering of duplicate
  codes, aggregation on entry rows, hierarchy visibility (costed entries
  plus parents only), expand/collapse, legacy warning marking, panel
  leaf-only combo.
- [x] Targeted runs per area.

## 6. Verify and finalize

- [x] One full test suite run.
- [x] Visual check of the hierarchical view (Xvfb screenshot).
- [x] Mark tasks complete; `openspec validate --strict line-item-cbs-tree`.
- [x] `openspec archive -y line-item-cbs-tree` (syncs specs).
- [x] Exactly one git commit referencing the change name (never
  `.vibe/skills/`).
