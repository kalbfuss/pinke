# Proposal

## Why

Line items are currently always entered in the project's primary currency,
so mixed-currency estimates are impossible: a supplier quoting in EUR cannot
be captured in a CHF project without manual conversion. Users need a per-line
currency, a per-project exchange-rate table (buy/sell prices against the
project currency), and the project total aggregated exclusively in the
project currency. Credits (negative amounts) must convert at the sell
price, costs at the buy price.

## What Changes

- **Line-item currency field:** every line item gets a currency (picker in
  the line-item panel listing the configured currencies, defaulting to the
  project's primary currency). Negative unit prices become allowed so credits
  (Gutschriften, negative totals) can be entered.
- **Exchange-rate table per project:** stored in a new `exchange_rates` table
  (`project_id`, `currency_code`, `buy_price`, `sell_price`). A row is created
  automatically when a line item uses a currency other than the project's
  default (initial rate 1.0/1.0); rows for currencies no longer used are
  removed. The table contains only currencies actually used by the project's
  line items (never the default currency itself, whose implicit rate is 1).
- **Exchange-rates tab:** a new "Exchange rates" toolbar action on the
  project detail tab opens the project's rate table in its own closable tab,
  where buy/sell prices are edited directly in the table.
- **Automatic conversion on default-currency change:** when the project's
  primary currency changes, all stored rates are converted to the new
  default (`new = old / rate_of_new_default_in_old`) and every line item's
  converted total is recomputed.
- **Conversion rule:** positive line totals (costs) convert with the buy
  price, negative totals (credits) with the sell price. The converted value
  is stored in an additional `total_default` field on the line item.
- **Display:** the line-item tree gains Currency and "Total in default
  currency" columns; item rows show their total in the item's currency and in
  the project currency. Aggregation (entry rows, project total, overview
  total) happens exclusively over the default-currency totals.

## Capabilities

### New Capabilities
(none — extends existing capabilities)

### Modified Capabilities
- `currencies`: exchange-rate table per project, buy/sell prices against the
  project currency, automatic conversion on default-currency change, the
  Exchange rates tab, extended delete protection.
- `line-item-estimation`: per-line currency field, negative unit prices
  (credits), buy/sell conversion rule, stored converted total, two total
  columns, aggregation exclusively in the project currency.
- `sqlite-persistence`: new `exchange_rates` table and new `line_items`
  columns (`currency_code`, `total_default`), incl. backfill of existing rows.
- `app-shell`: the project detail toolbar gains the Exchange rates action that
  opens its own tab.
- `undo-redo`: `set_exchange_rate` (and the rate changes caused by
  `update_project`) are undoable.

## Impact

- `src/pinke/models.py`: `LineItem.currency_code`/`total_default`,
  `ExchangeRate`, `convert_to_default()`, `converted_total()`,
  `project_total()` over converted totals.
- `src/pinke/cbs.py`: `cost_tree` aggregates converted totals.
- `src/pinke/validation.py`: unit price may be negative (credit); new
  positive-rate rule.
- `src/pinke/storage.py`: `exchange_rates` table + versioning orders, new
  `line_items` columns with migration/backfill, rate ensure/prune/convert
  helpers, `exchange_rates_for_project()`, `set_exchange_rate()`,
  currency-aware add/update/delete line item, `update_project` rate
  conversion, `delete_currency` extended, clone copies rates.
- `src/pinke/undo.py`: register `set_exchange_rate`.
- `src/pinke/ui_columns.py`, `src/pinke/ui_trees.py`: new item columns,
  per-cell currency in `set_tree_cells`.
- `src/pinke/panels.py`: currency picker in the line-item panel.
- `src/pinke/project_detail.py`: new columns/rows rendering, currency in the
  save path.
- `src/pinke/exchange_rates.py` (new): the exchange-rates tab screen.
- `src/pinke/app.py`: toolbar action, `_rate_tabs` registry, tab lifecycle.
- `tests/`, `src/pinke/locale/` (new msgids), specs as listed above.
