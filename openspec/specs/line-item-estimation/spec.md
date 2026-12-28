# line-item-estimation Specification

## Purpose

Lets users capture the cost-driving line items of a project — each with a description, quantity, and unit price — and computes the project total from them.

## Requirements

### Requirement: Add a line item with valid values
The system SHALL add a line item only when it has a quantity greater than
zero, a unit price of any sign (a negative unit price is a credit /
Gutschrift), and a CBS code matching a lowest-level (childless) entry of
the project's CBS template; the Description text SHALL be optional. Line
items are captured in the detail panel beside the items tree, opened in
create mode by the Add item toolbar action.

#### Scenario: Adding a valid line item
- **WHEN** the user fills the detail panel with an optional Description text, a positive quantity, a unit price, and the CBS code of a lowest-level entry from the project's template, then activates Save
- **THEN** the line item is added to the project with that code and shown in the project's line-item tree

#### Scenario: Adding without Details
- **WHEN** the user saves the detail panel with an empty Description text but otherwise valid values
- **THEN** the line item is added with an empty Description text

#### Scenario: Rejecting invalid values
- **WHEN** the user activates Save with a quantity of zero or less or no CBS code
- **THEN** the line item is not added and an error message is shown in the panel

#### Scenario: Rejecting a CBS code outside the template
- **WHEN** the user activates Save with a CBS code that is not an entry of the project's template
- **THEN** the line item is not added and an error message is shown in the panel

#### Scenario: Rejecting a CBS code of a higher level
- **WHEN** the user activates Save with a CBS code that belongs to an entry which has child entries
- **THEN** the line item is not added and an error message is shown in the panel

#### Scenario: Entering a credit
- **WHEN** the user saves a line item with quantity 1 and unit price -50.00
- **THEN** the line item is stored with the negative unit price and its total is -50.00

### Requirement: Edit an existing line item
The system SHALL allow editing the Details text, quantity, unit price, and
CBS code of an existing line item, subject to the same validity rules as
adding, including the lowest-level CBS code rule. Selecting a line item's
row SHALL open the detail panel beside the items tree in edit mode,
prefilled with the item's current values.

#### Scenario: Editing a line item
- **WHEN** the user selects a line-item row, changes its values to valid ones in the detail panel, and activates Save
- **THEN** the line item is updated and the project total reflects the new values

#### Scenario: Rejecting invalid edits
- **WHEN** the user activates Save with a quantity of zero or less or a CBS code outside the project's template or of a higher level
- **THEN** the line item is not changed and an error message is shown in the panel

### Requirement: Remove a line item
The system SHALL ask for confirmation before removing a line item; only on
confirmation SHALL the line item be removed from the project.

#### Scenario: Deleting a line item
- **WHEN** the user deletes a line item and confirms the confirmation dialog
- **THEN** the line item is removed from the project and the project total is recomputed without it

#### Scenario: Cancelling the deletion
- **WHEN** the user deletes a line item and cancels the confirmation dialog
- **THEN** the line item is kept, the selection and the detail panel stay unchanged

### Requirement: Compute the project total
The system SHALL display the project total as the sum of quantity × unit price over all line items, formatted as a currency amount per the active number format, on the project root row's "Grand total" cell of the line-item tree; the detail view header SHALL NOT show a separate "Total" line.

#### Scenario: Total with several line items
- **WHEN** a project has line items of 2 × 50.00 and 3 × 10.50
- **THEN** the displayed project total is 131.50

#### Scenario: Total of an empty project
- **WHEN** a project has no line items
- **THEN** the displayed project total is 0.00

### Requirement: Show the CBS code with each line item
The system SHALL display the project's line items in a hierarchical tree
widget (QTreeWidget) with a header row and the columns CBS code,
Description, Qty, Unit price, and Total; rows are selectable
(whole-row selection, selected row highlighted), and the Delete action in
the toolbar applies to the selected line-item row.

#### Scenario: Viewing line items with codes
- **WHEN** the project detail view shows line items that have CBS codes
- **THEN** each line-item row displays its (possibly numbered) CBS code in the first column below its CBS entry in the tree

