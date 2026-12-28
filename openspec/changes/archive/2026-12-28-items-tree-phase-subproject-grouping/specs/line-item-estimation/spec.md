# line-item-estimation Delta

## MODIFIED Requirements

### Requirement: Show project-currency costs grouped by phase and subproject in the line-item tree
The line-item tree SHALL show, after its static columns, the costs in the
project's currency grouped in two levels: the first level groups the
columns by "Project phase" and is shown as a labeled band above the column
headers (one band per phase, spanning the phase's columns); the second
level is, inside each phase group, one column per configured subproject,
each column headed with its subproject's name. After all subproject columns
of a phase SHALL follow a "Total" column for that phase, and the last
column on the far right SHALL be the "Grand total". A column of the pair
(phase, subproject) SHALL show the line item's converted allocation total
for exactly that combination; the phase "Total" column SHALL sum all of the
phase's allocations (any subproject); the "Grand total" column SHALL sum all
of the item's allocations. Entry rows SHALL aggregate each group column over
their child rows.

#### Scenario: Grouped columns with grand totals
- **WHEN** the project has phases and subprojects and the line-item tree is shown
- **THEN** the tree header shows a phase band above the column headers, each phase group contains one column per subproject headed with the subproject's name followed by the phase's "Total" column, the last column is the "Grand total", entry rows aggregate the group columns over their subtree, and item rows show their allocated totals in the matching (phase, subproject) column
