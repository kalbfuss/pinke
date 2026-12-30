# Proposal

## Why

The rounding option added in `cost-summary-rounding` misapplies the
rounding rule in two ways:

1. Rounding happens after level aggregation, so hiding a level (phases or
   cost types) merges cells before rounding them. The merged cell is then
   rounded once instead of summing the rounded base cells, and every
   total built from it shifts. On the office-building example the grand
   total reports 7,445,000 in the default view but 7,450,000 with phases
   hidden and 7,435,000 with cost types hidden — the reported totals
   depend on display switches, which contradicts the required
   "totals are the sums of the rounded cells".
2. `_round_to_multiple` uses binary float arithmetic, so conversion or
   quantity/price noise (e.g. 7499.9999999925 for a true 7500) pushes
   exact half multiples across the boundary and misrounds them
   (7500 -> 5000 instead of 10000).

## What Changes

- Rounding moves to the base-fact level: each fact (the detail cell of
  the fully expanded view) is rounded once to the nearest multiple
  (halves away from zero), and all aggregation — hidden levels, cost-type
  groups, phase totals, grand total — sums the rounded base cells. Every
  reported cell stays a multiple of the rounding amount, and every total
  is invariant across level-switch toggles.
- `_round_to_multiple` snaps the value to six decimal places with
  `Decimal` before rounding, so binary float noise cannot move an exact
  half multiple across the boundary.
- The default (fully expanded) view is unchanged: its detail cells are
  exactly the base facts.

## Capabilities

### New Capabilities

- None.

### Modified Capabilities

- `project-cost-summary`: the two rounding requirements are modified —
  rounding applies per base cell before level aggregation, totals are
  invariant across display switches, and rounding is robust to float
  noise at half multiples.

## Impact

- `src/pinke/cost_summary.py` (`_round_to_multiple`,
  `CostSummaryModel.project`).
- `tests/test_cost_summary.py`, `tests/test_cost_summary_screen.py`.
- `openspec/specs/project-cost-summary/spec.md`.
