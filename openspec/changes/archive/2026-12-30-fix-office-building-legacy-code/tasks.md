# Tasks

## 1. Recode the example line item

- [x] 1.1 Rewrite `examples/projects/office-building.pinke` with a one-off script (`read_container` → set `cbs_code = "233.0"` on line item key 28 → `write_container`); verify by re-reading the container that every field matches the original except that one code

## 2. Verify the fix

- [x] 2.1 Re-import the examples into a fresh `Storage` and assert that no line item of any example project resolves to a missing or non-leaf entry (no legacy warnings)
- [x] 2.2 Assert the cost summary of "Bürogebäude" is unchanged: same row keys, same facts, grand total 7'440'550 CHF without rounding

## 3. Regression guard

- [x] 3.1 Extend `test_install_examples_imports_into_examples_folders` in `tests/test_storage_portability.py` so every example line item's CBS code must resolve to an entry without children; run the module targeted (`env -u LD_LIBRARY_PATH .venv/bin/python -m pytest tests/test_storage_portability.py`)

## 4. Full suite

- [x] 4.1 Run the full suite exactly once (`env -u LD_LIBRARY_PATH .venv/bin/python -m pytest`) before committing

## Workflow follow-up

- Manually merge the MODIFIED delta into `openspec/specs/cbs-template-management/spec.md` (add the "Example line items reference lowest-level CBS entries" scenario), then archive the change to `openspec/changes/archive/2026-12-30-fix-office-building-legacy-code/`
- Create exactly one commit covering implementation, test, spec sync, and archive, with the Mistral Vibe heredoc trailer
