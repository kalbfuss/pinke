# Proposal

## Why

After a drag'n'drop reorder of the subprojects list, the position numbers in
the "No." column still travel with their rows (e.g. "02", "03", "01"); they
are only renumbered after Save reloads the panel. The list should show the
new positions immediately.

## What Changes

- **`ProjectEditorPanel._on_subprojects_reordered`** (`panels.py`): after a
  drag, each visible row's number is rewritten to its current list index
  ("01", "02", …). The stored positions remain pending until the panel's
  Save (unchanged, per the earlier requirement).
- **Tests:** the drag-reorder tests now assert the numbers follow the new
  list order immediately after the drag (and after Save).

## Capabilities

### New Capabilities
(none)

### Modified Capabilities
- `project-management`: "Create and list subprojects in the project detail
  view" — the drag'n'drop scenario now requires that the list's position
  numbers update immediately to the dragged order; storage still happens on
  Save.

## Impact

- `src/pinke/panels.py` (renumber in `_on_subprojects_reordered`),
  `tests/test_overview.py` (assertions). Full suite: 403 passed.
