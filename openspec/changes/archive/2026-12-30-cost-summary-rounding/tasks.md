# Tasks

- [x] 1. `src/pinke/i18n.py`: add `ROUNDING_SETTING_KEY`, `DEFAULT_ROUNDING`
  (5000), and `resolve_rounding_amount(settings)` (int ≥ 1, default on
  missing/malformed/below-1).
- [x] 2. `src/pinke/cost_summary.py`: add the optional `rounding` parameter
  to `CostSummaryModel.project()` — round aggregated cell values to the
  nearest multiple (halves away from zero) after level aggregation;
  totals keep summing the projection values.
- [x] 3. `src/pinke/cost_summary_screen.py`: add the "Round amounts"
  checkbox (switch row, rebuild handler, retranslate) and pass the
  resolved preference amount to the projection when checked.
- [x] 4. `src/pinke/dialogs.py`: add the "Rounding amount" spin box to the
  Preferences General tab (resolver value, getter, persistence).
- [x] 5. gettext: extract/update catalogs, add German msgstrs for "Round
  amounts" and "Rounding amount", recompile both domains.
- [x] 6. Tests: model rounding (multiples, halves away from zero,
  aggregate-before-round, totals sum rounded cells, None unchanged) in
  `tests/test_cost_summary.py`; screen option behavior in
  `tests/test_cost_summary_screen.py`; preference default/persistence in
  `tests/test_dialogs.py`; resolver in `tests/test_i18n.py`.
- [x] 7. Run targeted tests, then the full suite once.
- [x] 8. Sync the spec delta (ADDED-only: try `openspec archive -y`) and
  commit everything in one commit referencing the change name.
