# Design

## Leaf entries (cbs.py, validation.py)

- New helper `leaf_entry_codes(entries)` in `cbs.py`: the codes of
  entries that have no children (no other entry references them as
  parent). Entry identity follows the existing `_key` convention (database
  id, falling back to object id).
- `require_cbs_code(code, template)` keeps rejecting unknown codes with
  the existing message and additionally rejects codes of entries that
  have children with a new message: "CBS code {code!r} is not a
  lowest-level entry of the project's template". The template's entries
  are read from `template.entries`.
- Storage (`add_line_item`/`update_line_item`) picks the rule up through
  the shared validation; reads never validate, so legacy rows with
  higher-level codes stay readable.

## Hierarchical items view (app.py, ProjectDetailScreen)

- The flat `QTableWidget` is replaced by a `QTreeWidget` with the same
  six columns (registry `ITEM_COLUMNS` unchanged) and the same column
  configuration: `ColumnConfig` already supports trees, so the gear
  button, ColumnsDialog, and the persisted `project-items` keys
  (visibility, order, keyed widths) carry over without migration. The
  header-click `TableSort` is dropped — the tree follows the template's
  hierarchical order (`sort_entries_tree`).
- `refresh()` builds the tree:
  - Visible entries: every entry whose subtree contains at least one
    line item, plus all their ancestors ("entries with costs plus their
    parents"). Entries are nested per the template hierarchy in tree
    order.
  - Entry node cells: `(code, localized title, "", "", "", aggregated)`
    where aggregated is the raw-float sum of `line_total` over all line
    items in the entry's subtree (own items included). Only the Total
    column is aggregated; Qty/Unit price/Details stay empty on entry
    nodes.
  - Line items are child rows of their entry node, ordered by id, with
    cells `(display code, "", details, f"{quantity:g}", unit_price,
    line_total)`. When the entry has more than one item, the display
    code is numbered `<code>.1`, `<code>.2`, ...; a single item shows
    the plain code.
  - Legacy items whose code belongs to a non-leaf entry appear as child
    rows of that entry node and are marked with a warning standard icon
    and a tooltip on the row; items whose code matches no entry at all
    are attached to a synthetic top-level node carrying the raw code.
- Expand/collapse: entry nodes are expanded by default; a session set of
  collapsed entry ids (like the overview's folders) keeps the state
  across refreshes. New toolbar actions Expand all / Collapse all (the
  existing msgids) call `expand_all()`/`collapse_all()` on the tree for
  the project detail tab.
- Selection: selecting an item row opens the detail panel in edit mode
  (as before); selecting an entry node does not open the panel, and the
  toolbar Delete on an entry node shows "select a line item first".
- The total label and project total computation are unchanged.

## Detail panel (app.py, LineItemEditorPanel)

- `_load_codes` fills the combo with the template's lowest-level entries
  only (indented labels as before).
- Edit mode with a legacy higher-level code: the current code is added
  to the combo as an extra entry so it stays selected and visible;
  saving without changing it fails validation with the leaf-rule error,
  prompting the user to pick a lowest-level entry.
- The combo's translated entry labels are refilled on `retranslate()`
  (language switch while the panel is open), keeping the selection.

## i18n

- New msgids: "CBS code {code!r} is not a lowest-level entry of the
  project's template" (validation) and "CBS code is not a lowest-level
  entry" (warning tooltip); German translations added. "Expand all" /
  "Collapse all" already exist.

## Out of scope

- No automatic migration of legacy line items (marked for manual
  reassignment instead).
- No header-click sorting in the hierarchical view.
- No aggregation of quantities on entry nodes (costs only).
- No persistence of the expand/collapse state beyond the session.
