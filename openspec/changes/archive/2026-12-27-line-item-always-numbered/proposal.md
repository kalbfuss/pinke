# Proposal

## Why

Line items are only numbered when their CBS entry has several items; a
single item shows the plain code. The numbering should instead run through
all line items of an entry: every item gets a consecutive number starting at
1, displayed with two digits in the table (`01`, `02`, ...), so a single
item shows `<code>.01` as well.

## What Changes

- **Always number:** in `cbs.py` `cost_tree()`, the `numbered = len > 1`
  special case is removed; every direct line item of an entry gets the
  display code `<code>.<nn>` with the consecutive number (starting at 1)
  formatted as two digits (`f"{code}.{index:02d}"`).

## Capabilities

### New Capabilities
(none)

### Modified Capabilities
- `line-item-estimation`: "Number and mark line items in the CBS
  hierarchy" — all line items of an entry are numbered consecutively from
  1, displayed as two digits, including a single item (`<code>.01`).

## Impact

- `src/pinke/cbs.py`: `cost_tree()` always numbers; docstring.
- `tests/test_cbs.py`, `tests/test_project_detail.py`: single-item display
  codes now carry `.01`.
- Spec `line-item-estimation` updated.
