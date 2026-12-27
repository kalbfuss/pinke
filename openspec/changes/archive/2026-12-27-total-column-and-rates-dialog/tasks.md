# Tasks

## 1. Columns: rename + default visibility

- [x] 1.1 `ui_columns.py`: `total` → "Total in local currency", `total_default` → "Total"; `DEFAULT_ITEM_COLUMNS` = code, description, details, currency, total_default.
- [x] 1.2 `i18n.py`: declare `tr("Total in local currency")`; refresh pot/po (drop obsolete "Total in default currency" and the tab-label msgid), compile `.mo`.

## 2. Exchange rates as dialog

- [x] 2.1 `dialogs.py`: new `ExchangeRatesDialog` (editable buy/sell table, immediate save, error label, Close button, `rates_changed` signal); delete `src/pinke/exchange_rates.py`.
- [x] 2.2 `app.py`: toolbar action opens the dialog via `exec()`; remove `_rate_tabs`/tab lifecycle wiring; refresh open project detail screens on `rates_changed` and after the dialog closes.

## 3. Tests

- [x] 3.1 Update column header/visibility expectations in `test_project_detail.py` and `test_main_window.py`.
- [x] 3.2 Rewrite `tests/test_exchange_rates.py` for the dialog (no tab opened, rows = used currencies, edit saves + emits, invalid reverts, Total column of the open project updates).
- [x] 3.3 Run touched modules, then the full suite.

## 4. Specs, archive, commit

- [x] 4.1 Sync delta specs (line-item-estimation, currencies, app-shell), validate, archive, one commit.
