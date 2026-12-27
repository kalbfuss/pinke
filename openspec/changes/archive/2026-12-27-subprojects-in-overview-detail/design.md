# Design

## Context

`project-subprojects` put the subprojects tree above the items tree in
`ProjectDetailScreen` (the cost tab) with an "Add subproject" toolbar action
there. The overview (`ProjectListScreen`) already has the established
detail-view pattern: selecting a project row opens `ProjectEditorPanel`
right of the overview tree in `panel_container` (with `folder_panel` for
folders as the second panel); toolbar actions act on the selected row; a
create panel (`SubprojectEditorPanel`, already built) can be a third panel
in the same container, shown exclusively while creating.

## Goals / Non-Goals

**Goals:** subproject configuration (numbered list + creation) lives in the
detail view of the project overview — the project panel right of the
overview tree — and nowhere in the cost tab. Storage/model/undo from
`project-subprojects` stay unchanged.

**Non-Goals:** no changes to the storage layer, numbering semantics, or the
cost tab's line-item features; the cost tab keeps no subproject UI at all.

## Decisions

1. **Cost tab revert:** `project_detail.py` loses the subprojects label/tree,
   the left vertical splitter (the horizontal splitter again holds the items
   tree directly), the `subproject_panel`, `add_subproject`,
   `_save_subproject_panel`, and the related retranslate/refresh wiring.
   `app.py` loses the detail-tab "Add subproject" action.
2. **Overview detail view:** `ProjectListScreen` gains a "Subprojects" pane
   (label + read-only `ConfiguredTree(["No.", "Name", "Description"],
   numeric_columns=(0,))`) as a fourth widget in `panel_container`, below
   the editor panels, with a capped height (max 130 px) so the project
   panel above keeps the room its resizable description field needs.
   `_show_panel_for` shows and fills it for a selected project via
   `_refresh_subprojects()` (rows numbered `f"{i:02d}"` from
   `storage.list_subprojects`) and hides it for folders and create modes;
   `retranslate()` re-applies "Subprojects" and the tree headers.
   (Placing the tree inside `ProjectEditorPanel` was tried first but starved
   the description field's drag buffer — caught by the existing
   `test_description_height_draggable_with_mouse` regression test.)
3. **Creation:** overview toolbar gains "Add subproject" (after "New
   folder") calling `ProjectListScreen.add_subproject()`: it needs a selected
   project (else the screen's error label shows "select a project first"),
   hides the project/folder panels, and shows `SubprojectEditorPanel` in
   `panel_container` with `show_new(project_id)` (the panel stores the
   target project id). `_save_subproject_panel()` calls
   `storage.create_subproject(project_id, name, description)`, shows
   validation errors in the panel, and on success runs `refresh()` +
   `_select_entry("project", project_id)`, which reopens the project panel
   with the updated subprojects tree. `_close_panels`, `_show_panel_for`,
   `add_project`, and `add_folder` hide the subproject panel;
   `panel_width.watch_panel` also watches it.
4. **i18n:** new msgid "select a project first" → "Zuerst ein Projekt
   auswählen"; existing subproject msgids unchanged.
5. **Tests:** the four UI tests move from `test_project_detail.py` to
   `test_overview.py` (create flow via overview toolbar, numbering 01/02,
   empty-name error, list on selection, no-project-selected error, German
   labels); `test_main_window.py` toolbar lists move "Add subproject" /
   "Unterprojekt hinzufügen" from the cost tab to the overview tab.