#### Scenario: Line-item table with header
- **WHEN** the project detail view shows line items
- **THEN** the line items are shown as rows of a tree widget under a header row with the columns CBS code, Description, Qty, Unit price, Total, and selecting a row plus Delete removes that row

### Requirement: Edit line items in a detail panel
The system SHALL show an editable line-item detail panel beside the items
tree, oriented at the project detail panel: a CBS code picker whose dropdown
opens with a search field at its top edge, fields Description, Qty, and Unit
price, Save and Delete buttons, a close symbol in its top-right corner, and a
user-adjustable persisted width. The panel SHALL support a create mode
(Add item action) and an edit mode (row selection).

#### Scenario: Selecting a row opens the panel
- **WHEN** the user selects a line-item row
- **THEN** the detail panel shows that item's values in editable fields

#### Scenario: Closing the panel
- **WHEN** the user activates the close symbol
- **THEN** the panel is hidden and the tree remains usable

#### Scenario: Panel width persists
- **WHEN** the user drags the panel's left edge to a new width and restarts the application
- **THEN** the panel reopens at the adjusted width

#### Scenario: Legacy code must be reassigned
- **WHEN** the user opens a legacy line item whose CBS code belongs to an entry with children in the panel and activates Save without changing the code
- **THEN** the line item is not changed and an error message asks for a lowest-level entry

### Requirement: Configure the line-item table columns
The system SHALL let users choose the visible columns in the items table
via a popup menu opened from the gear button at the header's right end,
directly under the button. The menu SHALL list the configurable line-item
columns as checkable entries; setting a checkmark shows the column, removing
it hides the column, and every change SHALL be applied immediately. The
menu SHALL NOT offer drag'n'drop reordering of its entries; the column
order is changed by dragging the header sections. The menu's size SHALL
adapt automatically to its content, with a sufficient margin around the
entry list, and its background SHALL be the same gray as the other
dialogs. The CBS code column SHALL always be visible and first and SHALL
NOT be configurable in the menu. The "Local total" column SHALL NOT be
listed in the menu (it keeps its stored, by default hidden, visibility).
The dynamic phase/subproject cost columns SHALL NOT be listed in the menu.
The visible columns and the column order SHALL be persisted in the
preferences and restored on the next start. The items table SHALL NOT have
a Details column and SHALL NOT have a static "Total" column (the
project-currency total lives in the dynamic "Grand total" column). Persisted
configurations naming removed columns SHALL be tolerated: unknown keys are
ignored.

#### Scenario: Hiding and reordering columns
- **WHEN** the user unchecks a column in the columns menu
- **THEN** the items table hides that column immediately and the configuration is stored and restored on the next start
- **WHEN** the user reorders the columns by dragging header sections
- **THEN** the items table shows the columns in the new order and the order is stored

#### Scenario: The menu does not reorder by drag'n'drop
- **WHEN** the user drags an entry in the columns menu
- **THEN** the entries do not move (the menu offers no drag'n'drop reordering)

#### Scenario: Menu size adapts to the content
- **WHEN** the columns menu is opened
- **THEN** the menu is as large as its entries need, with a sufficient margin around the list (no fixed minimum width or height)

#### Scenario: Menu background matches the dialogs
- **WHEN** the columns menu is opened
- **THEN** its background is the same gray as the other dialogs

#### Scenario: CBS code stays first
- **WHEN** the stored configuration does not contain the CBS code column or places it elsewhere
- **THEN** the CBS code column is still shown as the first column

#### Scenario: Group columns are not configurable in the menu
- **WHEN** the columns menu of the line-item table is opened
- **THEN** it lists only the configurable line-item columns: the CBS code entry is checked and not changeable, and the "Local total" and the phase/subproject cost columns are not listed

#### Scenario: Stored configuration names the removed Details column
- **WHEN** a persisted column configuration still contains the `details` key from before its removal
- **THEN** the key is ignored and the items table shows the remaining configured columns without error

#### Scenario: Stored configuration names the removed static Total column
- **WHEN** a persisted column configuration still contains the `total_default` key from before the static "Total" column was removed
- **THEN** the key is ignored and the items table shows the remaining configured columns; the project-currency total is shown in the "Grand total" column

