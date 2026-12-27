# Tasks

## 1. Measurement

- [x] 1.1 Capture a full-suite `--durations=20` baseline and profile `Storage` initialization and the `window` fixture setup, and verify that all tests pass and the dominant cost is identified with measured numbers reported in the completion summary

## 2. Initialization optimization

- [x] 2.1 Implement the initialization optimization selected by the measurement (session-scoped pre-seeded template database copied per test, or lazy fixture setup), keeping per-test isolation in `tmp_path`, and verify with the storage and overview test modules plus a before/after timing comparison

## 3. Test streamlining

- [x] 3.1 Add a shared restart helper and apply it to the restart/persistence tests, removing duplicated close/reopen code; `processEvents()` cycles are retained where splitter geometry and single-shot timers require them, and verification ran with the affected test modules
- [x] 3.2 Register the `slow` pytest mark in `pyproject.toml` and apply it to the slowest tests, and verify that collection succeeds and the full suite passes

## 4. Integration

- [x] 4.1 Run the full suite with `env -u LD_LIBRARY_PATH .venv/bin/python -m pytest` and a final `--durations=20` comparison, and verify that all tests pass and the slowest tests improved

## Workflow follow-up

- Commit implementation and measurements in one git commit whose message references `test-suite-performance`; no spec sync is needed because the change sets `skip_specs: true`, then archive the change.
