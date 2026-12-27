# Proposal

## Why

The CBS code picker's dropdown has a fixed maximum height (Qt's default of
ten visible rows): with few entries it wastes space or scrolls
unnecessarily, and with many entries (a broad search matches dozens of leaf
codes) the popup can grow past the application window's bottom edge. The
dropdown should size itself to its actual content while staying inside the
main window.

## What Changes

- **Popup height follows the content:** `CbsCodeCombo` sets
  `maxVisibleItems` to the current row count, so the dropdown lists all
  shown entries (level view or search results) without an inner scrollbar
  when they fit.
- **Popup is capped at the application window:** after the popup opens (and
  whenever the shown rows change while it is open — drill-down or search),
  its height is clamped so the popup stays within the main window's bounds.

## Capabilities

### New Capabilities
(none)

### Modified Capabilities
- `line-item-estimation`: "Drill down the CBS code picker level by level" —
  the dropdown's height adapts to the listed entries but never exceeds the
  application window.

## Impact

- `src/pinke/panels.py`: `CbsCodeCombo` — `maxVisibleItems` follows the row
  count, `_fit_popup_to_window()` caps the popup at the window bounds on open,
  drill-down, and search.
- `tests/test_project_detail.py`: popup height fits the content (few rows)
  and stays within the window (many rows).
- Spec `line-item-estimation` updated.
