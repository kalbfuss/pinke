# Design

## Context

`ColumnConfig` opens the modal `ColumnsDialog` from the gear button for both
the overview and the items tree. The request scopes the new popup menu to the
line-item table only; the overview keeps the dialog (`menu_popup=False`).

## Decisions

- New `ColumnsMenu(QMenu)` in `dialogs.py`: a `QWidgetAction` wraps a
  `QListWidget` (checkable items, `InternalMove` drag'n'drop) so the menu
  is literally a menu shown via `popup()` directly under the gear button
  (non-blocking, closes on outside click/Escape). Only registry columns
  are listed — dynamic group columns are not in the registry, so they can
  never appear. The locked column (CBS code) is checked and forced back to
  row 0 after drops and re-checked if toggled; it is not draggable.
- Changes apply immediately (`itemChanged`, `rowsMoved` -> callback with
  `(visible_keys, ordered_keys)`), persisting `...Visible`/`...Order` and
  re-applying order/visibility/widths — the same apply path the dialog uses
  after acceptance (`ColumnConfig._apply_configuration` extracted and shared).
- `ColumnConfig(..., menu_popup=True)` switches the button handler between
  `open_dialog()` and `open_menu()`; the items tree passes True.
- No new user-visible strings (the menu reuses the column label msgids);
  the popup needs no title.

## qt-ui-design skill notes

- §1 Affordance/proximity: the menu opens directly under the clicked button;
  checkmarks and drag handles are the standard controls for this task.
- §1.3 keyboard: the popup list is focusable; Escape closes the menu (QMenu
  default). Tests drive the list model directly (behavior), not pixels.
- §2 WCAG: check state is not colour-only (checkbox glyph); targets are the
  list rows.
- Non-applicable: motion, typography, colour tokens, RTL, AI sections.
