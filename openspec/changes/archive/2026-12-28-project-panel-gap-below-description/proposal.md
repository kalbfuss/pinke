# Proposal

## Why

In the rebuilt project detail view, the "Subprojects" heading sits flush
directly under the drag grip at the bottom edge of the "Short description"
editor. The two are too close visually; a normal gap should separate them.

## What Changes

- **`ProjectEditorPanel._assemble_layout`** (`panels.py`): insert the
  panel's normal spacer (`addSpacing(gap)`, the style default) between the
  description field and the subprojects label. The gap between each section
  label and its tree, and between the two sections, stays as is.
- **Tests** (`tests/test_overview.py`): the flush test becomes a gap test
  (layout indices shift by one; geometric assertion that the label sits one
  standard gap below the field's bottom edge, equal to the label→tree gap);
  the structure test's indices shift accordingly.
- **Spec:** the subprojects requirement and the rebuilt-structure requirement
  are MODIFIED from "flush under the field" to "normal gap under the
  field's bottom edge".

## Capabilities

### New Capabilities
(none)

### Modified Capabilities
- `project-management`: a normal gap separates the bottom edge (drag grip) of
  the "Short description" editor from the "Subprojects" label in the project
  detail view.

## Impact

- `src/pinke/panels.py`, `tests/test_overview.py`,
  `openspec/specs/project-management/spec.md`.