### Requirement: Line-item table columns are content-fitted and user-resizable
The line-item table (items tree) SHALL size every column to its content
plus the fixed spacing allowance and SHALL NOT stretch the last column to
fill the available width. Column widths SHALL follow the content
automatically. The user SHALL be able to adjust any column's width by
dragging its header boundary; the dragged width SHALL apply immediately,
never below the content minimum, and persist where a stable key exists.

#### Scenario: Last column does not stretch
- **WHEN** the line-item table is shown in a wide window
- **THEN** the columns are content-fitted and the table does not fill the whole width, unless the user has widened columns manually

#### Scenario: Columns grow with the content
- **WHEN** a line item with a long description is added to the project
- **THEN** the Description column grows to fully show the text and is never narrower than its content

#### Scenario: User drag resizes and persists
- **WHEN** the user drags a column boundary of the line-item table
- **THEN** the column takes the dragged width (clamped at the content minimum, never narrower than its content) and registry-column widths are persisted and restored on restart

### Requirement: Show line items in a hierarchical CBS view
The system SHALL display the project's line items in a hierarchy of the
template's CBS entries: the tree SHALL show every entry whose subtree
contains at least one line item plus all of its ancestor entries. Each
entry row SHALL show the entry's code, its localized title, and the
aggregated Total of all line items in its subtree. Each line item SHALL
appear as a child row of its entry and SHALL show its own text in the
Description column (the Details column no longer exists).

#### Scenario: Aggregated higher levels
- **WHEN** a project has line items assigned to leaf entries below a common parent entry
- **THEN** the parent entry's row shows the sum of those line items' totals in the Total column

#### Scenario: Only costed entries and their parents shown
- **WHEN** the template contains entries without any costs in their subtree
- **THEN** those entries are not shown in the tree

#### Scenario: Entry row columns
- **WHEN** an entry row is shown in the tree
- **THEN** only the CBS code, the Description (entry title), and the aggregated Total columns carry content; Qty and Unit price stay empty

#### Scenario: Line-item row shows its text in the Description column
- **WHEN** a line-item row is shown in the tree
- **THEN** the row's Description column shows the line item's own text and there is no separate Details column

### Requirement: Number and mark line items in the CBS hierarchy
Line items assigned to a CBS entry SHALL be numbered consecutively in
storage order, starting at 1; the number SHALL be displayed with two
digits, so the displayed codes are `<code>.01`, `<code>.02`, ... — also
when the entry has only one line item. Toolbar buttons SHALL expand or
collapse all entry nodes, with the state kept for the session. A legacy
line item whose CBS code belongs to an entry with children SHALL be shown at
that entry's node and marked with a warning icon.

#### Scenario: Numbering duplicate codes
- **WHEN** an entry has two line items assigned to its code
- **THEN** the line-item rows display the codes `<code>.01` and `<code>.02`

#### Scenario: Single item keeps the plain code
- **WHEN** an entry has exactly one line item
- **THEN** the line-item row displays `<code>.01` — the numbering starts at 01 (two digits) also for a single item

#### Scenario: Expand and collapse all
- **WHEN** the user activates the Collapse all toolbar button
- **THEN** all entry nodes are collapsed; activating Expand all expands them again

#### Scenario: Legacy higher-level code marked
- **WHEN** a stored line item has a CBS code of an entry with children
- **THEN** the line-item row is shown at that entry's node and marked with a warning icon

### Requirement: Expand the CBS hierarchy to a chosen level
The project detail cost tree SHALL offer an Expand-to-level toolbar action
that opens a menu directly below the toolbar button, listing every level
present in the tree as "Level 1", "Level 2", … up to the tree's maximum
depth (the project root node is level 1, top-level entries are level 2);
choosing a level shows exactly the rows up to that level, keeping the
expansion state for the session. The project root node SHALL follow the same
level rule as every other node.

#### Scenario: Show the first two levels
- **WHEN** the user opens the Expand-to-level menu and chooses Level 2
- **THEN** all rows up to level 2 (project node plus top-level entry rows) are visible and deeper nodes are collapsed

#### Scenario: Show only the top level
- **WHEN** the user opens the Expand-to-level menu and chooses Level 1
- **THEN** only the project root row is visible

