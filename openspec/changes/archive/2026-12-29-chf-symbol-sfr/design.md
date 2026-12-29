# Design

One-constant change plus a narrow startup upgrade in `storage.py`:

- `SEED_CURRENCIES` becomes `("CHF", "SFr.", PREFIX)` — prefix position, so
  `format_amount` renders "SFr. 1'234" (the currency token is always separated
  from the amount by a space; the earlier prefix-space fix covers exactly this
  side).
- `_seed_currencies` runs on every startup. After filling an empty table, it
  upgrades an existing CHF row still in the old seed state (empty symbol,
  suffix position) to symbol "SFr." with prefix position; a CHF row with a
  custom symbol or position is user data and is never overwritten. Writes
  happen only when something actually changes, so up-to-date databases stay
  read-only (no history rows).

qt-ui-design skill: locale-aware number formatting is unchanged (the symbol
is a plain token); text expansion is unaffected ("SFr." is shorter than the
code fallback). Non-applicable sections: typography, color tokens, target
sizes, keyboard navigation (no new interactive element).
