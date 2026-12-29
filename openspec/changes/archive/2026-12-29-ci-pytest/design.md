# Design

## Context

The existing test extra in `pyproject.toml` installs pytest, pytest-qt, Babel, and pytest-xdist. `tests/conftest.py` already selects Qt's offscreen platform before creating a QApplication, and the documented test command runs the complete suite. No `.github` workflows currently exist.

## Goals / Non-Goals

**Goals:**
- Run the same complete suite on an independent GitHub-hosted runner.
- Provide a visible check for pull requests with minimal workflow maintenance.
- Reuse the project's existing dependency and test configuration.

**Non-Goals:**
- Native-window, visual, or operating-system-specific validation.
- A cross-platform or multi-Python matrix, deployment, automatic merging, and branch-protection changes.

## Decisions

- Use one `ubuntu-latest` job with Python 3.12. This gives fast, low-cost feedback while keeping the initial workflow small; a matrix would multiply PySide6 downloads and is deferred until the basic runner is proven.
- Trigger on `pull_request`, pushes to `main`, and `workflow_dispatch`. Pull-request-only triggering would not validate direct pushes, while manual dispatch allows rechecking runner-specific failures.
- Use `actions/checkout@v4` and `actions/setup-python@v5` with pip caching. These are standard GitHub-maintained actions, and caching reduces repeated dependency downloads.
- Install with `python -m pip install -e '.[test]'`, matching the documented development setup rather than introducing a different package-install path.
- Set `QT_QPA_PLATFORM=offscreen` explicitly for the test step. This documents the headless requirement even though `tests/conftest.py` also sets it; Xvfb is unnecessary because the suite does not require a display.
- Run `python -m pytest` without overriding the repository's pytest options, preserving its configured xdist parallelism and test paths.

## Risks / Trade-offs

- [Hosted-runner Qt libraries can differ from the development sandbox] → Run the real workflow and address any evidence-backed failure without weakening tests.
- [Offscreen Qt does not validate native window-system integration] → Keep native and cross-platform validation explicitly out of scope and consider an OS matrix separately.
- [PySide6 downloads can make the first uncached run slow] → Enable setup-python's pip cache and keep the job count at one.

## Migration Plan

Merging the workflow requires no application migration. The check will appear on subsequent pull requests and pushes. Rollback consists of disabling or removing the workflow; application code and data are unaffected.
