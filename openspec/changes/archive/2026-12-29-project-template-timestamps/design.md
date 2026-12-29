# Design

## Context

`ProjectRow` already has `created_at` (ISO-8601 UTC string, Python-side
default); `CbsTemplateRow` has no timestamps yet. Snapshots
(`snapshot()`/`restore()`) serialize all columns generically, so new
columns round-trip through undo/redo unchanged. The detail panels
(`ProjectEditorPanel`, `CbsTemplateEditorPanel`) are pure views filled by
`show_project()`/`show_template()`. `pinke.i18n` already maps each interface
language to a `QLocale` (`LANGUAGE_LOCALES`) for amount formatting.

## Decision

**Storage** (`storage.py`):

- `projects` gains `last_modified`; `cbs_templates` gains `created_at` and
  `last_modified`. All are nullable ISO-8601 UTC strings with a Python-side
  default (`_utcnow_iso()`), so fresh rows always carry values. The columns
  stay nullable in the ORM because SQLite cannot `ALTER TABLE ADD COLUMN`
  a NOT NULL column without a constant default; `_migrate()` adds the columns
  to older databases and a new startup backfill fills them: projects get
  `last_modified = created_at`, templates get both from each other or from
  "now" for legacy rows.
- A `_touch(row)` helper sets `last_modified` to now. It is called from every
  mutating method of the object: `update_project`, `move_project`,
  `add_line_item`, `update_line_item`, `delete_line_item`, `set_allocations`
  (allocation changes alter the line item's quantity/total) for projects;
  `update_template`/`rename_template`, `move_template`, and all entry
  mutations (`add_entry`, `update_entry`, `delete_entry`, `move_entry`,
  `indent_entry`, `outdent_entry`, `move_entry_to`, `copy_entry`) for
  templates. `create_project`/`create_template` set both fields to the same
  instant; `_clone_project`/`_clone_template` give the copy fresh timestamps.
  The built-in seed sync writes rows directly and does not touch timestamps.
- `_to_project`/`_to_template` parse the ISO strings into timezone-aware UTC
  `datetime` objects (`_parse_timestamp`, naive values are assumed UTC).

**Models** (`models.py`, `cbs.py`): `Project` and `CbsTemplate` gain
`created_at: datetime | None` and `last_modified: datetime | None`.

**Formatting** (`i18n.py`): new `format_timestamp(value)` converts the UTC
`datetime` to local time and renders it with the active language's
`QLocale.toString(..., ShortFormat)` — locale-correct date and time
(German `29.12.26 14:05`, English `12/29/26, 2:05 PM`). `None` renders as
an empty string; panels show an em dash for objects not yet stored.

**Panels** (`panels.py`): `ProjectEditorPanel` and `CbsTemplateEditorPanel`
get two read-only rows ("Created", "Last modified") at the bottom of their
form, filled in `show_project()`/`show_template()` (em dash in create mode)
and re-labeled in `retranslate()`.

## Non-applicable qt-ui-design sections

The panels reuse the established form layout (QFormLayout rows, word-wrapped
labels, gettext texts); the new rows are read-only labels, so no new
interaction, color, or target-size concerns arise. Date-time text follows the
locale per the internationalization spec.
