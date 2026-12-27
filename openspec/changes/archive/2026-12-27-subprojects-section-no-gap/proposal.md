# Proposal

## Why

In the project detail view, a visible gap (the layout's default spacing)
separates the "Short description" field from the subprojects section below
it. The section should sit flush directly under the field.

## What Changes

- **`ProjectEditorPanel` layout** (`panels.py`): the main layout's spacing is
  set to 0 and the previous style-default gaps are re-added as explicit
  spacers everywhere except around the subprojects section — the
  "Subprojects" label, the table, and the Add/Edit/Delete row directly follow
  the "Short description" field with no gap.
- **Test:** asserts `spacing() == 0`, that label/tree/button-row are the
  immediate successors of the description field, and that a spacer still
  separates the form from the description.

## Capabilities

### New Capabilities
(none)

### Modified Capabilities
- `project-management`: the subprojects section sits flush under the "Short
  description" field with no spacing.

## Impact

- `src/pinke/panels.py`, `tests/test_overview.py`. Targeted overview tests
  14 passed; full suite 410 passed.
