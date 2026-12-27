# Tasks

## 1. Toolbar actions in app.py

- [x] 1.1 Remove the "Expand" and "Collapse" entries from `_toolbar_actions` for the overview and the project detail tab; keep "Expand all"/"Collapse all" untouched.
- [x] 1.2 Replace the "Expand to level…" dialog handler with a menu: build a QMenu populated on `aboutToShow` with `Level {n}` entries for 1..`max_tree_level()`, set it on the action, and switch the toolbar button to `InstantPopup` so the menu opens directly below the tool.
- [x] 1.3 Remove `_expand_to_level` (QInputDialog), the `QInputDialog` import if unused, and the `EXPAND_SELECTED_GLYPH`/`COLLAPSE_SELECTED_GLYPH` constants.

## 2. Screen methods

- [x] 2.1 Remove `expand_selected`/`collapse_selected` from `ProjectListScreen` and `ProjectDetailScreen` (no remaining callers).

## 3. Tests

- [x] 3.1 Update toolbar label expectations in `test_main_window.py` and `test_overview.py` (no "Expand"/"Collapse", keep "Expand all"/"Collapse all"/"Expand to level…").
- [x] 3.2 Delete the single-expand/collapse tests; replace the two QInputDialog-based level-picker tests with menu-based tests (menu lists exactly Level 1..max, choosing a level applies `expand_to_level`).
- [x] 3.3 Run the touched test modules, then the full suite.

## 4. i18n

- [x] 4.1 Add msgid `Level {level}` to `pinke.pot` and the German translation ("Ebene {level}") to `de/LC_MESSAGES/pinke.po`; drop obsolete dialog msgids; recompile the `.mo` files.

## 5. Spec sync, archive, commit

- [x] 5.1 `openspec sync` the delta specs into `openspec/specs/`, validate, archive the change, and make one commit covering implementation, specs, and archive.
