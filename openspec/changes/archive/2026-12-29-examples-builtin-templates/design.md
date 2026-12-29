# Design

Distribution format: the built-in templates are plain `.pinke` template
containers in `<workspace>/examples`, resolved as
`Path(pinke.portability.__file__).resolve().parents[2] / "examples"` — the
workspace root for the source/editable install the app runs from. `examples/`
is committed to the repository; currently it holds only `SIA-BKP.pinke`
(16 KB, 917 entries, `isBuiltin: true`, fixed UUID
`437799a5-...`, generated once from the existing seed via
`build_template_export` + `write_container` and verified by a `read_container`
round-trip).

First-start hook: `MainWindow.__init__` opens the raw `Storage`, calls
`install_example_templates(storage, default_examples_dir())`, and only then
wraps it in the `UndoableStorage` facade — the import is initial data and
must not appear as an undoable action. The installer is a no-op unless the
database is completely empty (no projects, no templates, no folders of either
kind), so it runs exactly once per database. It creates one template folder
named "Examples" (`EXAMPLES_FOLDER_NAME`, stored literally like the template
name, not translated) and imports every `*.pinke` whose manifest kind is
"template" into that folder via the normal validated import path
(`read_container` + `apply_import` with `target_folder_id`), sorted by
filename.

Import changes in `storage_portability.py`:
- `_inspect_template` / `_apply_template` no longer reject a built-in package
  when no built-in row exists: they install it — creating the built-in row
  (`is_builtin=True`, fixed `BUILTIN_SIA_BKP_UUID`, seed description constant,
  target folder) and filling the full entry hierarchy. A package that claims
  `is_builtin` with a different UUID still raises `builtin_conflict`; the
  merge path for an existing built-in row is unchanged.
- Template creation (user and built-in) now honors `target_folder_id`,
  validated with `Storage._require_folder_parent(..., kind="template")` and
  appended at the folder's end — mirroring project import.

`Storage._sync_builtin_template` is deleted together with its startup call;
`bkp_seed.py` stays (generation source for the example file and the
seed-comparison in `_builtin_additions`). The singleton built-in UUID index
and identity preflight stay, so at most one built-in template can ever exist.

qt-ui-design skill: no new interactive element; the "Examples" folder is an
ordinary node in the existing CBS overview tree (target sizes, keyboard
navigation, and tree behavior unchanged). Non-applicable sections: typography,
color tokens, text expansion.
