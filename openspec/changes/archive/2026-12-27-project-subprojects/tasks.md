# Tasks

## 1. Data model + storage: subprojects table

- [x] 1.1 `models.py`: `Subproject` dataclass.
- [x] 1.2 `storage.py`: `SubprojectRow` (versioned, FK cascade), `ProjectRow.subprojects` relationship, `DATA_ROW_CLASSES` + `DELETE_ORDER`/`INSERT_ORDER`/`UPDATE_ORDER`, `create_subproject`, `list_subprojects`, `_to_subproject`.
- [x] 1.3 `undo.py`: register `create_subproject` in `MUTATING_METHODS`.

## 2. Detail view: subprojects tree + create panel

- [x] 2.1 `ui_helpers.py`: `SUBPROJECT_DESCRIPTION_HEIGHT_SETTING_KEY`, `DEFAULT_SUBPROJECT_DESCRIPTION_HEIGHT`.
- [x] 2.2 `panels.py`: `SubprojectEditorPanel` (Name + Description `DescriptionField`, Save/Close, `show_new`, `field_values`, retranslate).
- [x] 2.3 `project_detail.py`: left vertical splitter with subprojects `ConfiguredTree` (No./Name/Description) above the items tree; `_refresh_subprojects` in `refresh()`; `add_subproject` + `_save_subproject_panel`; panel wiring in `panel_container`; retranslate.
- [x] 2.4 `app.py`: toolbar action "Add subproject" for the detail screen.
- [x] 2.5 i18n: msgids "Subprojects", "Add subproject", "No.", "Subproject name", "subproject name" (declare the validation one in `_declare_variable_msgids`); pybabel flow + German translations.

## 3. Tests

- [x] 3.1 `test_storage.py`: create/list order, validation, unknown project, cascade on project delete, snapshot/restore.
- [x] 3.2 `test_versioning.py`: add `subprojects_version` to `HISTORY_TABLES`; subproject insert/delete versioned.
- [x] 3.3 `test_undo.py`: create_subproject recorded/undoable.
- [x] 3.4 `test_project_detail.py`: create flow via toolbar, numbering 01/02, list refresh on open, empty-name error; German labels test extension.
- [x] 3.5 Run touched modules, then the full suite.

## 4. Specs, archive, commit

- [x] 4.1 Sync delta specs (project-management, sqlite-persistence), validate, archive, one commit.
