# Proposal: line-item-cbs-tree

## Why

Line items are currently assigned to any CBS entry of the project's
template, flatly listed in a table. Cost estimates should be assigned to
lowest-level (leaf) entries only, duplicates of the same code should be
distinguishable, and the template's hierarchy should be visible with
costs aggregated on the higher levels.

## What changes

- **MODIFIES Requirements**: "Add a line item with valid values",
  "Edit an existing line item", "Show the CBS code with each line item",
  "Edit line items in a detail panel" (spec `line-item-estimation`).
- **ADDED Requirements**: "Show line items in a hierarchical CBS view".

- Line items may only be assigned CBS codes of lowest-level (childless)
  entries of the project's template; the rule is enforced in the shared
  validation for both new and edited items.
- The items table becomes a hierarchical tree (QTreeWidget): entry nodes
  show the entries that carry costs plus their ancestors, with the
  subtree's costs aggregated in the Total column; line items appear as
  child rows of their entry.
- When an entry has several line items, their displayed codes are
  numbered `<code>.1`, `<code>.2`, ...; a single item keeps the plain
  code.
- Toolbar Expand all / Collapse all buttons expand or collapse all entry
  nodes (session state, like the overview's folders).
- Legacy line items whose code is not a lowest-level entry remain
  visible at their entry's node, marked with a warning icon; they must be
  reassigned to a lowest-level entry before they can be saved.
- The detail panel's CBS code picker offers only lowest-level entries.
- The column configuration (visibility, order, widths) carries over to
  the tree with the existing `project-items` settings keys.

## Impact

- `src/pinke/cbs.py`: leaf-entry helper.
- `src/pinke/validation.py`: `require_cbs_code` enforces the leaf rule
  with a new error message.
- `src/pinke/app.py`: `ProjectDetailScreen` reworked from QTableWidget to
  a hierarchical tree with aggregation and expand/collapse; panel picker
  restricted to leaf entries; toolbar gains Expand all / Collapse all.
- Header-click sorting of the flat items table is replaced by the
  template's hierarchical order (sorting does not compose with the
  tree structure).
- `src/pinke/locale/`: new msgids for the leaf-rule error and the
  warning tooltip, German translations.
- Tests: line-item fixtures switch from parent codes to leaf codes; new
  tests for the leaf rule, numbering, aggregation, hierarchy, and
  expand/collapse.
