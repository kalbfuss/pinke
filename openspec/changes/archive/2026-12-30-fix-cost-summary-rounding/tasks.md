# Tasks

- [x] 1. `src/pinke/cost_summary.py`: rewrite `_round_to_multiple` to snap
  the value to six decimals with `Decimal` before rounding half away from
  zero (float-noise robust).
- [x] 2. `src/pinke/cost_summary.py`: move rounding in
  `CostSummaryModel.project()` from the aggregated values to the base
  facts (round each fact before level aggregation); update docstrings.
- [x] 3. Tests: update the hidden-level aggregation test to sum-of-rounded
  base cells; add float-noise half-boundary cases; add a grand-total
  invariance test across hide switches (model and screen level).
- [x] 4. Run targeted tests, then the full suite once.
- [x] 5. Merge the MODIFIED delta into `openspec/specs/project-cost-summary/spec.md`
  by hand, archive the change, and commit everything in one commit
  referencing the change name.
