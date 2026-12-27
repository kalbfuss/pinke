---
name: python-testing
description: Use when creating, repairing, reviewing, or maintaining pytest tests for pinke, including pure model/validation tests, SQLAlchemy/SQLite storage and undo tests, PySide6 tests, and targeted versus full-suite verification.
---

# Python Testing

Apply this skill together with `AGENTS.md`. Preserve the existing test layout and fixtures.

## 1. Inspect and derive cases

- Read `AGENTS.md`, `pyproject.toml`, `tests/conftest.py`, nearby mirrored tests, and active OpenSpec tasks when present.
- Reuse existing fixtures, markers, and helpers; do not add dependencies or a parallel test structure without a clear need.
- Derive normal, boundary, and failure cases from the public contract. Keep a minimal regression test for each fixed defect and derive expected values independently of the implementation.
- **Done when:** test location, fixtures, Qt setup, verification scope, and expected results are known.

## 2. Write and maintain focused tests

- Test `models.py` and `validation.py` without Qt or a database. Test `storage.py` and `undo.py` against isolated SQLite databases under `tmp_path`, using the real project schema and never a developer or user database.
- For PySide6, use the existing pytest-qt setup, register widgets with `qtbot.addWidget()`, and use `waitSignal()` or `waitUntil()` with timeouts instead of fixed sleeps.
- Use descriptive names, plain `assert`, and `pytest.mark.parametrize` for table-driven cases. Test observable behavior, not private implementation trivia.
- Use `tmp_path`, `monkeypatch`, and yield fixtures for cleanup. Mock only external, slow, or nondeterministic boundaries; avoid broad autouse fixtures and shared mutable state.
- Update tests when the public contract changes. Never delete, skip, or relax a test merely to make a change pass.
- **Done when:** tests are independent and repeatable, fail for the intended contractual reason rather than broken setup, and no contract coverage was weakened.

## 3. Run the required verification

Documentation-only changes need no tests. For code changes:

```bash
# Focused module or single test while implementing
env -u LD_LIBRARY_PATH .venv/bin/python -m pytest tests/test_models.py
env -u LD_LIBRARY_PATH .venv/bin/python -m pytest tests/test_models.py::test_name -n 0

# Full-suite gate required by AGENTS.md before the code-change commit
env -u LD_LIBRARY_PATH .venv/bin/python -m pytest
```

- Run targeted tests after coherent implementation steps, not after every file edit. Start with mirrored modules; for shared `storage.py`, `undo.py`, `i18n.py`, or multi-layer validation, add directly dependent test modules.
- Follow the current full-suite policy in `AGENTS.md`; targeted tests or testmon never replace that gate.
- **Done when:** every required command has run and collection errors, failures, and skips are understood.

## 4. Report

List changed tests, exact commands, results, and unrun checks. Separate verified behavior from remaining assumptions; never present targeted tests as a full-suite run.

**Done when:** the completion report states both executed and omitted verification.

## Source

Adapted from [sentenz `python-unit-testing`](https://github.com/sentenz/skills/blob/main/skills/python-unit-testing/SKILL.md) (Apache-2.0), with pinke-specific commands and scope.
