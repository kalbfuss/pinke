# Proposal

## Why

In the project costs view the two total columns are confusingly named and the
default column set shows too much: "Total" (the item-currency total) sits where
users expect the project-currency figure, and Qty / Unit price clutter the view.
The exchange-rate table currently occupies a whole tab, although it is a
short, rarely-used edit — a modal dialog fits better and keeps the tab bar
clean. Also, editing rates did not refresh the open project view's Total
column.

## What Changes

- **Column renames in the line-item tree:** the item-currency total column
  is renamed to "Total in local currency"; the converted project-currency
  column is renamed to "Total".
- **Default visibility:** by default only the "Total" column (plus CBS code,
  Description, Details, Currency) is visible; "Qty", "Unit price", and
  "Total in local currency" are hidden by default (still configurable via
  the Columns dialog).
- **Total column refresh:** when the exchange-rate table is adjusted, the
  "Total" column of open project views updates immediately.
- **Exchange rates as a dialog:** the "Exchange rates" toolbar action on the
  project detail tab no longer opens a tab; it opens a modal dialog with the
  same editable buy/sell table. The dedicated tab screen and its tab
  lifecycle wiring are removed.

## Capabilities

### New Capabilities
(none)

### Modified Capabilities
- `line-item-estimation`: "Show both totals in the line-item tree" — column
  names ("Total in local currency" / "Total"), default visible set, and the
  Total column refreshing on exchange-rate changes.
- `currencies`: "Exchange rates tab" is replaced by an "Exchange rates
  dialog" requirement.
- `app-shell`: the project detail toolbar scenario — Exchange rates opens a
  dialog instead of a tab.

## Impact

- `src/pinke/ui_columns.py`: ITEM_COLUMNS labels and DEFAULT_ITEM_COLUMNS.
- `src/pinke/i18n.py`: declare "Total in local currency"; pot/po updated
  ("Total in default currency" and the tab label become obsolete).
- `src/pinke/dialogs.py`: new `ExchangeRatesDialog` (editable buy/sell
  table, immediate save, `rates_changed` signal).
- `src/pinke/exchange_rates.py`: removed (screen replaced by the dialog).
- `src/pinke/app.py`: toolbar action opens the dialog; `_rate_tabs` and the
  tab lifecycle wiring removed; project views refresh on rate changes.
- `tests/test_exchange_rates.py` rewritten for the dialog; column tests updated.
- Specs `line-item-estimation`, `currencies`, `app-shell` updated.
