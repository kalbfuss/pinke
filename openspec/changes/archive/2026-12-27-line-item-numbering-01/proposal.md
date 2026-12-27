# Proposal

## Why

Line items sharing a CBS code are numbered `<code>.1`, `<code>.2`, ... —
the first item gets the single-digit suffix "1". The numbering should start
at "01" and ascend with two digits (`<code>.01`, `<code>.02`, ...), so the
item numbers align visually and sort naturally.

## What Changes

- **Zero-padded, 01-based numbering:** in `cbs.py` `cost_tree()`, the
  display code of the n-th item of an entry becomes `<code>.` +
  two-digit number (`f"{code}.{index:02d}"`), so the first item is
  `<code>.01`, the second `<code>.02`, and so on. A single item still shows
  the plain code.

## Capabilities

### New Capabilities
(none)

### Modified Capabilities
- `line-item-estimation`: "Number and mark line items in the CBS
  hierarchy" — numbering is `<code>.01`, `<code>.02`, ...

## Impact

- `src/pinke/cbs.py`: display-code format in `cost_tree()`; docstring.
- `tests/test_cbs.py`, `tests/test_project_detail.py`: expected display
  codes.
- Spec `line-item-estimation` updated.
