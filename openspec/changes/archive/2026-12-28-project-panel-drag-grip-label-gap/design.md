# Design

## Context

`project-panel-push-down-scroll` replaced the project panel's internal
splitter buffer with a push-mode `DescriptionField`: a `DescriptionDragHandle`
(6 px, invisible, `SizeVerCursor`) at the field's bottom edge sets the
field's fixed height. The handle works when hit exactly, but it is invisible
and only 6 px tall at a flush boundary, so users cannot find or grab it — the
mouse-resize at the bottom edge is effectively lost. Separately, the panel
content layout uses `setSpacing(0)` with explicit spacers, and the section
labels ("Subprojects", "Project phases") are followed flush by their trees,
while the "Short description" label is separated from its edit by the style
default spacing inside the field's pane layout.

## Goals / Non-Goals

**Goals:** (1) the description field's bottom edge is a visible, grabbable drag
grip again — restoring mouse height adjustment; (2) each section label is
followed by the same gap before its tree as between the "Short description"
label and its text field. **Non-Goals:** no change to the flush placement of
the sections under the description field, the gap between the two sections, the
push-down behavior, the scroll area, or the buffer-mode fields (folder
panel, line-item notes).

## Decisions

1. `DescriptionDragHandle` gets a new height constant `DRAG_HANDLE_HEIGHT = 8`
   (slightly more forgiving than the 6 px splitter handles) and a `paintEvent`
   that draws a centered 1 px grip line in the palette's Mid color — a
   visible groove like a splitter handle, theme-aware via the palette. The
   `SizeVerCursor` stays. Drag mechanics (press/move/release → `resized`) are
   unchanged and were verified through Qt's real window hit-testing path on xcb.
2. In `ProjectEditorPanel`'s content layout, `layout.addSpacing(gap)` goes
   between `subprojects_label` and `subprojects_tree`, and between
   `phases_label` and `phases_tree`. `gap` is the style-default spacing
   captured before `setSpacing(0)` — exactly the spacing the
   `DescriptionField`'s pane layout uses between its label and its edit, so
   the gaps match by construction (a test asserts the equality geometrically).
3. Tests: the flush-layout test's indices shift by the two new spacers; it
   now also asserts `subprojects_tree.y() - label.bottom() ==
   description.edit.y() - description.label.bottom()` (within 1 px). The drag
   and persistence tests keep using the handle's center and are unaffected.

## qt-ui-design notes

Desktop app; small change to an existing screen. The grip uses the palette
Mid role (theme-aware, no hardcoded color); the strip is a splitter-handle
style inline target (the app already uses 6 px splitter handles), now 8 px
and visibly grooved; cursor feedback on hover; no new user-visible strings
(no gettext impact); tab order unchanged (handle takes no focus).
