## MODIFIED Requirements

### Requirement: Edit the allocations in a table in the line-item detail panel
The line-item detail panel SHALL contain an editable table below the Notes
field — separated from the field's bottom edge by the panel's normal
style-default gap (an explicit spacer, as under the short description in the
project detail view; the panel layout uses spacing 0 with explicit spacers
where a gap is wanted) — with the columns "Project phase", "Subproject",
"Quantity", "Total in local currency", and "Total". The "Project phase" and
"Subproject" cells SHALL be combo boxes limited to the project's configured
phases/subprojects (plus an empty entry), opened by a single click; their
headers and cells SHALL be left-aligned, while the "Quantity", "Total in
local currency", and "Total" headers and cells SHALL be right-aligned. The
"Quantity" cell SHALL accept a user-entered number. The row count SHALL be
variable: a new empty row SHALL be inserted before the last row when the
second-to-last row is filled, so new entries are made in the second-to-last
row. The "Total in local currency" (quantity x unit price in the item's
currency) and "Total" (converted into the project's primary currency)
columns SHALL be computed, not editable, and SHALL be visually distinguished
by color. The grand totals in local currency and in the project's currency
SHALL be shown in the table's last (read-only) row labeled "Grand total", and
the table's height SHALL follow the row count automatically.

#### Scenario: Phase and subproject cells are limited to the project's entries
- **WHEN** the user opens a combo cell of the allocation table
- **THEN** the list offers only the project's configured phases (or subprojects) plus an empty entry

#### Scenario: Rows are added automatically
- **WHEN** the user fills the last data row of the allocation table (the row before the grand-total row)
- **THEN** a new empty row is inserted before the grand-total row automatically

#### Scenario: Computed total cells are read-only and colored
- **WHEN** the user edits a quantity in the allocation table
- **THEN** the row's "Total in local currency" and "Total" cells update automatically, cannot be edited, and are shown with a distinct background color

#### Scenario: Grand totals below the table
- **WHEN** the allocation table has rows with quantities
- **THEN** the grand total in local currency and the grand total in the project's currency are shown as part of the table in its read-only last row labeled "Grand total" (new entries are made in the row before it), and the table height fits the row count

#### Scenario: Cost table sits flush under the Notes field
- **WHEN** the line-item panel is shown
- **THEN** the allocation table is placed below the Notes text field with the panel's normal gap between the field's bottom edge and the table (an explicit spacer in the spacing-0 panel layout, as in the project detail view)
