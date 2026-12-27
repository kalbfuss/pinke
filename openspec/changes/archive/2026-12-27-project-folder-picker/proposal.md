# Proposal

## Why

Projects are assigned to folders exclusively by drag'n'drop in the overview
tree (or via Copy/Cut/Paste). Users who prefer form-based editing — or who
want to see and correct a project's folder assignment at a glance — have no
way to do that: the project detail panel shows all project data but not the
containing folder, and moving a project requires a precise drag gesture.

## What Changes

- The project detail panel gains a folder picker directly below the name
  field: a combo box listing the top level (no folder) and all folders in
  hierarchical order, indented by depth.
- In create mode the picker preselects the target folder (the folder context
  the panel was opened from) and the picked folder becomes the new project's
  folder on Save.
- In edit mode the picker shows the project's current folder; saving with a
  different folder picked moves the project into that folder (appended at the
  end of its project group), complementing drag'n'drop.
- The move rides on the existing `move_project` storage method, so it is
  undoable like every other data change; a folder-only change records a
  single undo step.

## Capabilities

### New Capabilities

- None.

### Modified Capabilities

- `project-folders`: new requirement for choosing a project's folder in the
  project detail panel as an alternative to drag'n'drop.

## Impact

- `src/pinke/app.py`: `ProjectEditorPanel` gains a folder label and combo
  (load, preselect, `selected_folder_id`, retranslate);
  `ProjectListScreen._save_panel` passes the picked folder on create and
  moves the project on edit when the picked folder differs.
- `src/pinke/i18n.py` + `src/pinke/locale/`: new msgid "Folder" with its
  German translation, recompiled catalogs (pybabel cycle per AGENTS.md);
  the existing "top level" msgid is reused for the no-folder entry.
- `tests/test_app.py`: new tests for the picker (entries, preselection,
  create into picked folder, move on edit, undo).
- No storage, model, or validation changes: `create_project` already takes
  `folder_id` and `move_project` already reassigns a project's folder.
