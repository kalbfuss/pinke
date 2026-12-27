# Design

## Context

A `--durations=20` baseline shows the 20 slowest tests at roughly 4.6–8.6 s
each. 13 of them spend their time in fixture setup rather than in the test
body, and 13 live in `tests/test_overview.py`. The `window` fixture builds
a complete `MainWindow` with a fresh `Storage` per test; `Storage`
construction runs schema creation and seeds the full built-in BKP
hierarchy. Several slow tests are "persists across restarts" cases that
construct windows and databases multiple times.

## Goals / Non-Goals

**Goals:**
- Reduce total suite runtime and the setup-time share of slow tests.
- Keep test isolation, semantics, and coverage unchanged.

**Non-Goals:**
- No changes to application source code or system behavior.
- No deletion, skipping, or relaxation of tests.
- No new dependencies unless measurement clearly justifies one.

## Decisions

1. **Measure before optimizing.** Capture a `--durations=20` baseline and
   profile `Storage` initialization and the `window` fixture first. The
   concrete initialization optimization (session-scoped seeded template
   database copied per test vs. lazy fixture setup) is chosen by that
   measurement. Rationale: the original suggestions were conditional on
   findings; this avoids optimizing the wrong layer.
2. **Preserve isolation.** Any shared seeded database is copied into
   `tmp_path` per test; tests never share open connections or mutable
   state.
3. **Keep semantics.** The `slow` mark is informational only; no test
   changes what it verifies. `processEvents()` cycles are reduced only
   where no assertion depends on event processing.
4. **Verify with before/after timings.** Each optimization task includes a
   targeted test run and a timing comparison; the change closes with one
   full-suite gate and a final `--durations=20` comparison.

## Risks / Trade-offs

- [Shared seeded database could leak state between tests] → Mitigation:
  copy the database file per test into `tmp_path`; never share open
  connections.
- [Timing measurements vary with system load] → Mitigation: compare
  repeated runs and focus on the slowest-tests ranking rather than
  absolute numbers.
- [Lazy fixture setup could break tests that implicitly rely on full
  construction] → Mitigation: run the affected UI test modules after the
  change and keep the default fixture behavior unless measurement proves
  a safe split.

## Migration Plan

Not applicable: test-infrastructure-only change with no data or settings
migration; rollback is the previous commit.
