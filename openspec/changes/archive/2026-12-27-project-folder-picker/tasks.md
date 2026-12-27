# Tasks

## 1. Folder picker in the project panel (src/pinke/app.py)

- [x] 1.1 `ProjectEditorPanel` gains `folder_label` + `folder_combo` below the
  name row; `_load_folders()` lists the top-level entry (userData None) and
  all folders hierarchically indented; `selected_folder_id()` returns the
  picked id or None.
- [x] 1.2 `show_new` preselects the target folder, `show_project` preselects
  the project's folder; `retranslate` sets the "Folder" label.

## 2. Save behavior (src/pinke/app.py, ProjectListScreen._save_panel)

- [x] 2.1 Create mode passes `selected_folder_id()` to `create_project`.
- [x] 2.2 Edit mode moves the project via `move_project` when the picked
  folder differs; the target folder is revealed (collapsed state discarded).

## 3. i18n

- [x] 3.1 pybabel extract/update, German msgstr for "Folder", compile both
  domains.

## 4. Tests (tests/test_app.py)

- [x] 4.1 Picker entries: top-level entry plus hierarchically indented
  folders; preselection in create and edit mode.
- [x] 4.2 Save creates the project in the picked folder (and at the top level
  when picked); edit-mode save with a different folder moves the project and
  is undoable; save without folder change keeps the position.

## 5. Verification and finalize

- [x] 5.1 Targeted tests pass, then the full suite once.
- [x] 5.2 Mark tasks done, `openspec validate --strict`, archive the change,
  one git commit referencing the change name.
