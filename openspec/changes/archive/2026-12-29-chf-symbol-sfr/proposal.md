# Proposal: CHF currency symbol is "SFr."

## Problem

The seeded CHF currency has an empty symbol, so amounts fall back to the
3-letter code and read "1'234 CHF". The conventional Swiss symbol is "SFr.", placed before the amount.

## Change

- `SEED_CURRENCIES` in `storage.py` seeds CHF with the symbol `SFr.` placed
  before the amount, so fresh databases list "SFr. 1'234".
- `_seed_currencies` additionally upgrades the CHF row of existing databases
  still in the old seed state (empty symbol, suffix position) to "SFr."
  before the amount; a custom user-set symbol or position is left untouched.
  Runs on every startup but writes only on change.
- Spec wording and tests updated ("100 CHF" becomes "SFr. 100"; the
  no-symbol fallback scenario now uses a user-added currency without a
  symbol).

## Scope

- In scope: the seed constant, the CHF upgrade on startup, currencies spec,
  tests.
- Out of scope: EUR/USD symbols, the amount formatting rules (suffix symbols
  are already separated by a space), exchange rates.
