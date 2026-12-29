# Tasks

## 1. Hierarchical-list icon

- [x] 1.1 Add `make_hierarchical_list_icon()` in `src/pinke/ui_helpers.py` and use it for the existing `cbs_templates` action in `src/pinke/app.py`; verify that the action has a non-null drawn icon and retains its existing handler.
- [x] 1.2 Add a functional regression test in `tests/test_main_window.py` covering the new icon assignment and CBS-tab navigation, then run `env -u LD_LIBRARY_PATH .venv/bin/python -m pytest tests/test_main_window.py` and confirm the module passes.

## 2. Integration verification

- [x] 2.1 Before committing, run exactly one full suite with `env -u LD_LIBRARY_PATH .venv/bin/python -m pytest` and confirm all tests pass.

## Workflow follow-up

- Sync the `app-shell` delta, archive this change after implementation and verification, and validate the resulting specs.
- Commit the implementation, spec sync, and archive together in exactly one commit referencing `cbs-hierarchy-icon`.
