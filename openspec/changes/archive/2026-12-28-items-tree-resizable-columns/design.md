# Design

## Context

`item-table-content-fit-columns` made `stretch_last=False` snap every drag
back to the content minimum and persist nothing, so the items-tree columns
cannot be resized with the mouse (reported bug). The user earlier asked that
users keep the ability to change column widths.

## Decisions

- Content-fit mode becomes resizable while keeping its default layout:
  - `__init__` reads saved widths again (also with `stretch_last=False`);
    without saved widths the header is Interactive from the start
    (`_captured=True`, no stretch capture).
  - `_relayout` content-fit branch sizes every visible column to
    `max(content minimum, persisted width, session override)` — columns
    track the content (never narrower than it) but keep user-set widths.
  - `_on_section_resized`: the last-column skip now applies only in stretch
    mode; in content-fit mode a drag on any visible column is clamped at the
    minimum, recorded in a session override map (covers dynamic group
    columns without a key), persisted via `_save`, then re-laid out. Save
    runs before the relayout so the dragged width survives the layout pass
    (harmless in stretch mode, where the relayout only touches the last
    column, which is not persisted there).
  - `_save` persists all visible columns in content-fit mode (in stretch
    mode the last stays layout-controlled and unpersisted, as before).
  - `_saved_widths` positional validation expects one entry per visible
    column in content-fit mode (last included), one less in stretch mode.
- `project_detail._apply_group_columns` wraps its programmatic
  `setColumnCount`/`resizeSection(110)` calls in `begin_update`/`end_update`,
  so the initial group-column sizes are not mistaken for user drags.
- Persistence: registry columns persist by key under `columns/project-items`
  and are restored on restart; dynamic phase/subproject/"Grand total"
  columns have no stable key, so their dragged widths live for the session
  only (the automatic layout still re-fits them to the content).

## qt-ui-design skill notes

- §1 Affordance/Direct manipulation: draggable header boundaries give immediate
  feedback; the clamp at the content minimum prevents content loss.
- §2 WCAG: no contrast/focus changes; hit targets unchanged.
- Tests assert applied sizes, clamping, persistence and restart behavior
  (behavior), not pixels.
- Non-applicable: motion, typography, colour tokens, RTL, AI sections.
