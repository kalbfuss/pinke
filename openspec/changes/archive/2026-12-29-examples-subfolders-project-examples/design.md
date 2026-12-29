# Design

Folder layout under `<workspace>/examples` (resolved as before via
`default_examples_dir()`):

- `cbs templates/` — template containers (currently only `SIA-BKP.pinke`).
- `projects/` — project containers (three examples, see proposal).

The installer `install_examples(storage, examples_dir)` (renamed from
`install_example_templates`) keeps the empty-database guard (no projects,
templates, or folders of either kind) and then imports in two phases:
first all `*.pinke` template containers from `cbs templates/` into a template
folder "Examples" (created lazily on the first template container), then all
`*.pinke` project containers from `projects/` into a project folder "Examples".
The order matters: the project packages reference the built-in SIA BKP by its
fixed UUID and were exported without the template payload
(`build_project_export(..., include_template=False)`), so the template import
must run first or the project import would fail with `template_unavailable`.
Containers of the other kind in a subfolder are skipped; missing subfolders
are skipped; the whole import is still a single first-start step on the raw
`Storage` (no undo entries), called from `MainWindow.__init__` via
`install_examples(storage, default_examples_dir())`.

The three example projects are generated once from a temporary database
seeded with the built-in template: each project is created with
`cbs_template_id` = built-in, filled with line items whose CBS codes exist in
the BKP (e.g. `201`, `211.5`, `221`, `226`, `231.2`, `242.0`, `244`, `246`,
`247`, `251`, `258`, `26`, `27`, `271`, `281.1`, `281.8`, `90`, `291`, `292`,
`294`, `296`, `297.5`, `583`) with quantities, unit prices in CHF and units
of measure, then exported as a project container. The generated containers
are committed as binary files; the generation is not part of the runtime.

qt-ui-design skill: no new interactive element; both "Examples" folders are
ordinary nodes in the existing overview trees. Non-applicable sections:
typography, color tokens, text expansion, target sizes, keyboard navigation.
