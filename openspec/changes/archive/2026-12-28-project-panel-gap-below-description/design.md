# Design

## Context

`ProjectEditorPanel._assemble_layout` (`panels.py`) places the content with
`setSpacing(0)` and explicit spacers. Between the push-mode description field
and the "Subprojects" label there is currently no spacer (flush), so the drag
grip at the editor's bottom edge touches the heading directly.

## Goals / Non-Goals

**Goals:** a normal gap between the description field's bottom edge (its drag
grip) and the "Subprojects" label. **Non-Goals:** no change to the label→tree
gap, the gap between the two sections, the gaps around form/error/buttons, the
scroll area, or any other screen.

## Decisions

1. Insert `layout.addSpacing(gap)` between `layout.addWidget(self.description)`
   and `layout.addWidget(self.subprojects_label)` in `_assemble_layout`, where
   `gap` is the style-default spacing captured before `setSpacing(0)` — the
   same "normal" gap used everywhere else in the panel (and equal to the
   description label→edit gap inside the field), so the new gap matches by
   construction and is asserted geometrically in the test.
2. Tests: rename the flush test to a gap test; layout indices shift by one
   (spacer at `desc + 1`); assert `subprojects_label.y() - field_bottom`
   equals the description label→edit gap (within 1 px). The structure test's
   indices shift accordingly (description at 4, subprojects label at 6, tree
   at 8, phases label at 11, phases tree at 13, error label at 16).
3. Spec: MODIFIED the subprojects requirement and the rebuilt-structure
   requirement: "flush/no spacing under the field" becomes "normal gap under
   the field's bottom edge (drag grip)".

## qt-ui-design notes

Desktop app, layout-only change: one spacer of the panel's standard spacing;
no new widgets, colors, strings, or focus changes; tab order unchanged.
