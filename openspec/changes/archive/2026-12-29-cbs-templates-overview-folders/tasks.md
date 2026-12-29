# Tasks

## 1. Storage + model + undo

- [x] 1.1 `storage.py`: `folders.kind` column; `cbs_templates.description/folder_id/position`; kind-scoped folder helpers (`_subtree_ids`, `_require_folder_parent`, list/create/delete/move/copy_folder with `kind`)
- [x] 1.2 `storage.py`: `update_template`, `move_template`, `copy_template` (deep entry copy, unique name); `create_template(description, folder_id)`; builtin seed gets a description
- [x] 1.3 `cbs.py`/`models.py`: `CbsTemplate.description/folder_id`, `Folder.kind`; `undo.py`: register new mutating methods
- [x] 1.4 `tests/test_storage.py`: description, folder kind scoping, move/copy template, delete folder promotes templates

## 2. UI

- [x] 2.1 `panels.py`: new `CbsTemplateEditorPanel` (name, description, Save/Delete/Close, show_new/show_template/field_values)
- [x] 2.2 `cbs_screens.py`: rewrite `CbsManagerScreen` as tree (folders+templates, Template|Description) with detail panel right, dnd, clipboard, expand/collapse/level, delete confirmation, double-click opens editor
- [x] 2.3 `app.py`: CBS overview toolbar mirrors the project overview (Add template, New folder, Delete, Copy, Cut, Paste, Duplicate, Expand all, Collapse all, Expand to level…) with shortcuts

## 3. Specs + i18n

- [x] 3.1 Merge deltas into cbs-template-management, app-shell, sqlite-persistence
- [x] 3.2 pybabel extract/update/compile with German msgstrs for new msgids

## 4. Tests

- [x] 4.1 Rework `tests/test_cbs_screens.py` manager tests (tree/panel/folders/clipboard/dnd/double-click); adjust `tests/test_main_window.py` toolbar assertions
- [x] 4.2 Targeted modules, then exactly one full suite run

## 5. Workflow

- [x] 5.1 validate, sync specs, archive the change, single commit referencing `cbs-templates-overview-folders`