#### Scenario: Collapsed project root is re-expanded by the action
- **WHEN** the user collapses the project root node manually and then chooses Level 3 in the Expand-to-level menu
- **THEN** the project root is expanded again and all rows up to level 3 are visible

#### Scenario: Choose a level beyond the tree depth
- **WHEN** the user chooses the highest level offered in the menu (the tree's maximum depth, at or beyond the deepest entry)
- **THEN** all nodes are expanded

#### Scenario: Cancel the level picker
- **WHEN** the user closes the Expand-to-level menu without choosing a level
- **THEN** the tree does not change

#### Scenario: Menu lists exactly the levels present in the tree
- **WHEN** the user opens the Expand-to-level menu of a tree with maximum depth 4
- **THEN** the menu contains exactly the entries Level 1, Level 2, Level 3, and Level 4

### Requirement: Currency per line item
Every line item SHALL carry a currency chosen from the configured
currencies; the line-item panel's currency picker SHALL default to the
project's primary currency. A line item saved with a currency different
from the project's primary currency SHALL use that project's exchange-rate
table for conversion.

#### Scenario: Default currency
- **WHEN** the user adds a line item without changing the currency picker
- **THEN** the line item is stored with the project's primary currency and no exchange-rate row is needed

#### Scenario: Foreign currency
- **WHEN** the user picks EUR for a line item of a CHF project and saves
- **THEN** the line item is stored with currency EUR and the project's exchange-rate table gains an EUR row

### Requirement: Convert line-item totals into the project currency
The system SHALL convert every line item's total into the project's primary
currency using the project's exchange-rate table: positive totals (costs) with
the buy price, negative totals (credits) with the sell price, and totals in
the primary currency itself unchanged (rate 1). The converted value SHALL be
stored in an additional field (`total_default`) on the line item and SHALL be
recomputed whenever the item, its currency, the rates, or the project's
primary currency change.

#### Scenario: Cost in a foreign currency
- **WHEN** a line item totals 100 EUR and the EUR buy price is 1.10
- **THEN** its stored converted total is 110.00 in the project currency

#### Scenario: Credit in a foreign currency
- **WHEN** a line item totals -100 EUR and the EUR sell price is 1.05
- **THEN** its stored converted total is -105.00 in the project currency

### Requirement: Show both totals in the line-item tree
The line-item tree SHALL have the additional columns Currency and
"Local total" (the line item's own currency), plus the dynamic
"Grand total" column as the last column on the far right carrying the
converted total in the project's primary currency (the former static "Total"
column is removed as redundant). Item rows SHALL show their currency
code, their total in the item's currency (a zero total SHALL be shown as
"-"), and the converted total in the "Grand total" column. Aggregation
SHALL happen exclusively over the converted totals in the project's primary
currency; entry rows SHALL show "-" in the "Local total" column.

#### Scenario: Entry rows aggregate in the project currency only
- **WHEN** a CBS entry row has line items in different currencies in its subtree
- **THEN** the entry row shows the sum of the converted totals in the "Grand total" column and shows "-" in the "Local total" column

#### Scenario: Mixed-currency project
- **WHEN** a CHF project has a 100 EUR line item (buy 1.10) and a 50 CHF line item
- **THEN** the item rows show 100.00 € / 110.00 CHF and 50.00 CHF / 50.00 CHF in the local/"Grand total" columns, and the project total is 160.00 CHF

#### Scenario: Default column visibility
- **WHEN** the items tree is shown with no saved column configuration
- **THEN** the "Qty", "Unit price", and "Local total" columns are hidden and the "Grand total" column is visible

#### Scenario: Total column follows rate changes
- **WHEN** the user changes a buy price in the exchange-rate dialog of an open project
- **THEN** the "Grand total" column of the open project view shows the recomputed converted totals

#### Scenario: Items-tree header shows the renamed label
- **WHEN** the items tree is shown
- **THEN** the local-currency total column header reads "Local total"

### Requirement: Show computed totals in the line-item panel
The line-item detail panel's cost (allocation) table SHALL show the computed
local-currency total column and the project-currency "Total" column
according to the item's state (see scenarios). The visibility and labels
SHALL be recomputed whenever the item is shown, the "Use unit of measure"
checkbox is toggled, or the picked currency changes. The totals SHALL be
recomputed whenever Qty, Unit price, the picked currency, or the project's
exchange-rate table changes while the panel is open, and SHALL NOT be
editable fields.

