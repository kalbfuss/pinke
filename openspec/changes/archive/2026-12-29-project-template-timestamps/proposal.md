# Proposal: Created and Last modified timestamps for projects and CBS templates

## Problem

Projects and CBS templates carry no visible timestamps: the user cannot see
when a project or template was created or when it was last changed. For cost
estimates this matters — a stale estimate or template is a real risk.

## Change

Add two timestamps to every project and every CBS template:

- **Created** — set once at creation and never changed afterwards.
- **Last modified** — set at creation and updated on every later change to
  the object itself *and* to its contents: for projects, changes to its line
  items (add/edit/delete, including allocation changes that alter the item);
  for CBS templates, changes to its CBS entries (add/edit/delete/move/
  indent/outdent/copy). Copies (duplicate/paste) get fresh timestamps.

Both fields are shown read-only in the corresponding detail views — the
project detail panel and the CBS template detail panel — formatted as date and
time according to the active interface language's locale (German:
`dd.MM.yy HH:mm`-style short format; English: `M/d/yy, h:mm AM`-style).

## Scope

- In scope: `projects` and `cbs_templates` rows, the domain models, the two
  detail panels, locale-aware date-time formatting, additive migration of
  older databases, undo/redo (snapshots carry the columns like any other).
- Out of scope: timestamps for folders, subprojects, phases, line items, or
  CBS entries themselves; timestamps as tree columns; editing the timestamps.

## Affected specs

- `sqlite-persistence` — new columns and the last-modified semantics,
  including migration of older databases.
- `project-management` — project detail panel shows Created / Last modified.
- `cbs-template-management` — template detail panel shows Created / Last
  modified.
- `internationalization` — timestamps are formatted with the active
  language's locale.
