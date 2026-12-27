# Design

## Context

`CbsCodeCombo` keeps the selected code in `_current_code`, tracked
separately from the model rows, because the model shows only one level of
the template. But a non-editable `QComboBox` displays the text of its
current *model row*: when the selected code is not in the shown level
(current index -1), the closed field renders empty. `show_new()` currently
pre-selects the first leaf, so even new entries never show an empty field.

## Goals / Non-Goals

**Goals:** the picker field shows the CBS code of an existing line item
when the panel opens (code plus localized title, like the list rows); the
field is empty only for new entries; the dropdown still opens at the first
level only; picking still happens through the dropdown/search, not by
typing into the field.

**Non-Goals:** changing validation (empty code still rejected on save),
the drill-down/search behavior, or the model API (`current_code()` stays
the source of truth for the selected code).

## Decisions

1. **Editable combo with a read-only line edit.** `setEditable(True)` plus
   `lineEdit().setReadOnly(True)` decouples the field's display text from
   the model: the line edit can show any code while the popup model holds
   only the current level. The user cannot type into the closed field —
   picking happens in the dropdown (drill-down or popup search), as before.
2. **`_display_text()`** renders the selected code as its localized label
   (`localized_entry_label`), or the raw code for an unknown legacy code,
   or "" when nothing is selected. `set_current_code()` sets the model
   index (when the code is in the shown level) and the line edit text;
   `_populate()` restores the line edit text after every model rebuild, so
   opening/closing the dropdown never blanks the field.
3. **`show_new()` leaves the code empty** (`set_entries()` already resets
   `_current_code` to None; the first-leaf pre-selection is removed). A new
   item saved without a picked code fails with "CBS code must not be empty".
4. **Tests:** saves of new items pick a code first (`_select_code("011")` or
   via the popup search); new tests assert the field text for an existing
   item (code visible although the model shows the first level) and the empty
   field for a new item.

## Risks / Mitigations

- `QComboBox.clear()` may reset an editable combo's line edit; mitigated by
  restoring the text in `_populate()` and `set_current_code()`.
- Offscreen rendering of the editable combo is exercised by the panel
  tests through `lineEdit().text()`.