#### Scenario: Totals follow Qty and Unit price edits
- **WHEN** the user edits Qty or Unit price in the line-item panel
- **THEN** the local total and "Total" cells show the recomputed values immediately

#### Scenario: Totals follow the picked currency
- **WHEN** the user picks a different currency in the panel
- **THEN** the local total is shown in that currency and "Total" uses its exchange rate

#### Scenario: Totals follow exchange-rate changes
- **WHEN** the user changes a buy price in the exchange-rates dialog while a line-item panel of the project is open
- **THEN** the panel's "Total" cell shows the recomputed converted total

#### Scenario: Fields are read-only
- **WHEN** the user tries to edit a total cell
- **THEN** the cell is read-only and does not accept input

#### Scenario: Same currency with unit of measure
- **WHEN** a line item uses a unit of measure and its currency is the project's currency
- **THEN** the cost table shows one total column labeled "Total" in the item's currency; the project-currency "Total" column is hidden

#### Scenario: Foreign currency with unit of measure
- **WHEN** a line item uses a unit of measure and its currency differs from the project's currency
- **THEN** the cost table shows a "Local total" column in the item's currency and a "Total" column with the converted amount in the project's currency

#### Scenario: Direct costs in the project currency
- **WHEN** a line item uses no unit of measure (direct costs) and its currency is the project's currency
- **THEN** both total columns are hidden; the cost appears in the quantity column

#### Scenario: Direct costs in a foreign currency
- **WHEN** a line item uses no unit of measure and its currency differs from the project's currency
- **THEN** the local-total column is hidden and only the converted "Total" column is shown

#### Scenario: Toggling unit of measure or currency updates the columns
- **WHEN** the user toggles "Use unit of measure" or picks another currency in an open line-item panel
- **THEN** the column visibility and labels are updated immediately

### Requirement: Drill down the CBS code picker level by level
The line-item panel's CBS code picker SHALL offer only lowest-level entries
of the project's CBS template as selectable codes. The picker field SHALL
display the selected code independently of the shown level. When the
picker's dropdown is opened, only the first-level entries SHALL be listed;
clicking an entry with children SHALL open the next level below that entry
and keep the dropdown open; clicking a lowest-level entry SHALL select its
code.

#### Scenario: Dropdown opens at the first level
- **WHEN** the user opens the CBS code picker's dropdown
- **THEN** only the first-level entries of the project's CBS template are listed

#### Scenario: Clicking an entry opens the next level
- **WHEN** the user clicks an entry with children in the CBS code picker's dropdown
- **THEN** the dropdown shows that entry's children (the next level) and stays open

#### Scenario: Clicking a lowest-level entry selects its code
- **WHEN** the user clicks a lowest-level entry in the CBS code picker's dropdown
- **THEN** the entry's code is selected, the field shows it, and the dropdown closes

### Requirement: Search the CBS code picker
The CBS code picker's dropdown SHALL have a search field at its top edge,
above the entry list. Typing SHALL filter the candidate lowest-level
entries by CBS code and by the entries' descriptions in the CBS template
(including ancestor descriptions); clearing the field SHALL restore the
level view. The field SHALL be empty when the dropdown opens.

#### Scenario: Search field is part of the dropdown popup
- **WHEN** the user opens the CBS code picker's dropdown
- **THEN** a search field is shown at the top of the popup, above the listed entries

