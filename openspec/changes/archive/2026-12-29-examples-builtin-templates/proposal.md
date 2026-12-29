# Proposal: Ship built-in CBS templates as .pinke files in <workspace>/examples and import them on first start

## Problem

The built-in SIA BKP template is currently seeded directly into the database
from the bundled Python seed list (`bkp_seed.py` via
`Storage._sync_builtin_template`) on every startup. The built-in templates
should instead be stored as ordinary `.pinke` container files in the workspace
folder `<workspace>/examples` and imported after start when the application
runs for the first time on an empty database, landing in a template folder
"Examples" in the CBS overview. For now the folder contains only the SIA BKP
(`examples/SIA-BKP.pinke`).

## Change

- `examples/SIA-BKP.pinke` (committed): a template export container of the SIA
  BKP with `isBuiltin: true` and the fixed `BUILTIN_SIA_BKP_UUID`, generated
  from the existing seed.
- New `install_example_templates(storage, examples_dir)` in
  `storage_portability.py`: when the database is still empty (no projects,
  templates, or folders), create the template folder "Examples" and import
  every `*.pinke` template container from the examples directory into it
  (sorted by filename). Non-template containers are skipped. Returns the
  imported names; a missing directory or a non-empty database is a no-op.
- `MainWindow.__init__` runs the installer on the raw `Storage` right after
  opening the database (before the undo-recording facade wraps it), so the
  first-start import is initial data, not an undoable action.
- `Storage._sync_builtin_template` and its startup call are removed — the
  examples import replaces direct seeding. The built-in row is now created by
  importing the built-in archive: `_inspect_template`/`_apply_template` in
  `storage_portability.py` accept a built-in package whose row does not exist
  yet and create the built-in template (fixed UUID, `is_builtin=True`) in the
  target folder. Template imports also honor `target_folder_id` (validated as
  a template folder) when creating a template.
- Specs: cbs-template-management loses the "seed on first run" and "synchronize
  with the bundled seed on startup" requirements and gains the examples-import
  requirement; the fixed-UUID requirement now refers to the example import.
  data-portability gains the install-builtin-on-import and template-folder
  scenarios.

## Scope

- In scope: `examples/SIA-BKP.pinke`, `storage_portability.py`, `storage.py`
  (seeding removal), `app.py` (startup hook), tests, i18n catalogs, the two
  spec deltas above.
- Out of scope: the BKP seed content itself (`bkp_seed.py` stays as the source
  used to generate the example file and for built-in merge validation),
  delete protection, `bkp_tr` localization of seed titles, packaging of the
  examples folder into installers.
