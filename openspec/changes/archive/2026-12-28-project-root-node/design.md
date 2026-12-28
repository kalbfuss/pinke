# Design

## Context

`ProjectDetailScreen.refresh()` builds the cost tree via `build(cost_tree(...), None)`
with entry rows as top-level items. The header row holds the project title
(``title_label``), the template name (``template_label``), and a "Total: …"
line (``total_label``) below the header.

## Decisions

- **Root node**: `refresh()` creates one top-level `QTreeWidgetItem` keyed
  `("project", project.id)` with CBS-code cell ``tr("Project")`` (the msgid is
  already declared in `i18n._declare_variable_msgids`); `build(...)` is called
  with this row as parent, so every entry row becomes its child. The project
  row is always expanded on rebuild. Selection/click handlers already only
  react to `("item", …)` keys, so the project row is inert apart from being
  selectable — no handler changes needed.
- **Totals on the root**: the project row aggregates all line items through
  the existing `_alloc_sums`/`_set_group_cells` path, so its phase columns
  and its "Grand total" column show the project-wide amounts. The static
  "Local total" cell stays "-" (mixed currencies). This replaces the removed
  "Total: …" label: the project total is still visible, now inside the tree.
- **Header**: `template_label` and `total_label` are removed from the
  layout, `retranslate`, `open_project`, and `refresh`. The header keeps the
  title label alone.
- **Level semantics**: `expand_to_level`/`max_tree_level` operate on all
  top-level rows, so the project node is level 1 and entry nodes start at
  level 2; the level menu therefore offers one more level than before.
  `collapse_all` still targets entry keys only — the project node cannot be
  collapsed via the toolbar action.
- **i18n**: "Project" is already a declared msgid; "Total: {amount}" becomes
  unused and is removed from the catalogs (pybabel marks it obsolete; the
  `#~` entry is deleted and the .mo recompiled).

## qt-ui-design skill notes

- §1: the root node is the top of the "Five Hat Racks" hierarchy (the
  project organizes its CBS entries); decluttering the header follows
  progressive disclosure.
- §2: no contrast or target-size impact; the project row uses the standard
  row rendering. No purely visual tests are added (project rule); tests
  assert row keys, cell texts, and selection behavior.
- Non-applicable: motion, RTL, AI sections.
