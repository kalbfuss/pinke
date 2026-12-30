# Design

## Context

See proposal.md. The pivot model (`cost_summary.py`) builds a
`PivotProjection` whose `values` map holds aggregated facts per
row/column cell; `total()` sums those values, so totals automatically
follow whatever the values hold. The screen (`cost_summary_screen.py`)
reprojects on every switch toggle; the preferences dialog persists
number-format settings under `format/*` QSettings keys, resolved by
helpers in `i18n.py` (`resolve_number_format`).

## Goals / Non-Goals

- Goals: rounding as a pure projection concern (no storage writes); totals
  consistent by construction; preference follows the existing
  `format/*` settings pattern; copy transfers rounded values for free
  (it reads the displayed floats).
- Non-Goals: no per-currency rounding amounts, no persistence of the
  option itself (session state like the level switches), no rounding in
  other screens (overview totals, line items stay exact).

## Decisions

### Rounding in the model projection

`CostSummaryModel.project()` gains an optional `rounding: int | None`
parameter. Aggregation across hidden levels happens first (facts combine
into cells), then — when `rounding` is set — each cell value is rounded
to the nearest multiple, halves away from zero
(`floor(abs(v)/step + 0.5) * step`, sign restored). Because `total()`
sums the projection's `values`, every total is automatically the sum of
the rounded cells: additive consistency holds by construction, and each
total is a multiple of the step (sums of multiples). This implements the
user-chosen scheme "Total = Summe der Gerundeten"; the grand total can
therefore deviate from the independently rounded true total by a few
steps — accepted and documented in the spec scenario.

`rounding` is validated (int ≥ 1, bools rejected); `None` leaves the
projection untouched.

### Preference plumbing

- `i18n.py`: `ROUNDING_SETTING_KEY = "format/rounding"`,
  `DEFAULT_ROUNDING = 5000`, and `resolve_rounding_amount(settings)`
  returning an int ≥ 1, falling back to the default on missing,
  malformed, or below-1 values — mirroring `resolve_number_format`.
- `dialogs.py`: the General tab gains a "Rounding amount" `QSpinBox`
  (range 1..1 000 000 000, value from the resolver), a
  `selected_rounding_amount()` getter, and persistence in
  `save_preferences()`.
- `cost_summary_screen.py`: a "Round amounts" `QCheckBox` in the switch
  row (same `_on_switch_toggled` rebuild handler, `retranslate()`
  updates its text). `_rebuild()` passes
  `rounding=resolve_rounding_amount(self.window.settings)` when the
  box is checked, else `None`. Reading the settings on each rebuild
  means a changed preference applies on the next rebuild — including
  the rebuild that `apply_language()` triggers after the preferences
  dialog closes, so no `app.py` changes are needed.

### Rounding mode

Commercial rounding (halves away from zero) matches German-speaking
estimating practice; negative credit amounts round away from zero too
(-2500 → -5000). Float boundaries use the plain
`floor(abs(v)/step + 0.5)` formulation; exact .5 boundaries are exact in
binary floating point for typical steps.

## Risks / Trade-offs

- [Grand total drifts from the rounded true total] → Mitigation: chosen
  scheme (user decision); deviation bounded by half a step per cell and
  documented in the spec.
- [Cells rounding to zero display as `-`] → Mitigation: consistent with
  the existing zero-display rule; their (zero) contribution is included
  in totals.

## Migration Plan

Not applicable (display option + new preference key with default).

## Open Questions

None.
