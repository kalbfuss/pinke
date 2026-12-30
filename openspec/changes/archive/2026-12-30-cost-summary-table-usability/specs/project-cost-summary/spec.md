# Spec Delta

## ADDED Requirements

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
The system SHALL provide a Copy action (toolbar, Edit menu, platform copy shortcut) placing the whole pivot table on the system clipboard as an HTML table (phase header row with spanning cells, all rows in display order, texts as displayed) and as tab-separated plain text. The HTML format SHALL paste as cells into Excel and LibreOffice Calc.

#### Scenario: Copying with visible phase groups
- **WHEN** the user activates Copy while phase groups are shown
- **THEN** the clipboard holds an HTML table with a phase header row using spanning cells above the column-label row, plus the tab-separated equivalent, and pasting into a spreadsheet yields one cell per table cell

#### Scenario: Copying with hidden phase level
- **WHEN** the user activates Copy while the phase level is hidden
- **THEN** the copied table has a single header row of column labels followed by the data rows
