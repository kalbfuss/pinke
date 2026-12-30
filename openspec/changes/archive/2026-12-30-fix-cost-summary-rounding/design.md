# Design

## Rounding granularity

The rounding rule decided with the user is: every reported amount is the
nearest multiple of the rounding amount (halves away from zero), and
every total is the sum of the rounded cells it covers. The previous
implementation rounded the *projected* cell values, i.e. after hidden
levels were merged. That made the rounded cells depend on the display
switches: a merged cell was rounded once instead of summing the rounded
base cells, so totals moved when a level was hidden (office-building
example, rounding amount 5000: grand total 7,445,000 expanded vs.
7,450,000 with phases hidden vs. 7,435,000 with cost types hidden).

The fix rounds each base fact once — a fact is keyed by
`(SummaryRowKey, SummaryColumnKey)` and is exactly one detail cell of the
fully expanded view — and then lets all aggregation sum the rounded
facts:

- Default view: unchanged (detail cells are the base facts; groups and
  totals already summed them).
- Hidden levels: a merged cell is the sum of the rounded base cells it
  combines, so it stays a multiple and equals what the expanded view
  showed for those cells.
- Totals: invariant across all switch combinations; the grand total is
  always the sum of the rounded base facts.

Rounding per line item instead of per fact was rejected: the summary
reports fact-level cells, and item-level rounding would make fact cells
deviate from the nearest multiple of their true value for no visible
benefit.

## Float robustness

Facts carry binary float noise from quantity x unit-price products and
currency conversion (observed: 26520.000000000004). With pure float
arithmetic, a true half multiple arriving slightly below the boundary
misrounds (7499.9999999925 -> 5000 instead of 10000). `_round_to_multiple`
therefore snaps the value to six decimal places via `Decimal(repr(value))`
before dividing by the step and rounding half away from zero. Six
decimals is far below any real money precision (cent amounts, rates with
up to six decimals) yet far above binary noise (~1e-12 relative), so the
snap cannot change the outcome for legitimate values.

## Spec sync

Both rounding requirements in `project-cost-summary` are MODIFIED, so the
deterministic CLI merge is not used; the delta is merged into the main
spec by hand and the change is archived under
`openspec/changes/archive/<date>-fix-cost-summary-rounding`.
