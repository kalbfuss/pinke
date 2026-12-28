## MODIFIED Requirements

### Requirement: Notes field and Qty default in the line-item panel
Create mode of the line-item panel SHALL start with Qty "1". At the end of
the panel SHALL be a "Notes" text field (stored on the line item) built
like the short description field of the project detail view: a push-mode
field whose height the user drags at a grip on its bottom edge (no buffer
pane), so enlarging it pushes the content below down; an adjusted height
SHALL be persisted and restored on the next start.

#### Scenario: New entry starts with Qty 1
- **WHEN** the user activates Add item
- **THEN** the Qty field shows "1" (and the CBS code field is empty until a code is picked)

#### Scenario: Notes field at the end of the panel
- **WHEN** the line-item panel is shown
- **THEN** a "Notes" text field is shown below the other fields, and its height can be dragged with the mouse at the grip on its bottom edge

#### Scenario: Notes height persists
- **WHEN** the user drags the Notes field's height and restarts the application
- **THEN** the field reopens at the adjusted height

### Requirement: Edit the allocations in a table in the line-item detail panel
The line-item detail panel SHALL contain an editable table directly below
the Notes field — with no gap between the field's bottom edge and the
table, like the sections under the short description in the project detail
view (panel layout with spacing 0 and explicit spacers only where a gap is
wanted) — with the columns "Project phase", "Subproject", "Quantity", "Total in
local currency", and "Total". The "Project phase" and "Subproject" cells
SHALL be combo boxes limited to the project's configured phases/subprojects
(plus an empty entry), opened by a single click; their headers and cells
SHALL be left-aligned, while the "Quantity", "Total in local currency", and
"Total" headers and cells SHALL be right-aligned. The "Quantity" cell SHALL
accept a user-entered number. The row count SHALL be variable: a new empty
row SHALL be inserted before the last row when the second-to-last row is
filled, so new entries are made in the second-to-last row. The "Total in
local currency" (quantity x unit price in the item's currency) and "Total"
(converted into the project's primary currency) columns SHALL be computed,
not editable, and SHALL be visually distinguished by color. The grand
totals in local currency and in the project's currency SHALL be shown in the
table's last (read-only) row labeled "Grand total", and the table's height
SHALL follow the row count automatically.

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
- **THEN** the allocation table is placed directly below the Notes text field with no gap between them (the panel layout uses spacing 0 with explicit spacers only where gaps are wanted, as in the project detail view)
