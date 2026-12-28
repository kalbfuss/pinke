# Proposal

## Why

Two regressions in the project detail view after `project-panel-push-down-scroll`:

1. The height of the "Short description" field can no longer be adjusted with
   the mouse at its bottom edge: the push-mode drag strip is an invisible
   6 px sliver sitting flush against the "Subprojects" label, with no visual
   grip and no affordance, so the resize interaction is effectively lost.
2. The "Subprojects" and "Project phases" headings sit directly on their
   tables (the panel layout uses spacing 0 there). The gap should match the
   one between the "Short description" label and its text field.

## What Changes

- **`DescriptionDragHandle`** (`ui_helpers.py`): slightly taller (8 px) and
  paints a visible grip line (palette Mid color) with the vertical-resize
  cursor, so the bottom-edge drag is discoverable and grabbable.
- **`ProjectEditorPanel` layout** (`panels.py`): a normal spacer
  (`addSpacing(gap)`, the style default — the same gap as between the
  "Short description" label and its edit) between each section label and its
  tree. The sections still sit flush under the description field, and the
  normal gap between the two sections stays.
- **Tests** (`tests/test_overview.py`): layout indices updated; geometric
  assertion that label→tree gap equals description-label→edit gap; drag
  tests unchanged in spirit (handle center).

## Capabilities

### New Capabilities
(none)

### Modified Capabilities
- `project-management`: the description field's bottom edge is a visible drag
  grip again; section labels are separated from their trees by the same gap
  as the "Short description" label from its text field.

## Impact

- `src/pinke/ui_helpers.py`, `src/pinke/panels.py`, `tests/test_overview.py`,
  `openspec/specs/project-management/spec.md`.
