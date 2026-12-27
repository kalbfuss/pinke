# Proposal

## Why

The project overview tree shows a fixed set of columns (Name, CBS, Total).
Users cannot see the project metadata that matters to them — sponsor,
project manager, location — without opening each project's detail panel,
and cannot hide columns they do not need. The overview should adapt to the
user's workflow.

## What Changes

- The overview tree gains a configurable column set: Name (always visible,
  always first), CBS, Sponsor, Project manager, Location, and Total.
- The default visible columns are Name, Sponsor, Project manager, Location,
  and Total — the CBS column becomes optional and is hidden by default.
- A small gear button at the right end of the tree's header row opens a
  "Columns" dialog with a checkbox per column (Name locked on); accepting
  applies the visibility immediately.
- The chosen columns are persisted in the preferences (QSettings key
  `columns/overviewVisible`) and restored on the next start.
- Column widths keep working with hidden columns: widths are persisted for
  the visible columns only, the automatic layout treats the last visible
  column as the absorbing one, and a reserved strip at the header's right
  end keeps the gear button clear of the column content.

## Capabilities

### New Capabilities

- None.

### Modified Capabilities

- `project-management`: the overview column set becomes configurable; the
  "List all projects" requirement is updated to the new default columns.

## Impact

- `src/pinke/app.py`: column registry with default visible set and settings
  key; `_project_cells` returns one cell per column; folder rows get empty
  cells; header visibility load/apply/save; gear button in the header row
  (positioned on resize); `ColumnWidths` learns hidden sections, a right
  strip, and begin/end_update.
- `src/pinke/dialogs.py`: new `ColumnsDialog` (checkbox per column, Name
  locked).
- `src/pinke/i18n.py` + `src/pinke/locale/`: new msgids ("Columns",
  "Configure columns") with German translations, recompiled catalogs.
- `tests/test_app.py`: header/row/sort assertions updated to the six-column
  tree; new tests for the dialog, persistence, and the locked Name column.
