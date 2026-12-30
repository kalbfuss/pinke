# project-cost-summary Specification

## Purpose

Lets users analyze a project's allocated costs as a read-only pivot table by CBS cost type, top-level CBS element, project phase, and subproject without losing incomplete or legacy amounts.

## Requirements

### Requirement: Calculate allocated costs in the project currency
The system SHALL calculate pivot amounts from line-item allocations. Unit-based allocations SHALL use allocation quantity × unit price; direct-cost allocations SHALL use their entered amount. Each allocation SHALL be converted independently into the project's primary currency before aggregation.

#### Scenario: Unit-based allocations
- **WHEN** a line item with quantity 2 and unit price 50 is split into two allocations of quantity 1
- **THEN** each allocation contributes 50 in the item currency before conversion and the two pivot cells sum to 100 after conversion

#### Scenario: Direct costs and credits use their own conversion direction
- **WHEN** direct-cost allocations contain a positive amount and a negative credit in a foreign currency
- **THEN** the positive amount uses the project's buy rate, the credit uses its sell rate, and each converted amount is aggregated independently

### Requirement: Group rows by direct CBS type and top-level ancestor
The system SHALL use the type stored on each line item's directly assigned CBS entry as the first row level and that entry's top-level ancestor as the second level. Types SHALL NOT be inherited from ancestors. Cost types SHALL be ordered direct, indirect, reserves, then Not assigned; CBS rows SHALL follow template order and omit entries without line items.

#### Scenario: Leaf type differs from its ancestor type
- **WHEN** a line item is assigned to a direct child entry whose top-level ancestor is indirect
- **THEN** its amount appears under the Direct cost type and that top-level ancestor, not under Indirect

#### Scenario: One ancestor has differently typed descendants
- **WHEN** line items below the same top-level entry use direct and indirect child entries
- **THEN** the top-level entry appears once under Direct and once under Indirect with the respective amounts

#### Scenario: Missing leaf type is not inherited
- **WHEN** the directly assigned entry has no type but its parent has a type
- **THEN** the amount appears under Not assigned rather than the parent's type

### Requirement: Group columns by phase and subproject
The system SHALL use project phases as the first column level and subprojects as the second level, each in configured order. Every configured phase/subproject combination SHALL have a detail column, including combinations without costs.

#### Scenario: Complete phase and subproject matrix
- **WHEN** a project has two phases and two subprojects
- **THEN** the summary provides four phase/subproject detail columns in configured order

#### Scenario: Combination without an allocation
- **WHEN** one configured phase/subproject combination has no allocated amount
- **THEN** its detail column remains present and its empty cells follow the zero-display rule

### Requirement: Retain unassigned, unknown, and legacy amounts
The system SHALL NOT drop amounts because classifications are incomplete. Missing cost types and missing phase or subproject IDs SHALL use localized Not assigned groups. Unresolvable CBS codes SHALL use an Unknown second-level row under Not assigned. Legacy items without allocation rows SHALL count as one wholly unassigned allocation.

#### Scenario: Unknown CBS code
- **WHEN** a line item references a code absent from the project's CBS template
- **THEN** its amount appears in an Unknown row under Not assigned and remains included in all applicable totals

#### Scenario: Partially unassigned allocation
- **WHEN** an allocation has only a phase, only a subproject, or neither
- **THEN** its amount appears in the corresponding Not assigned phase and/or subproject group without being omitted or duplicated

#### Scenario: Legacy item without allocations
- **WHEN** a legacy line item has no allocation rows
- **THEN** its whole quantity or direct-cost amount is treated as one allocation with no phase and no subproject, matching the existing cost editor

### Requirement: Hide first pivot levels independently
The system SHALL provide independent switches for hiding the cost-type row level and the phase column level. The second level SHALL move up and amounts SHALL be summed across the hidden level. Both switches SHALL work independently and together without changing stored data.

#### Scenario: Hide cost types
- **WHEN** the cost-type switch is activated while one top-level CBS element has direct and indirect amounts
- **THEN** those amounts combine into one row for that top-level CBS element and the cost-type groups disappear

