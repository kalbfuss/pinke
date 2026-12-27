# Tasks

## 1. Rates dialog: Save/Cancel + sizing

- [x] 1.1 `dialogs.py`: stage cell edits (no save on `itemChanged`); `accept()` validates and saves all rows, stays open with error on invalid input, emits `rates_changed` once; Save/Cancel button box; `_fit_size()` so the table fits without scrolling.

## 2. Panel totals

- [x] 2.1 `storage.py`: `convert_amount(project_id, currency_code, amount)`.
- [x] 2.2 `panels.py`: read-only "Total in local currency" / "Total" fields + `update_totals()`, wired to Qty/Unit price/currency changes.
- [x] 2.3 `project_detail.py`: `refresh()` updates the open panel's totals.

## 3. Tests

- [x] 3.1 Rework `test_exchange_rates.py`: Save stores + emits, Cancel discards, invalid Save stays open, dialog fits table; panel total fields live-update and follow rate changes.
- [x] 3.2 Run touched modules, then the full suite.

## 4. Specs, archive, commit

- [x] 4.1 Sync delta specs (currencies, line-item-estimation), validate, archive, one commit.
