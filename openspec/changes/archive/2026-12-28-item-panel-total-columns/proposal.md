# Proposal

## Why

The cost table of a line item in the detail panel always shows both computed
columns, "Total in local currency" and "Total" (project currency). That is
redundant when the item's currency is the project's currency, and meaningless
when direct costs are entered without a unit of measure. Showing only the
relevant total column makes the table unambiguous and less cluttered.

## What Changes

- In the line-item panel's allocation/cost table (`LineItemPanel.alloc_table`):
  - The "Total in local currency" column is hidden when the item does not use
    a unit of measure (direct costs are entered directly).
  - The project-currency "Total" column is shown only when the item's
    currency differs from the project's primary currency.
  - When the item's currency equals the project's currency, the local-total
    column is labeled just "Total" (single total column).
- The header msgid "Total in local currency" is renamed to "Local total"
  everywhere it appears: the panel table header, the items-tree column
  header, and the i18n catalogs (pot/po/mo, German translation updated).
- Existing tests asserting the old header/always-visible columns are
  updated; new tests cover the visibility/label matrix.

## Capabilities

### Modified Capabilities
- `line-item-estimation`: line-item panel total columns gain state-dependent
  visibility/labels; the items-tree "Total in local currency" column header
  is renamed to "Local total".

## Impact

- `src/pinke/panels.py` (column labels + visibility logic)
- `src/pinke/ui_columns.py`, `src/pinke/i18n.py` (msgid rename)
- `src/pinke/locale/` (pinke.pot, de pinke.po, compiled .mo files)
- `tests/test_exchange_rates.py`, `tests/test_project_detail.py`
