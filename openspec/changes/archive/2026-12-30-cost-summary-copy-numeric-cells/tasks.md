# Tasks

- [x] 1. `src/pinke/cost_summary_screen.py`: store raw float amounts on the
  tree items (`AMOUNT_ROLE`), emit amount cells in `_copy_grid` as floats,
  and render them in `_table_html`/`_table_tsv` as symbol-free locale
  numbers; annotate HTML amount cells with `sdval`, `sdnum`,
  `mso-number-format`, and `x:num` (currency in the format code,
  `xmlns:x` on the table).
- [x] 2. `tests/test_cost_summary_screen.py`: update the copy test for
  symbol-free numbers and assert the numeric-cell attributes (sdval,
  sdnum with locale and format code, mso-number-format, x:num,
  xmlns:x).
- [x] 3. Run targeted tests
  (`env -u LD_LIBRARY_PATH .venv/bin/python -m pytest tests/test_cost_summary_screen.py tests/test_cost_summary.py`).
- [x] 4. Run the full suite once
  (`env -u LD_LIBRARY_PATH .venv/bin/python -m pytest`).
- [x] 5. Merge the MODIFIED spec delta into
  `openspec/specs/project-cost-summary/spec.md` (agent-driven) and archive
  the change.
- [x] 6. Commit everything in one commit referencing the change name.
