# Proposal

## Why

A `--durations=20` run of the full suite shows that the slowest tests
cluster in two patterns: fixture setup (construction of `MainWindow` and
`Storage`, including seeding the full built-in BKP hierarchy) and
"persists across restarts" tests that build windows and databases several
times per test. 13 of the 20 slowest tests spend their time in setup, and
13 of 20 live in the overview test module. This slows both the targeted
feedback loop during implementation and the mandatory full-suite gate
before every code commit.

## What Changes

- **Measure first:** profile `Storage` initialization and the `window`
  fixture, and capture a `--durations=20` baseline, to identify the
  dominant cost before optimizing.
- **Reduce initialization cost based on the measurement:** for example a
  session-scoped pre-seeded template database copied per test instead of
  re-seeding the full BKP hierarchy on every `Storage` construction, or
  lazy fixture setup for tests that need only part of the window.
- **Streamline restart/persistence tests:** a shared restart helper and
  fewer redundant `show()`/`processEvents()` cycles, without changing what
  the tests verify.
- **Make slow tests visible:** register a `slow` pytest mark for the
  slowest tests and use `--durations` for regression monitoring.
- No application behavior changes; test isolation (`tmp_path` databases),
  fixtures' semantics, and coverage remain intact. No tests are deleted,
  skipped, or relaxed.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The change sets `skip_specs: true` in `.openspec.yaml` because it
only optimizes test infrastructure and tooling; specs describe system
behavior, which does not change.

## Impact

- `tests/conftest.py`, `tests/ui_helpers.py`, the storage and UI test
  modules, and `pyproject.toml` (registration of the `slow` marker).
- Verification: targeted tests per affected module plus one full-suite
  run, with a before/after `--durations=20` comparison.