#### Scenario: Search filters by code and description
- **WHEN** the user types into the dropdown's search field
- **THEN** only lowest-level entries whose code or description (or an ancestor's description) contains the text are listed

### Requirement: Show the item's CBS code in the picker field
When the line-item panel opens for an existing line item, the CBS code picker
field SHALL display that item's CBS code (code and title), even when the code
is not part of the currently shown dropdown level. The field SHALL be empty
only for new entries.

#### Scenario: Existing item's code is shown in the picker field
- **WHEN** the panel opens for a line item whose CBS code is assigned
- **THEN** the CBS code picker field displays that code (code and title)

#### Scenario: New entry's picker field is empty
- **WHEN** the user activates Add item
- **THEN** the CBS code picker field is empty until a code is picked

#### Scenario: Saving a new entry without a code fails
- **WHEN** the user saves a new line item without picking a CBS code
- **THEN** nothing is stored and an error message says the CBS code must not be empty

### Requirement: Size the CBS code picker dropdown to its content
The CBS code picker's dropdown height SHALL adapt to the listed entries
(all of them when they fit, including the search field) and SHALL NOT exceed
the application window's bounds.

#### Scenario: Dropdown height follows its content
- **WHEN** the dropdown lists few entries
- **THEN** its height fits the listed entries and the search field, without reserving space for hidden rows

#### Scenario: Dropdown stays inside the application window
- **WHEN** the dropdown lists many entries (e.g. a broad search result) that would extend past the window's bottom edge
- **THEN** the dropdown's height is capped so it does not exceed the application window's bounds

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

### Requirement: Allocate a line item to project phases and subprojects
A line item SHALL be allocatable to combinations of the project's phases and
subprojects. Each saved allocation row SHALL carry both a phase and a
subproject (rows where the phase or the subproject is not set SHALL be deleted
when Save is activated, not stored); the row SHALL carry a quantity and the
(phase, subproject) combination SHALL be unique per line item. The line
item's own quantity SHALL be the sum of its allocation quantities, so line
and project totals are unchanged.

#### Scenario: Store allocations on save
- **WHEN** the user edits the allocation table of a line item and activates Save
- **THEN** the allocation rows with both a phase and a subproject are stored with the line item and the item's quantity is the sum of the row quantities

#### Scenario: Duplicate combination is rejected
- **WHEN** the user enters the same phase/subproject combination in two rows and activates Save
- **THEN** nothing is stored and the panel shows a validation error

#### Scenario: Incomplete rows are deleted on save
- **WHEN** the user activates Save with allocation rows where the phase or the subproject is not set
- **THEN** those rows are not stored and disappear from the reloaded panel; only complete rows count toward the item's quantity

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

### Requirement: Show project-currency costs grouped by phase and subproject in the line-item tree
The line-item tree SHALL show, after its static columns, the costs in the
project's currency grouped in two levels: the first level groups the columns
by "Project phase" and is shown as a labeled band above the column headers
(one band per phase, spanning the phase's columns), painted exactly like the
tree's own header row (the same lighter gray as the other column captions,
via the style's header-section painting); the second level is, inside each
phase group, one column per configured subproject, each column headed with
its subproject's name. After all subproject columns of a phase SHALL follow
a "Total" column for that phase, and the last column on the far right SHALL
always be the "Grand total" (also for projects without phases/subprojects).
A column of the pair (phase, subproject) SHALL show the line item's converted
allocation total for exactly that combination, or "-" when there is none; the
phase "Total" column SHALL sum all of the phase's allocations (shown as "-"
when zero); the "Grand total" column SHALL sum all of the item's
allocations (shown as "-" when zero). Entry rows SHALL aggregate each group
column over their child rows. Each phase span in the band SHALL carry an
MS-Excel-style boxed toggle button aligned to the RIGHT edge of the span (the
phase boundary, 4 px margin) — "[-]" while the phase is expanded (click
collapses it), "[+]" while collapsed (click expands it). While a phase is
collapsed, only its "Total" column of that group SHALL be shown, and no gap
SHALL appear in the table (the phase's subproject columns are removed from
the layout, the remaining columns shift left seamlessly, and the band spans
stay aligned with the header sections). The phase "Total" columns and the
"Grand total" column SHALL be rendered in bold, the "Total" columns
additionally in italic (header and cells).

#### Scenario: Grouped columns with grand totals
- **WHEN** the project has phases and subprojects and the line-item tree is shown
- **THEN** the tree header shows a phase band above the column headers painted like the header row (same gray), each phase group contains one column per subproject headed with the subproject's name followed by the phase's "Total" column, the last column is the "Grand total", entry rows aggregate the group columns over their subtree, and item rows show their allocated totals in the matching (phase, subproject) column ("-" where a combination has no cost)

#### Scenario: Phase group collapsed and expanded
- **WHEN** the user clicks a phase's band span (or its [-]/[+] button at the span's right edge)
- **THEN** the phase's subproject columns disappear and only its "Total" column of the group remains shown, the band span shrinks to it and stays aligned with the header (no gap), and the button shows "[+]"; clicking again expands the group, shows all its columns again, and the button shows "[-]"

