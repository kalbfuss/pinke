# Proposal: Split examples into "cbs templates" and "projects" subfolders and ship three BKP-based project examples

## Problem

The examples folder currently holds only `examples/SIA-BKP.pinke` at its top
level, and the first-start import only knows template containers. There are no
project examples yet, and the folder layout does not distinguish template from
project examples.

## Change

- `examples/SIA-BKP.pinke` moves to `examples/cbs templates/SIA-BKP.pinke`.
- Three cost-estimation example projects based on the SIA BKP are stored as
  `.pinke` project containers in `examples/projects/` (they reference the
  built-in template by its fixed UUID, exported without the template payload):
  a) "Bürogebäude mit Kantine" (office building with canteen),
  b) "Produktionsgebäude" (production building with synthesis, HPLC,
  purification, storage areas, cloakrooms, office workstations, and a tank
  farm),
  c) "Produktionszelle in bestehendem Gebäude" (production cell in an existing
  building).
- `install_example_templates` becomes `install_examples(storage, examples_dir)`:
  on first start with an empty database it first imports every template
  container from `<workspace>/examples/cbs templates/` into a template folder
  "Examples", then every project container from `<workspace>/examples/projects/`
  into a project folder "Examples" (templates first, so the project packages
  resolve the built-in template UUID). Non-matching containers and missing
  subfolders are skipped; a non-empty database is a no-op.

## Scope

- In scope: the examples folder layout, the three generated project
  containers, the installer, `app.py` hook, tests, spec wording.
- Out of scope: the example projects' content beyond being plausible BKP-based
  estimates, exchange rates, subprojects/phases in the examples.
