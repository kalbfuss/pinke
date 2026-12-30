# Spec Delta

## ADDED Requirements

### Requirement: Refresh the summary from storage
The system SHALL provide a Refresh action in the cost-summary toolbar that reloads the pivot from the current storage state, shown with a circular-arrow icon whose head sits on the upper-right arc end pointing clockwise.

#### Scenario: Refreshing the summary
- **WHEN** the user activates Refresh in the cost summary
- **THEN** the pivot is rebuilt from current storage while the switch states are preserved, and the toolbar shows the circular-arrow refresh icon

## MODIFIED Requirements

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
