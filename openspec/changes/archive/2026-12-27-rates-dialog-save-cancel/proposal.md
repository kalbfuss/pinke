# Proposal

## Why

The exchange-rates dialog currently saves every cell edit immediately and
only offers a Close button, so there is no way to back out of a batch of edits.
Its size is also whatever the layout hint produces, which can clip the
table. The line-item detail panel shows no computed totals, so the user cannot
see the effect of Qty / Unit price / currency / exchange rate while editing.

## What Changes

- **Exchange-rates dialog gets Save and Cancel buttons.** Cell edits are
  staged in the dialog only; Save validates and stores all edited prices
  (staying open with an error message on invalid input) and Cancel discards
  every edit without touching storage. The dialog is sized so the whole
  table is visible without scrolling.
- **Line-item panel gains two read-only fields:** "Total in local currency"
  and "Total" (project currency). They are not editable and recompute
  whenever Qty, Unit price, the currency, or the project's exchange rates
  change.

## Capabilities

### New Capabilities
(none)

### Modified Capabilities
- `currencies`: the "Exchange rates dialog" requirement — Save/Cancel
  buttons with discard semantics and a content-fitting size.
- `line-item-estimation`: new requirement — read-only "Total in local currency"
  and "Total" fields in the line-item detail panel, live-updated.

## Impact

- `src/pinke/dialogs.py`: `ExchangeRatesDialog` reworked — staged edits,
  `accept()` validates+saves all rows (error label, stays open on failure),
  Save/Cancel button box, `_fit_size()` sizing.
- `src/pinke/storage.py`: new `convert_amount()` helper.
- `src/pinke/panels.py`: read-only total fields in `LineItemEditorPanel` +
  `update_totals()`, wired to Qty/Unit price/currency changes.
- `src/pinke/project_detail.py`: refresh updates the open panel's totals.
- `tests/test_exchange_rates.py` reworked for Save/Cancel and panel totals.
- Specs `currencies`, `line-item-estimation` updated.
