# Tasks

## 1. Revert the cost-tab UI

- [x] 1.1 `project_detail.py`: remove subprojects tree/label, left splitter, subproject panel, add/save methods, wiring; restore original layout.
- [x] 1.2 `app.py`: remove "Add subproject" from the detail-tab toolbar.

## 2. Overview detail view: subprojects tree + create panel

- [x] 2.1 `panels.py`: `ProjectEditorPanel` gains the "Subprojects" tree (show/fill in `show_project`, hidden in `show_new`, `refresh_subprojects`, retranslate); `SubprojectEditorPanel.show_new(project_id)`.
- [x] 2.2 `overview.py`: subproject panel in `panel_container`, `add_subproject`, `_save_subproject_panel`, hide wiring, retranslate.
- [x] 2.3 `app.py`: "Add subproject" toolbar action on the overview tab.
- [x] 2.4 i18n: "select a project first" msgid + German.

## 3. Tests

- [x] 3.1 Move/adapt the subproject UI tests from `test_project_detail.py` to `test_overview.py` (incl. no-selection error and German labels).
- [x] 3.2 `test_main_window.py`: toolbar label lists — overview gains, detail loses the action.
- [x] 3.3 Run touched modules, then the full suite.

## 4. Specs, archive, commit

- [x] 4.1 Sync the MODIFIED delta (project-management), validate, archive, one commit.
