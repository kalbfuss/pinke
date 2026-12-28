# Proposal: two-level phase/subproject grouping in the items tree

## What
The line-item tree's group columns are restructured into a two-level
grouping: the first level groups by "Project phase", shown as a labeled band
above the column headers; the second level is one column per subproject
inside each phase group, each column headed with its subproject's name.
After all subproject columns of a phase follows a "Total" column for that
phase; the last column on the far right is the "Grand total".

## Why
The current flat layout (one column per phase, then per subproject, each
with its own grand total) does not show which subproject a cost belongs to
within a phase. The hierarchical layout mirrors the allocation structure
(phase -> subproject) and gives each phase its own total plus one overall
grand total.
