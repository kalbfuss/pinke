# Design

## Context

`CbsCodeCombo` (added by `cbs-picker-search-drilldown`) currently filters
via `set_search_text()`, wired to a standalone `QLineEdit` (`code_search`)
placed above the combo in the panel's form. The dropdown itself opens at
the first template level and drills down on click.

## Goals / Non-Goals

**Goals:** the search field is part of the dropdown popup, at its top edge,
above the entry list; it is cleared and focused each time the popup opens;
typing filters the candidate lowest-level entries by code/description
(unchanged matching rules); the hierarchy drill-down keeps working.

**Non-Goals:** changing the filter matching, the level reset on open, the
leaf-only selection rule, or the combo's model API.

## Decisions

1. **Install the field into the popup container.** `showPopup()` resets to
   the first level, repopulates, calls the base `showPopup()`, then
   `_install_popup_search()`: take `self.view().parentWidget()` (the
   combo's popup container), create the `QLineEdit` once, and
   `layout.insertWidget(0, search)` so it sits at the top edge above the
   list. Connect its `textChanged` to `set_search_text`. Clear it and give
   it focus on every open, so each open starts at the first level with an
   empty search.
2. **`hidePopup()` clears the field**, so the next open again starts at the
   first level (the reset also happens in `showPopup()`).
3. **Panel simplification:** the form row goes back to `label + combo`;
   the `code_search` widget, its wiring, and its placeholder handling in
   `retranslate()` are removed. The placeholder msgid "Search CBS codes"
   stays (now set on the popup field; refreshed in `set_entries()` when
   the field already exists, so a language switch while the popup is open
   updates it).
4. **Tests** drive the filter through `combo.popup_search().setText(...)`
   after `showPopup()`, plus model-level `set_search_text()` checks and an
   assertion that the search field is the popup layout's first widget.

## Risks / Mitigations

- The popup container is created lazily by Qt on the first `showPopup()`;
  `view().parentWidget()` is valid after the base `showPopup()` ran — the
  install happens after it. Offscreen tests exercise the same path.
- Reparenting/re-inserting the field on every open is avoided by checking
  `self._popup_search.parent() is container`.
