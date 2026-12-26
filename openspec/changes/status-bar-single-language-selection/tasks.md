# Tasks

## 1. Exclusive language menu selection

- [x] 1.1 Group the status bar language menu actions in an exclusive `QActionGroup` in `MainWindow._build_status_bar`; verify with `test_app.py` tests that after picking any choice exactly that one action is checked (including picks via real mouse clicks on the popup menu) and that clicking the already-selected choice keeps it checked.

## 2. Integration check

- [x] 2.1 Run the full suite with `env -u LD_LIBRARY_PATH .venv/bin/python -m pytest` and confirm all tests pass; run `openspec validate status-bar-single-language-selection --strict` and confirm it is valid.

## Workflow follow-up

- Commit the implementation in one git commit referencing the change name (e.g. `fix: status-bar-single-language-selection ...`).
- Sync the delta spec into the main `internationalization` spec with `openspec-sync-specs` and archive the change with `openspec-archive-change`.
