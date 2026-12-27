# Design

## Context

`CbsCodeCombo`'s dropdown is the standard `QComboBox` popup container with a
search field inserted at the top. Qt sizes it to at most `maxVisibleItems`
(default 10) rows; with a broad search result (dozens of leaf codes) the
popup can extend past the main window's bottom edge, and with few rows it
still reserves up to ten.

## Goals / Non-Goals

**Goals:** the popup height matches the number of currently listed entries
(all of them, no inner scrollbar when they fit) plus the search field, and
never extends beyond the application window's bounds (top or bottom).

**Non-Goals:** changing the popup's width, the level/search behavior, or
Qt's choice of opening direction (up/down); the clamp only limits height
and nudges the popup back inside the window if it opened past the top edge.

## Decisions

1. **Content-sized height.** `_populate()` sets
   `setMaxVisibleItems(max(1, row_count))`, so Qt sizes the popup to show
   every listed row (plus the search field) whenever that fits.
2. **Window-bounded clamp.** `_fit_popup_to_window()` runs after every popup
   show (initial open and drill-down re-show via `_open_popup()`) and after
   every `_populate()` while the popup is visible (search edits): it computes
   the main window's global rect (`self.window()`), moves the popup down if
   it opened above the window top, and shrinks its height to the remaining
   space if it would cross the window bottom.
3. **Refactor:** `showPopup()` = reset to first level + populate + `_open_popup()`;
   `_open_popup()` = base `showPopup()` + install search + fit. The drill-down
   branch calls `_open_popup()` instead of the base show so the fit also runs
   there (it must not call the overridden `showPopup()`, which would reset to
   the first level).

## Risks / Mitigations

- Popup geometry is global for the top-level container; `mapToGlobal` is used
  for both window and container so the clamp is correct regardless of the
  window's position.
- Offscreen tests: the popup container exists and is visible after
  `showPopup()` (already relied on by the popup-search test); the height
  assertions run against the real widget geometry.
