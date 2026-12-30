# Proposal

## Why

The Copy action currently transfers amounts as displayed text including
the currency symbol ("SFr. 10"), so spreadsheet paste yields text cells
that cannot be computed with. Users reprocessing the cost summary in
Excel or LibreOffice Calc need numeric cells plus a number-format
instruction the applications can interpret.

## What Changes

- Amount cells are copied as numbers: the cell text carries the value
  with the active locale's decimal separator, without grouping and
  without the currency symbol, at full precision.
- The HTML format annotates every amount cell with the attributes the
  spreadsheet applications read for numeric cells: `sdval` (invariant
  value) and `sdnum` (locale + format code) — the dialect both
  LibreOffice Calc and Excel write in their own HTML exports — plus
  Excel's `mso-number-format` style and `x:num` value. The currency
  symbol moves from the cell text into the format code (e.g.
  `"SFr. "#,##0`), so pasted cells display the currency while staying
  numeric.
- The tab-separated fallback carries the same symbol-free numbers.
- Label cells, phase header rows, and `-` dash cells are unchanged.

## Capabilities

### New Capabilities

- None.

### Modified Capabilities

- `project-cost-summary`: the "Copy the summary table to the clipboard"
  requirement is modified — amount cells are transferred as numbers with
  spreadsheet-interpretable format attributes instead of displayed text
  with currency symbol.

## Impact

- `src/pinke/cost_summary_screen.py` (raw amount values stored per cell,
  numeric cell rendering in `_table_html`/`_table_tsv`).
- `tests/test_cost_summary_screen.py` (updated copy assertions).
- `openspec/specs/project-cost-summary/spec.md` (modified requirement).
- No new user-visible strings, no storage or model changes.
