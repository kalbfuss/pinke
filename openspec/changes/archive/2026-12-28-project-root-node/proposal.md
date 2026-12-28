# Proposal

## Why

The line-item tree of the project detail view starts directly with the CBS
entry rows, and the header area carries a template name next to the project
title plus a "Total: …" line under it. The tree should show the project
itself as the topmost node (CBS code "Project") with all entries as its
children, and the header should be decluttered: no "Total" line under the
heading and no CBS template name right of it — the project total is visible
on the project node's "Grand total" cell instead.

## What Changes

- `ProjectDetailScreen` builds a root tree row for the bound project:
  CBS code column shows "Project" (translated via the existing ``Project``
  msgid), all CBS entry rows become children of this node, and the node's
  "Grand total" (and phase-group) cells aggregate over all line items.
- The header keeps only the project title: the ``template_label`` (template
  name right of the title) and the ``total_label`` ("Total: …" under the
  heading) are removed from the layout and from ``retranslate``/``refresh``.
- Expand-to-level now counts the project node as level 1 (entries start at
  level 2); selection, collapse, and panel logic treat the project row as
  a plain non-item node.
- Spec scenarios and tests updated; the now-unused "Total: {amount}" msgid is
  dropped from the catalogs.

## Capabilities

### Modified Capabilities
- `line-item-estimation`: hierarchical CBS view gains the project root node;
  the project total is shown on that node; the expand-to-level numbering
  starts at the project node; the detail header shows only the project title.

## Impact

- `src/pinke/project_detail.py` (root row, header cleanup, aggregation)
- `src/pinke/locale/de/LC_MESSAGES/pinke.po` (+ .mo): "Total: {amount}" removed
- `tests/test_project_detail.py`, `tests/test_main_window.py`,
  `tests/test_exchange_rates.py` (tree structure and total assertions)
