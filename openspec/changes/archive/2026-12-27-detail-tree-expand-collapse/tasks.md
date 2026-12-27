# Tasks

## 1. Overview folder tree

- [x] 1.1 Add `expand_selected()`/`collapse_selected()` to `ProjectListScreen` acting on the selected folder only when it has children, and verify with new tests in `tests/test_overview.py` covering expand, collapse, and no-op on a selected project or empty selection
- [x] 1.2 Add `expand_to_level(level)` and `max_tree_level()` to `ProjectListScreen` keeping `_collapsed` and the visible rows in sync, and verify with tests for level 1, level 2, a level beyond the depth, and the state kept across refresh

## 2. Project detail cost tree

- [x] 2.1 Add `expand_selected()`/`collapse_selected()` to `ProjectDetailScreen` acting on the selected entry node only when it has children, and verify with new tests in `tests/test_project_detail.py` covering expand, collapse, and no-op on a line-item row or empty selection
- [x] 2.2 Add `expand_to_level(level)` and `max_tree_level()` to `ProjectDetailScreen` covering entry and line-item rows, and verify with tests for level 1, level 2, a level beyond the depth, and the state kept across refresh

## 3. Toolbar actions and level picker

- [x] 3.1 Add the Expand, Collapse, and Expand to level… actions with new glyph icons directly after Collapse all in both tabs of `MainWindow`, and verify the toolbar-composition tests in `tests/test_main_window.py` and `tests/test_overview.py` pass
- [x] 3.2 Open the level picker via `QInputDialog.getInt` in `MainWindow` and apply the chosen level to the active tree, and verify with tests that monkeypatch the dialog for both apply and cancel

## 4. Translations

- [x] 4.1 Add the German translations for the new UI texts (Expand, Collapse, Expand to level…, Expand to level, Level) to `src/pinke/locale/de/LC_MESSAGES/pinke.po` and recompile the `.mo` files, and verify with the i18n tests

## 5. Integration

- [x] 5.1 Run the full suite with `env -u LD_LIBRARY_PATH .venv/bin/python -m pytest` and verify that all tests pass

## Workflow follow-up

- Sync the delta specs to the main specs and archive the change (only ADDED requirements, so `openspec archive -y detail-tree-expand-collapse` can do both in one step).
- Commit implementation, spec sync, and archive in one git commit whose message references `detail-tree-expand-collapse`.
