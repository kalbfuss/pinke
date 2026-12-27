# Proposal

## Why

The subproject feature (`project-subprojects`) placed the subprojects tree
and the "Add subproject" action in the project's cost tab
(`ProjectDetailScreen`). The intended place is the detail view of the
project overview: the project panel right of the overview tree. This change
moves the subproject configuration there.

## What Changes

- **Cost tab reverted:** `ProjectDetailScreen` no longer shows a subprojects
  tree and no longer has the "Add subproject" toolbar action; its layout is
  back to items tree + line-item panel.
- **Overview detail view:** `ProjectEditorPanel` (the detail view of the
  project overview) gains a read-only "Subprojects" tree at its end
  (columns "No.", "Name", "Description"), numbered "01", "02", … in
  creation order; shown and filled in edit mode (`show_project`), hidden in
  create mode. The overview toolbar gains "Add subproject", acting on the
  selected project; with no project selected it shows an error. The action
  opens the `SubprojectEditorPanel` (Name, Description, Save) in the
  overview's panel container; Save creates the subproject and reopens the
  project panel with the updated subprojects tree.
- **i18n:** new msgid "select a project first" (German "Zuerst ein Projekt
  auswählen"); the other subproject msgids are unchanged.
- **Specs:** `project-management` requirement "Create and list subprojects
  in the project detail view" reworded to the overview's detail view
  (scenario names unchanged).

## Capabilities

### New Capabilities
(none)

### Modified Capabilities
- `project-management`: "Create and list subprojects in the project detail
  view" now refers to the detail view of the project overview (project panel
  right of the overview tree), not the cost tab.

## Impact

- `src/pinke/project_detail.py` (subproject UI removed, layout restored),
  `src/pinke/app.py` (toolbar action moved from the cost tab to the
  overview), `src/pinke/overview.py` (`add_subproject`,
  `_save_subproject_panel`, subproject panel in the panel container),
  `src/pinke/panels.py` (`ProjectEditorPanel` gains the subprojects tree;
  `SubprojectEditorPanel.show_new(project_id)`).
- `src/pinke/locale/`: "select a project first" msgid added.
- Tests moved from `test_project_detail.py` to `test_overview.py`; toolbar
  label tests in `test_main_window.py` adjusted.
