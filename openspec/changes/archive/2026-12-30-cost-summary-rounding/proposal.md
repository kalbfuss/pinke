# Proposal

## Why

Reported cost summaries often need to be presented in rounded figures
(e.g. for a board presentation), but the summary currently shows exact
amounts only. Rounding must keep the pivot internally consistent: every
reported number a multiple of the rounding amount, and all totals exactly
the sums of the rounded cells.

## What Changes

- The cost-summary screen gains a "Round amounts" option (checkbox next
  to the level switches, session state like them). When active, every
  reported amount is rounded to the nearest multiple of the rounding
  amount (commercial rounding: halves away from zero, so 2500 rounds to
  5000 and -2500 to -5000).
- The rounding amount is configurable in the Preferences dialog (General
  tab, "Rounding amount" spin box), persisted to QSettings, default
  5000, currency-independent (one plain number applied to the
  project-currency amounts).
- Totals are computed as the sums of the rounded cells (decided with the
  user): phase totals, row totals, column totals, and the grand total
  always equal the sum of the displayed rounded details, and are
  themselves multiples of the rounding amount. Aggregation across hidden
  levels happens before rounding.
- The clipboard copy transfers the rounded values like any displayed
  values.

## Capabilities

### New Capabilities

- None.

### Modified Capabilities

- `project-cost-summary`: one added requirement — rounding option with a
  configurable, currency-independent rounding amount (default 5000) and
  totals that sum the rounded cells.

## Impact

- `src/pinke/cost_summary.py` (optional `rounding` parameter on
  `CostSummaryModel.project`).
- `src/pinke/cost_summary_screen.py` (rounding checkbox, preference read).
- `src/pinke/i18n.py` (rounding setting key, default, resolver).
- `src/pinke/dialogs.py` (Preferences dialog spin box + persistence).
- `tests/test_cost_summary.py`, `tests/test_cost_summary_screen.py`,
  `tests/test_dialogs.py`, `tests/test_i18n.py`.
- gettext catalogs (`Round amounts`, `Rounding amount` msgids + German
  translations, recompiled `.mo`).
- `openspec/specs/project-cost-summary/spec.md`.