#### Scenario: Total columns are bold, phase totals also italic
- **WHEN** the line-item tree shows phase "Total" columns and the "Grand total" column
- **THEN** the headers and cells of these columns are bold, and the phase "Total" columns are additionally italic

#### Scenario: Missing or zero costs are shown as a dash
- **WHEN** the line-item tree shows a cost cell whose amount is zero or missing (a (phase, subproject) column without allocation, a zero phase "Total", a zero "Grand total", a zero "Total in local currency")
- **THEN** the cell shows "-" instead of an empty string or "0.00"

### Requirement: Dynamic group columns stay out of the persisted column configuration
The items tree's dynamic group columns (the phase/subproject columns appended
beyond the configured columns) SHALL take part in the automatic layout but SHALL
NOT be persisted in the column width or order settings, and they SHALL NOT
break capturing, saving, or restoring the configured columns' widths and order.

#### Scenario: Group columns with persisted column settings
- **WHEN** the items tree shows dynamic group columns and persisted column widths/order exist
- **THEN** opening the project, dragging a configured column, and saving a line item all work without error, the tree shows its rows, and the persisted width/order contain only the configured columns

### Requirement: Combo-cell picks in the allocation table keep their ids through save
Picking a phase or subproject in a combo cell of the allocation table via its
combo editor SHALL store both the entry's id and its name in the cell, and
activating Save SHALL store the allocation rows with those ids (not as
unassigned). Appending a new empty row when the last row is filled SHALL NOT
interrupt the delegate's cell write.

#### Scenario: Phase and subproject survive a save
- **WHEN** the user picks a phase and a subproject in the first row's combo cells and activates Save
- **THEN** the allocation row is stored with that phase and subproject id, and the reloaded panel shows the picked names (not the empty entry)

### Requirement: Edit mode of the allocation table ends with an empty row
Opening an existing line item in the line-item panel SHALL show its stored
allocation rows followed by one empty row at the end of the allocation table,
so further cost rows can be added; filling the last row SHALL append the
next empty row automatically, as in create mode.

#### Scenario: Existing item can be extended with another cost row
- **WHEN** the user opens an existing line item whose allocation table rows are all filled
- **THEN** the table ends with one empty row, and filling it and activating Save stores the additional allocation row

### Requirement: Edit the unit of measure in the detail panel
The system SHALL show a "Unit of measure" combobox in the line-item detail
panel directly above the "Unit price" field. The combobox SHALL list the
configured units (displayed as "code (label)") followed by an empty
"no unit" entry; new line items SHALL default to "no unit", and an existing
line item's panel SHALL be prefilled with its stored unit. Activating Save
SHALL persist the picked unit on the line item (the empty entry clears
it), subject to the unit-exists rule.

#### Scenario: Picking a unit for a new line item
- **WHEN** the user opens the panel for a new line item, picks "h" in the "Unit of measure" combobox above the "Unit price" field, fills the other fields, and activates Save
- **THEN** the line item is stored with unit code "h"

#### Scenario: Editing an existing line item's unit
- **WHEN** the user selects a line-item row, changes the "Unit of measure" combobox to "pc", and activates Save
- **THEN** the line item is updated with unit code "pc"

#### Scenario: Clearing the unit
- **WHEN** the user changes the "Unit of measure" combobox of an existing item to the empty entry and activates Save
- **THEN** the line item's unit is cleared

#### Scenario: Prefilled panel
- **WHEN** the user selects a line item whose stored unit is "h"
- **THEN** the detail panel's "Unit of measure" combobox shows "h"

### Requirement: Optional use of the unit of measure per line item
The system SHALL store a boolean ``use_unit`` on every line item (default
true). The line-item detail panel SHALL show a "Use unit of measure"
checkbox directly above the "Unit of measure" combobox; new line items
SHALL default to checked. Unchecking the checkbox SHALL gray out and lock
the "Unit of measure" combobox and the "Unit price" field (their values
stay but cannot be edited); checking it again SHALL re-enable them.

