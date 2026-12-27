# Design

## Context

Projects already have a primary currency (`projects.currency_code`) and the
app configures currencies globally (`currencies` table, Preferences >
Currencies). Line items (`line_items`: quantity, unit_price, cbs_code, …) are
all in the project currency; `project_total` sums `quantity × unit_price` and
unit prices must be non-negative. The project detail tab shows the items in
a CBS tree (`cost_tree` aggregates subtree totals), and tabs are managed in
`MainWindow` (`_project_tabs`, `_template_tabs`). Storage is SQLAlchemy with
sqlalchemy-history versioning; `_migrate()` adds missing columns
additively and `create_all` creates missing tables, so schema additions are
additive-only. Undo snapshots cover every class in `DATA_ROW_CLASSES`.

## Goals / Non-Goals

**Goals:** per-line currency (default = project currency); per-project
exchange-rate table with buy/sell prices against the project currency,
auto-converted when the primary currency changes; an "Exchange rates" tool
opening the table in its own tab; conversion of costs at the buy price and
credits at the sell price; the converted value stored on the line item; the
items tree showing both totals; aggregation exclusively in the project
currency.

**Non-Goals:** historical rate tracking, rate import, per-entry rates,
changing the CBS machinery beyond the aggregation currency, multi-currency
aggregation on entry rows.

## Decisions

1. **Storage schema (additive).** New versioned table `exchange_rates`
   (`id`, `project_id` FK cascade, `currency_code`, `buy_price`,
   `sell_price`; unique `(project_id, currency_code)`), registered in
   `DATA_ROW_CLASSES` and the DELETE/INSERT/UPDATE orders so undo snapshots
   cover it. `line_items` gains nullable `currency_code` and
   `total_default`; `_migrate()` adds the columns and a new
   `_backfill_item_currencies()` sets currency = project currency and
   `total_default = quantity × unit_price` for existing rows (rate 1).
2. **Converted value stored, not derived on read.** `line_items.total_default`
   holds the converted total (requested "additional field"). It is recomputed
   by the storage on every relevant change (item add/update/delete, rate
   edit, primary-currency change), so reads stay cheap and the value is
   undoable via the snapshot. `models.converted_total(item)` falls back to
   `line_total` when the field is absent so pure-model callers keep working.
3. **Conversion rule in models.** `convert_to_default(amount, buy, sell)` =
   `amount × buy` for `amount >= 0` (costs), `amount × sell` for negative
   amounts (credits). `project_total` and `cost_tree` aggregate
   `converted_total` only — aggregation exclusively in the project currency.
4. **Rate-row lifecycle.** `_ensure_rate_row` creates a missing row with
   buy = sell = 1.0 when an item is saved with a foreign currency;
   `_prune_rate_rows` removes rows whose currency no line item uses and
   which is not the primary currency. `set_exchange_rate` validates: project
   exists, currency configured, currency != primary, currency actually used,
   prices > 0 (`require_positive_rate`).
5. **Primary-currency change converts the table.** In `update_project`, when
   `currency_code` changes: factor = old buy/sell rate of the new primary
   currency (stored row, else 1.0 when it was the old primary, else 1.0
   fallback — documented, since no rate information exists in that case);
   every stored row gets `old / factor`; the new primary's row is deleted;
   the old primary gains a row `1 / factor` when line items still use it;
   all `total_default` values are recomputed. This keeps "price of 1 unit of
   X in the primary currency" meaningful across the change.
6. **Negative unit prices allowed.** `require_non_negative_price` is
   replaced by `require_price` (any number); quantity stays strictly
   positive. This is what makes credits (Gutschrift) enterable.
7. **UI: own tab for the rates.** New module `exchange_rates.py` with
   `ExchangeRatesScreen` (table: Currency, Buy price, Sell price; buy/sell
   cells editable, saved immediately via `set_exchange_rate`, errors shown in
   a label; follows the `CurrenciesTab` pattern). `MainWindow` keeps
   `_rate_tabs` keyed by project id and the project detail toolbar gains
   `(tr("Exchange rates"), ¤ glyph, open tab)`.
8. **Items tree columns.** `ITEM_COLUMNS` appends `currency` and
   `total_default` after the existing columns (Total stays at index 5, so
   existing saved column configs keep working; the new columns appear for
   fresh configs and can be enabled via the gear in saved configs).
   `set_tree_cells` accepts `(value, currency)` tuple cells so the item row
   renders its price/total in the item's currency and `total_default` in the
   project currency. Entry rows aggregate only `total_default`.
9. **Line-item panel** gets a currency combo (same "CODE (symbol)" labels as
   the project panel), defaulting to the project currency in create mode and to
   the item's currency in edit mode.

## qt-ui-design considerations

Applied (desktop, pointer + keyboard): the rates tab is a native QTableWidget
with keyboard-editable cells (Tab/arrows + F2/typing), whole-row selection,
and an error label instead of a modal on invalid input; the toolbar action
keeps the existing glyph-icon + tooltip pattern; all new strings go through
`tr`/`trf` and tolerate 30–40 % translation expansion (labels wrap in the
panel, table columns size to content via the existing width machinery).
Rates are plain numbers (not money amounts), so `format_amount` is not used
for them. Not applicable: motion/animation, semantic color tokens (no custom
painting; the ¤ glyph icon follows the existing glyph pattern), embedded/MCU
sections, RTL icon flipping (¤ is symmetric), AI-UX section.

## Risks / Trade-offs

- Stored `total_default` can theoretically go stale; the storage recomputes it
  on every mutating path that affects it, and undo restores whole snapshots,
  so drift is confined to direct DB edits outside the app.
- When the new primary currency has no stored rate against the old one, the
  conversion factor falls back to 1.0 (documented); users can fix rates in
  the tab afterwards.
- New item columns are hidden for users with a previously saved column
  configuration; they can be enabled via the Columns dialog (existing
  `ColumnConfig` semantics, unchanged).
