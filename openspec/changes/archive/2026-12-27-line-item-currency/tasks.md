# Tasks

## 1. Models, validation, cbs

- [x] 1.1 `models.py`: `LineItem.currency_code`/`total_default`, `ExchangeRate` model, `convert_to_default()`, `converted_total()`, `project_total()` over converted totals.
- [x] 1.2 `validation.py`: replace `require_non_negative_price` with sign-agnostic `require_price`; add `require_positive_rate()`.
- [x] 1.3 `cbs.py`: `cost_tree` aggregates `converted_total` (incl. synthetic nodes).

## 2. Storage

- [x] 2.1 `exchange_rates` table (versioned, orders, snapshot coverage), `line_items.currency_code`/`total_default` columns + `_migrate` + `_backfill_item_currencies`.
- [x] 2.2 `ExchangeRate` model mapping, `exchange_rates_for_project()`, `used_foreign_currencies()`, `set_exchange_rate()` with validation + recompute.
- [x] 2.3 Rate ensure/prune in `add_line_item`/`update_line_item`/`delete_line_item` (currency param, default = project currency, recompute `total_default`).
- [x] 2.4 `update_project`: convert rate table on primary-currency change and recompute all `total_default`; `delete_currency` also rejects line-item/rate usage; `_clone_project` copies rates.
- [x] 2.5 `undo.py`: register `set_exchange_rate` in `MUTATING_METHODS`.

## 3. UI

- [x] 3.1 `ui_columns.py` + `i18n.py`: new item columns `currency`, `total_default`; declare the new header msgid.
- [x] 3.2 `ui_trees.py`: `set_tree_cells` supports per-cell `(value, currency)`.
- [x] 3.3 `panels.py`: currency combo in `LineItemEditorPanel` (shared fill helper), `field_values()` gains `currency_code`.
- [x] 3.4 `project_detail.py`: render the new columns (item rows: both totals; entry rows: converted aggregate), pass currency in the save path.
- [x] 3.5 New `exchange_rates.py` screen + `app.py` wiring (`_rate_tabs`, toolbar action, tab lifecycle/refresh/retranslate).

## 4. Tests

- [x] 4.1 Storage tests: currency default, rate row create/prune, conversion buy/sell incl. credit, rate edit recompute, default-currency change conversion, delete-currency protection, clone, undo, backfill on old DB.
- [x] 4.2 UI tests: panel currency field, tree columns (both totals), exchange-rates tab open/edit, toolbar label; update existing column-index expectations.
- [x] 4.3 Run touched test modules, then the full suite.

## 5. i18n, specs, archive, commit

- [x] 5.1 New msgids into pot/de po, compile `.mo`.
- [x] 5.2 Sync delta specs into `openspec/specs/`, validate, archive the change, one commit.