#### Scenario: Hide phases
- **WHEN** the phase switch is activated while one subproject has amounts in two phases
- **THEN** those amounts combine into one column for that subproject and the phase groups disappear

#### Scenario: Restore both levels
- **WHEN** both switches have been activated and then deactivated
- **THEN** the original cost-type/top-level CBS rows and phase/subproject columns return with their unaggregated amounts

### Requirement: Show group subtotals and overall totals
The system SHALL show cost-type group rows as subtotals, a Total column per visible phase, row totals in the rightmost Grand total column, column totals in the bottom Grand total row, and one grand total at their intersection. Hidden-level subtotals SHALL disappear without changing the grand total. Amounts SHALL be summed before locale-aware currency formatting; zero or missing detail cells SHALL display `-`.

#### Scenario: Totals reconcile without double counting
- **WHEN** several cost types, CBS elements, phases, and subprojects contain amounts
- **THEN** group subtotals, row totals, column totals, and the grand total each equal the sum of their underlying detail amounts and the grand total equals the converted project total

#### Scenario: Hidden-level subtotals disappear
- **WHEN** a first level is hidden while its groups have nonzero subtotals
- **THEN** those group subtotals disappear and the remaining row, column, and grand totals still include all underlying amounts

#### Scenario: Zero and missing detail amounts
- **WHEN** a detail cell has no allocation or allocates a net zero amount
- **THEN** the cell displays `-` while its row remains present if it has line items and total cells show their computed amounts

### Requirement: Keep the pivot read-only
The system SHALL NOT create, modify, or delete project, CBS, line-item, allocation, phase, subproject, currency, or exchange-rate data when a summary is opened, its switches are changed, or it is refreshed.

#### Scenario: Interactive summary operations do not mutate the estimate
- **WHEN** a user opens a summary, toggles both switches, and activates Refresh
- **THEN** the stored project data and line-item totals remain unchanged and the pivot cells do not accept editing

### Requirement: Fit summary column widths to content
The system SHALL size every visible summary column to its content (header label and cell texts) plus a spacing allowance to the neighboring columns. Dragged widths SHALL be clamped at the content minimum and persisted. The table SHALL NOT stretch to fill the window; unused space SHALL stay empty at the right.

#### Scenario: Window wider than the table
- **WHEN** the window is widened while the summary columns fit their content
- **THEN** no column grows to absorb the extra space and the area right of the last column stays empty

#### Scenario: Dragged width survives a rebuild and a restart
- **WHEN** the user drags a column wider and then toggles a level switch or restarts the app
- **THEN** the dragged width is kept, never narrower than the column's content minimum

### Requirement: Collapse phase column groups
The system SHALL show an interactive group band above the summary header with a boxed toggle button per phase span, like the line-items tree's band. Activating a toggle SHALL collapse that phase to its Total column (detail columns removed, not hidden) and activating it again SHALL restore them. Phase totals and the grand total SHALL be unaffected; the state SHALL be session-only and reset when another project is opened.

#### Scenario: Collapsing a phase
- **WHEN** the user activates the toggle button of a phase with detail columns
- **THEN** only that phase's Total column remains for the phase, its amounts and all other totals are unchanged, and the toggle shows the collapsed state

#### Scenario: Restoring a collapsed phase
- **WHEN** the user activates the toggle of a collapsed phase
- **THEN** the phase's detail columns reappear with their amounts

### Requirement: Copy the summary table to the clipboard
The system SHALL provide a Copy action (toolbar, Edit menu, copy shortcut) placing the pivot table on the clipboard as HTML (phase header row with spanning cells, all rows in display order) and as tab-separated plain text. The cost-summary Copy action SHALL use a dedicated table icon. Amount cells SHALL transfer as numbers (locale decimal separator, no grouping, no currency symbol in the text) with the currency carried in an HTML format annotation (`sdval`/`sdnum`, `mso-number-format`/`x:num`), so pasted cells stay numeric.

