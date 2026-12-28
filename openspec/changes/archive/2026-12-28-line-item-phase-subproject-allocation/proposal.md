# Proposal

## Why

Line items can currently only carry a single quantity; there is no way to
assign a line item's costs to the project's phases and subprojects. The
user wants the line-item detail view to offer an editable allocation table
(phase x subproject x quantity) instead of a plain quantity field, and the
line-item tree to show the project-currency costs in columns grouped by
phase and subproject, each group with a grand total.

## What Changes

- **Data model** (`models.py`, `storage.py`, `undo.py`, `validation.py`):
  new `LineItemAllocation` (line_item_id, phase_id, subproject_id, quantity;
  the (phase, subproject) pair is unique per line item) persisted in a new
  `line_item_allocations` table (created automatically by
  `Base.metadata.create_all`; versioned for undo). The line item's
  `quantity` stays the aggregate (sum of allocation quantities), so
  `line_total`/`project_total` are unchanged. New storage methods
  `allocations_for_item` / `set_allocations` (the latter registered in
  `MUTATING_METHODS`); uniqueness validated in `validation.py`.
- **Line-item detail panel** (`panels.py`): the Quantity field and the two
  read-only total labels are removed; instead an editable table with columns
  "Project phase", "Subproject", "Quantity", "Total in local currency",
  "Total". Phase/subproject cells are combo boxes limited to the project's
  configured phases/subprojects (plus an empty "—" entry); quantity is a
  user-entered number; rows are variable and a new empty row is appended
  automatically when the last row is filled; the two total columns are
  computed, read-only, and color-distinguished; below the table the grand
  totals in local and project currency are shown; the table height follows the
  row count.
- **Line-item tree** (`project_detail.py`): after the static columns, one
  column per project phase and one per subproject showing the item's
  project-currency total allocated to it (entry rows aggregate), each group
  closed by a "Grand total" column with the group's sum.
- **i18n**: new msgids ("Project phase", "Subproject", "Quantity",
  "Grand total", the uniqueness error) extracted and translated (de).
- **Tests**: storage tests for allocations, panel tests for the editable
  table (auto rows, uniqueness, computed read-only totals, grand totals),
  tree tests for the grouped columns.

## Capabilities

### New Capabilities
(none)

### Modified Capabilities
- `line-item-estimation`: line items can be allocated to phase/subproject
  combinations via an editable table in the detail panel; the line-item tree
  shows project-currency costs grouped by phase and subproject with grand
  totals per group.

## Impact

- `src/pinke/models.py`, `src/pinke/validation.py`, `src/pinke/storage.py`,
  `src/pinke/undo.py`, `src/pinke/panels.py`, `src/pinke/project_detail.py`,
  `src/pinke/locale/*` (new msgids), `tests/test_storage.py`,
  `tests/test_project_detail.py`, `openspec/specs/line-item-estimation/spec.md`.
