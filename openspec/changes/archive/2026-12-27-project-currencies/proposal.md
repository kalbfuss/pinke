# Proposal

## Why

Cost estimates are currently plain numbers with no currency: the overview
total, the line-item prices, and the project total show bare amounts, and
every project implicitly shares one unspecified currency. Users need to state
each project's primary currency (starting with Swiss francs, euros, and US
dollars), configure the available currencies themselves, and see all cost
figures rendered with the matching currency symbol or code.

## What Changes

- A new `Currency` domain concept: a 3-letter code, an optional currency
  symbol, and whether the symbol is placed before or after the amount.
- Currencies are stored in the SQLite database, seeded on first start with
  CHF (no symbol, code after the amount), EUR ("€" after the amount), and
  USD ("$" before the amount), and are configurable in a new "Currencies"
  tab of the Preferences dialog (add, edit, delete; a currency in use by
  projects cannot be deleted).
- Every project stores its primary currency (default CHF, backfilled for
  existing databases); the project detail panel gains a currency picker.
- All displayed cost figures — the overview Total column, the line-item
  unit prices and totals, and the project total — are formatted with the
  project's currency: the symbol when one is configured (before or after
  the amount as recorded), otherwise the 3-letter code.
- Currency changes go through the recording storage facade, so they are
  undoable like all other data changes.

## Capabilities

### New Capabilities

- `currencies`: configuring currencies, each project's primary currency,
  and currency-aware formatting of all cost figures.

### Modified Capabilities

- None.

## Impact

- `src/pinke/models.py`: `Currency` dataclass, prefix/suffix constants,
  `format_amount` gains an optional currency argument.
- `src/pinke/validation.py`: currency code and symbol-position validation.
- `src/pinke/storage.py`: `CurrencyRow` table, `ProjectRow.currency_code`,
  currency CRUD, seeding, backfill, snapshot/restore integration.
- `src/pinke/undo.py`: currency mutations registered for undo recording.
- `src/pinke/dialogs.py`: new `CurrencyDialog`; `PreferencesDialog` gains a
  "Currencies" tab and takes the storage.
- `src/pinke/app.py`: currency picker in the project panel, currency-aware
  formatting in the overview tree and the project detail screen,
  `_open_preferences` passes the storage.
- `src/pinke/i18n.py` + `src/pinke/locale/`: new msgids, German translations,
  recompiled catalogs (pybabel cycle per AGENTS.md).
- `tests/`: new currency tests; existing amount assertions updated to the
  default CHF format.
