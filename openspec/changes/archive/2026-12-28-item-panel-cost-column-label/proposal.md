# Proposal

## Why

With "Use unit of measure" deactivated, the cost table's input column holds
the direct cost. Its label should say what the column is: "Total" when the
item's currency is the project's currency, "Local total" when it differs.
The entered costs and the grand total should also display with their currency
(appendix in the display only, the editor keeps the raw number), and the grand
total of the entered costs should appear in the last cell of the cost column.

## What Changes

- Line-item panel cost table, quantity/cost column header when the unit of
  measure is deactivated: "Total" if the item's currency equals the project's
  primary currency, otherwise "Local total" (was "Cost in local currency").
- In direct-cost mode, the data-row cost cells display the amount with the
  item's currency appended (via the column delegate's display text; the
  editor value stays the raw number), and the last row's cost cell shows the
  computed grand total of the entered costs, also with the currency.
- Spec scenarios and tests updated.

## Capabilities

### Modified Capabilities
- `line-item-estimation`: direct-cost column label depends on the currency
  match; direct-cost cells display the currency; grand total in the cost
  column's last cell.

## Impact

- `src/pinke/panels.py` (header logic, new cost-column delegate, grand total in
  the totals row)
- `tests/test_project_detail.py`
- No i18n catalog change (reuses the existing "Total" / "Local total" msgids).