#### Scenario: Copying with visible phase groups
- **WHEN** the user activates Copy while phase groups are shown
- **THEN** the clipboard holds an HTML table with a phase header row using spanning cells above the column-label row, plus the tab-separated equivalent, and pasting into a spreadsheet yields one cell per table cell

#### Scenario: Amount cells paste as numbers
- **WHEN** the user pastes the copied table into Excel or LibreOffice Calc
- **THEN** amount cells are numeric values carrying the number format (decimals, grouping, currency symbol from the format code) instead of text, so they can be summed and reformatted

#### Scenario: Copying with hidden phase level
- **WHEN** the user activates Copy while the phase level is hidden
- **THEN** the copied table has a single header row of column labels followed by the data rows

#### Scenario: Summary Copy action shows the table icon
- **WHEN** the cost summary toolbar is displayed
- **THEN** its Copy action shows a table-grid icon with a two-pages copy badge signaling the spreadsheet target, and the Copy actions of other views show the generic two-pages icon

### Requirement: Round reported amounts to a configurable multiple
The system SHALL provide a "Round amounts" option in the cost summary (session state like the level switches). When active, each base fact — one detail cell of the fully expanded view — SHALL be rounded once to the nearest multiple of the rounding amount, with halves rounded away from zero, before any level aggregation; every aggregated cell (hidden levels, cost-type groups) SHALL sum the rounded base facts it combines. The rounding amount SHALL be configurable in the preferences (default 5000, one plain number independent of currency, values below 1 or malformed settings falling back to the default). Rounding SHALL be robust to binary float noise: a true half multiple arriving with conversion or product noise just below the boundary SHALL still round away from zero.

#### Scenario: Rounding to the default multiple
- **WHEN** the option is active with the default rounding amount 5000 and a cell holds 12300
- **THEN** the cell reports 10000, and a cell holding 2500 reports 5000 (half away from zero)

#### Scenario: Configured rounding amount
- **WHEN** the preferences set the rounding amount to 1000 and the option is active
- **THEN** every reported amount is a multiple of 1000

#### Scenario: Hidden levels sum the rounded base cells
- **WHEN** a level is hidden so two facts of 2600 each combine into one cell and the option is active with rounding amount 5000
- **THEN** the combined cell reports 10000 (5000 + 5000, the sum of the rounded base cells), not 5000

#### Scenario: Float noise at a half multiple
- **WHEN** a fact's true value is 7500 but float noise from currency conversion delivers 7499.9999999925 and the option is active with rounding amount 5000
- **THEN** the cell reports 10000 (half away from zero), not 5000

### Requirement: Keep totals consistent when rounding
When the rounding option is active, the system SHALL compute every total (phase totals, row totals, column totals, grand total) as the sum of the rounded base facts it covers, so each total is itself a multiple of the rounding amount, always equals the sum of the displayed rounded details, and is invariant when level switches (hide cost types, hide phases, collapsed phases) are toggled.

#### Scenario: Totals sum the rounded cells
- **WHEN** two detail cells of 2400 each round to 0 with rounding amount 5000
- **THEN** their total reports 0 (the sum of the rounded cells), not 5000

#### Scenario: Totals are invariant across display switches
- **WHEN** the rounding option is active and the user toggles the hide-cost-types or hide-phases switch or collapses a phase
- **THEN** every total that remains visible reports the same value as before the toggle

#### Scenario: Unrounded display is unaffected
- **WHEN** the rounding option is inactive
- **THEN** all amounts and totals are exact as before

### Requirement: Refresh the summary from storage
The system SHALL provide a Refresh action in the cost-summary toolbar that reloads the pivot from the current storage state, shown with a circular-arrow icon whose head sits on the upper-right arc end pointing clockwise.

#### Scenario: Refreshing the summary
- **WHEN** the user activates Refresh in the cost summary
- **THEN** the pivot is rebuilt from current storage while the switch states are preserved, and the toolbar shows the circular-arrow refresh icon
