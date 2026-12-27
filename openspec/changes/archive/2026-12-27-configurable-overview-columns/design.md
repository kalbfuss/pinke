# Design

## Column registry (app.py)

- `OVERVIEW_COLUMNS`: ordered list of `(key, header msgid, locked)` tuples:
  `("name", "Name", True)`, `("cbs", "CBS", False)`,
  `("sponsor", "Sponsor", False)`, `("manager", "Project manager", False)`,
  `("location", "Location", False)`, `("total", "Total", False)`.
  The order is the display order; the Total column is last.
- `DEFAULT_OVERVIEW_COLUMNS = ("name", "sponsor", "manager", "location",
  "total")` — the CBS column is optional and hidden by default.
- `OVERVIEW_VISIBLE_SETTING_KEY = "columns/overviewVisible"` (QSettings,
  comma-separated column keys), next to the existing `columns/overview`
  width key.

## Stable columns, hidden sections

- The tree always has all six columns with stable indices; visibility is
  pure header state (`QHeaderView.setSectionHidden`). Column indices never
  change, so sorting, drag'n'drop, alignment, and retranslation keep working
  unchanged; `retranslate_tree` still translates all header keys.
- `_project_cells` returns one cell per registry column (name, template
  name, sponsor, project manager, location, raw float total); folder rows
  carry their name plus empty strings. The build loop is unchanged: float
  cells are rendered with the project's currency.
- `numeric_columns` is the Total column's fixed index.
- Visibility is applied to the header BEFORE `ColumnWidths` is constructed
  (so the saved-width validation sees the right visible count), and at
  runtime inside `ColumnWidths.begin_update()`/`end_update()` so the
  transient `sectionResized` signals of `setSectionHidden` are ignored.
- `_visible_column_keys()` reads the settings, keeps only known keys,
  force-includes "name" (first), and falls back to the default when the
  setting is absent or yields nothing valid.
- Hiding the column the tree is sorted by clears the sort (manual order).

## ColumnWidths with hidden sections (app.py)

- `_visible_columns()`: indices of non-hidden sections.
- Persistence (`_save`/`_saved_widths`): widths of the visible columns
  except the last visible one, positionally aligned; a configuration change
  between sessions invalidates the old list (length mismatch) and the header
  falls back to the stretch capture — widths reset when the column set
  changes, which is accepted to keep the persistence format unchanged.
- `_relayout`: the last VISIBLE column absorbs/yields space; a new optional
  constructor argument `right_strip` (default 0, the overview passes the
  gear-button strip width) is subtracted from the header width so the last
  column never extends under the button.
- Capture (`_run_scheduled_layout`) and `_switch_and_apply` map width lists
  onto the visible columns; `_on_section_resized` ignores hidden columns and
  the last visible column.
- New public `begin_update()`/`end_update()` pause resize handling while the
  screen reconfigures sections; `end_update` invalidates the minimums and
  schedules a layout pass.

## Gear button and dialog (app.py, dialogs.py)

- A `QToolButton` with a gear glyph (`make_glyph_icon`) is a child of the
  tree, placed at the right end of the header row (x = tree width - button
  width - 2, y = 0, height = current header height so it follows font
  scaling); the screen repositions it via an event filter on tree resizes.
  Tooltip: `tr("Configure columns")`.
- `ColumnsDialog` (dialogs.py): modal dialog titled `tr("Columns")` with one
  checkbox per registry column (translated labels); the locked Name column
  is checked and disabled. `visible_keys()` returns the checked keys; the
  screen persists them on acceptance and applies the visibility.
- Existing users' saved widths (old three-column layout) fail the length
  validation and are recaptured once — noted as accepted migration behavior.

## i18n

- New msgids: "Columns" (dialog title), "Configure columns" (button
  tooltip). German: "Spalten", "Spalten konfigurieren". The column labels
  reuse existing msgids (Name, CBS, Sponsor, Project manager, Location,
  Total). pybabel extract/update/compile cycle for both domains.

## Out of scope

- No per-column width persistence keyed by column identity (widths reset
  when the column set changes).
- No reordering of columns (fixed registry order).
- The line-item detail table's columns are not configurable.
