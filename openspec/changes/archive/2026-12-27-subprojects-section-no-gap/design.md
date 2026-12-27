# Design

## Context

`ProjectEditorPanel`'s main `QVBoxLayout` used the style-default spacing
between every widget, so a gap showed between the "Short description"
(`DescriptionField`) and the "Subprojects" label. `QBoxLayout` spacing is
per-layout, not per-item, so targeted zeroing requires `setSpacing(0)` plus
explicit `addSpacing()` spacers where gaps should remain.

## Goals / Non-Goals

**Goals:** the subprojects label, table, and Add/Edit/Delete row follow the
"Short description" field directly with no gap between them. **Non-Goals:**
no change to the folder panel or other screens; gaps elsewhere in the project
panel (close button/form/description, error label, Save/Delete) stay as
before; the DescriptionField's internal drag buffer is untouched (it is the
resize handle, not a layout gap).

## Decisions

1. `gap = layout.spacing()` captured before `layout.setSpacing(0)`, then
   `addSpacing(gap)` re-inserted after the close-button row, after the form,
   after the subprojects button row, and after the error label. Between the
   description field and the subprojects section there is no spacer.
2. Test asserts `layout.spacing() == 0`, adjacency of
   description → label → tree → button row, and that a spacer item still
   precedes the description. Targeted overview subproject tests 14 passed,
   full suite 410 passed.
