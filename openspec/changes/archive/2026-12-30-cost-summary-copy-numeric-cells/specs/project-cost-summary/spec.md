# Spec Delta

## MODIFIED Requirements

### Requirement: Copy the summary table to the clipboard
The system SHALL provide a Copy action (toolbar, Edit menu, copy shortcut) placing the pivot table on the clipboard as HTML (phase header row with spanning cells, all rows in display order) and as tab-separated plain text. Amount cells SHALL transfer as numbers (locale decimal separator, no grouping, no currency symbol in the text) with the currency carried in an HTML format annotation (`sdval`/`sdnum`, `mso-number-format`/`x:num`), so pasted cells stay numeric.

#### Scenario: Copying with visible phase groups
- **WHEN** the user activates Copy while phase groups are shown
- **THEN** the clipboard holds an HTML table with a phase header row using spanning cells above the column-label row, plus the tab-separated equivalent, and pasting into a spreadsheet yields one cell per table cell

#### Scenario: Amount cells paste as numbers
- **WHEN** the user pastes the copied table into Excel or LibreOffice Calc
- **THEN** amount cells are numeric values carrying the number format (decimals, grouping, currency symbol from the format code) instead of text, so they can be summed and reformatted

#### Scenario: Copying with hidden phase level
- **WHEN** the user activates Copy while the phase level is hidden
- **THEN** the copied table has a single header row of column labels followed by the data rows
