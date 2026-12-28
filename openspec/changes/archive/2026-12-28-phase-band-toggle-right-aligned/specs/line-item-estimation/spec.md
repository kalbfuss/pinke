## MODIFIED Requirements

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
allocation total for exactly that combination; the phase "Total" column
SHALL sum all of the phase's allocations (any subproject); the "Grand total"
column SHALL sum all of the item's allocations. Entry rows SHALL aggregate
each group column over their child rows. Each phase span in the band SHALL
carry an MS-Excel-style boxed toggle button aligned to the RIGHT edge of the
span (the phase boundary, 4 px margin) — "[-]" while the phase is expanded
(click collapses it), "[+]" while collapsed (click expands it). While a phase
is collapsed, only its "Total" column of that group SHALL be shown, and no
gap SHALL appear in the table (the phase's subproject columns are removed
from the layout, the remaining columns shift left seamlessly, and the band
spans stay aligned with the header sections). The phase "Total" columns and
the "Grand total" column SHALL be rendered in bold, the "Total" columns
additionally in italic (header and cells).

#### Scenario: Grouped columns with grand totals
- **WHEN** the project has phases and subprojects and the line-item tree is shown
- **THEN** the tree header shows a phase band above the column headers painted like the header row (same gray), each phase group contains one column per subproject headed with the subproject's name followed by the phase's "Total" column, the last column is the "Grand total", entry rows aggregate the group columns over their subtree, and item rows show their allocated totals in the matching (phase, subproject) column

#### Scenario: Phase group collapsed and expanded
- **WHEN** the user clicks a phase's band span (or its [-]/[+] button at the span's right edge)
- **THEN** the phase's subproject columns disappear and only its "Total" column of the group remains shown, the band span shrinks to it and stays aligned with the header (no gap), and the button shows "[+]"; clicking again expands the group, shows all its columns again, and the button shows "[-]"

#### Scenario: Total columns are bold, phase totals also italic
- **WHEN** the line-item tree shows phase "Total" columns and the "Grand total" column
- **THEN** the headers and cells of these columns are bold, and the phase "Total" columns are additionally italic
