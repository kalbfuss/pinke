# Design

## Context

`ProjectEditorPanel` (`panels.py`) is the project detail view: a plain
widget whose `QVBoxLayout` (spacing 0, explicit spacers) holds the form, the
`DescriptionField`, the subprojects and phases sections, the error label, and
Save/Delete. `DescriptionField` (`ui_helpers.py`) wraps label+edit in a
vertical `QSplitter` with an empty buffer pane below it; the field is added
with stretch 1, so the buffer shows as a blank gap under the edit, and
dragging the handle only resizes inside the field's allotted height. The
panel sits in the overview's `panel_container` inside a horizontal splitter.

## Goals / Non-Goals

**Goals:** (1) no buffer or spacing between the "Short description" field and
the subprojects/phases sections; (2) normal spacing between the subprojects
and phases sections; (3) enlarging the description field pushes the following
content down; (4) a vertical scrollbar when the view height is insufficient.
**Non-Goals:** the folder panel and the line-item notes field keep the
buffer-mode `DescriptionField`; the section trees keep their fixed heights;
no change to the panel width handling or the overview splitter.

## Decisions

1. `DescriptionField` gains a keyword-only `push_down` mode. In push mode
   there is no splitter and no buffer pane: a `DescriptionDragHandle`
   (6 px strip, `SizeVerCursor`, no focus) at the field's bottom edge emits
   the dragged total height; the field applies it with `setFixedHeight`
   (clamped to `MIN_DESCRIPTION_FIELD_HEIGHT`) and persists it under the
   same settings key. The saved height applies immediately at construction —
   `setFixedHeight` needs no settled geometry, so push mode needs no deferred
   timer. Buffer mode (splitter + buffer + deferred restore) is unchanged.
2. `ProjectEditorPanel` wraps its content widget in a `QScrollArea`
   (`widgetResizable`, horizontal scrollbar off, vertical as needed,
   `NoFrame`, `NoFocus` so the tab order stays on the fields). The content
   layout is exposed as `content_layout` for tests. The description is added
   without stretch (its fixed height pushes the sections below down), the
   subprojects section stays flush under it, `addSpacing(gap)` goes between
   the subprojects button row and the phases label, and a trailing
   `addStretch(1)` keeps spare space at the bottom.
3. Tests: update the flush-layout test (the phases label now follows a
   spacer), rewrite the two project-panel description tests around the drag
   handle (growth moves `subprojects_label` down; the height persists across
   a restart), and add a vertical-scrollbar test at a small window size.

## qt-ui-design notes

Desktop app; layout-only change to an existing screen, so the design
checklist is applied silently: the drag strip's hit target matches the
existing 6 px splitter handles, the scroll area takes no focus (tab order
unchanged), no new colors or typography, no new user-visible strings (no
gettext impact), minimum layout width unchanged.