#### Scenario: Locking the unit fields
- **WHEN** the user unchecks "Use unit of measure" in the detail panel
- **THEN** the "Unit of measure" combobox and the "Unit price" field are disabled (grayed out, not editable) and the allocation table's cost column is headed "Total" when the item's currency is the project's currency, otherwise "Local total"

#### Scenario: Re-enabling
- **WHEN** the user checks "Use unit of measure" again
- **THEN** the combobox and the price field are editable again and the allocation table's column is headed "Quantity" again

### Requirement: Direct cost entry when the unit of measure is deactivated
When ``use_unit`` is false, the allocation table's quantity column SHALL
accept the cost in the item's local currency directly (any sign, so credits
are possible); the row's "Local total" SHALL be that amount
and "Total" SHALL convert it into the project's primary currency. The line
item's total SHALL be the sum of the entered costs (no multiplication with
a unit price), and the items tree SHALL show "-" in the Qty and Unit price
columns of such an item while its total columns show the amount. When
``use_unit`` is true, quantity x unit price SHALL apply as before. The
quantity/cost column SHALL be headed "Total" when the item's currency is the
project's primary currency, and "Local total" when it differs.

In direct-cost mode, the entered costs SHALL be displayed with the item's
currency appended (display only — editing keeps the raw number), and the
last row's cost cell SHALL show the computed grand total of the entered costs,
also with the currency appended.

#### Scenario: Entering a direct cost
- **WHEN** the user unchecks "Use unit of measure", enters 200.00 in the cost column of an allocation row, and activates Save
- **THEN** the line item is stored with use_unit false and its total is 200.00 in the item's currency

#### Scenario: Direct credit
- **WHEN** the user enters -50.00 as a direct cost with the unit of measure deactivated and activates Save
- **THEN** the line item's total is -50.00

#### Scenario: Quantity x unit price when activated
- **WHEN** the user keeps "Use unit of measure" checked, enters quantity 8 and unit price 120.00, and activates Save
- **THEN** the line item's total is 960.00 as before

#### Scenario: Tree row of a direct-cost item
- **WHEN** a line item with use_unit false is shown in the items tree
- **THEN** its Qty and Unit price cells show "-" and its total cells show the direct amount

#### Scenario: Direct cost column label matches the project currency
- **WHEN** the unit of measure is deactivated and the item's currency is the project's currency
- **THEN** the cost input column is headed "Total"

#### Scenario: Direct cost column label in a foreign currency
- **WHEN** the unit of measure is deactivated and the item's currency differs from the project's currency
- **THEN** the cost input column is headed "Local total"

#### Scenario: Grand total in the cost column's last cell
- **WHEN** direct costs are entered in several allocation rows with the unit of measure deactivated
- **THEN** the last row's cost cell shows the sum of the entered costs with the item's currency appended, in both the project-currency and the foreign-currency case

#### Scenario: Costs display with the currency, editing stays raw
- **WHEN** a direct cost is entered in a cost cell with the unit of measure deactivated
- **THEN** the cell displays the amount with the item's currency appended, and opening the editor shows the raw number without the currency

### Requirement: Project root node and decluttered detail header
The line-item tree SHALL have the project itself as its topmost node with the
CBS code "Project" (translated); all entry rows SHALL be children of that
node, and the project row SHALL show the aggregated project total in its
"Grand total" column. The header of the project detail view SHALL show only
the project title — no CBS template name next to it and no "Total" line under
the heading.

#### Scenario: Project node is the tree root
- **WHEN** a project detail view is shown
- **THEN** the topmost tree row carries the CBS code "Project" and all entry rows are its children

#### Scenario: Project node shows the project total
- **WHEN** a project has line items of 2 × 50.00 and 3 × 10.50
- **THEN** the project root row's "Grand total" column shows the sum 131.50 (formatted per the active number format)

#### Scenario: Header shows only the project title
- **WHEN** the project detail view is displayed
- **THEN** the project's name is shown as the heading, with no template name right of it and no total line under it
