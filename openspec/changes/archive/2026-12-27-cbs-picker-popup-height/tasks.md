# Tasks

## 1. Content-sized, window-bounded popup height

- [x] 1.1 `panels.py` `CbsCodeCombo`: `maxVisibleItems` follows the row count in `_populate()`; `_fit_popup_to_window()` clamps the popup to the main window; `_open_popup()` used by `showPopup()` and the drill-down branch; re-fit on `_populate()` while the popup is visible.

## 2. Tests

- [x] 2.1 `test_project_detail.py`: popup height grows/shrinks with the listed rows (content-sized) and is capped at the window bounds for a broad search result.
- [x] 2.2 Run touched modules, then the full suite.

## 3. Specs, archive, commit

- [x] 3.1 Sync delta spec (line-item-estimation), validate, archive, one commit.
