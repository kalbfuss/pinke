# Proposal: items-tree-phase-groups-and-totals

## What
Rework the line-item tree's total and phase-group columns:
- The static "Total" column (project currency, third visible position) is
  removed as redundant — the dynamic "Grand total" column at the far right
  already carries the same per-row project-currency total. The "Grand total"
  column is now always present, also for projects without phases/subprojects.
- The phase group band above the column headers is painted in the same
  background gray as the other captions (window background), not the darker
  button gray.
- Each phase group can be collapsed and expanded by clicking its band span;
  while collapsed, only the phase's "Total" column of that group is shown.
- The phase "Total" columns and the "Grand total" column are rendered bold;
  the "Total" columns are additionally italic.

## Why
The static "Total" duplicated the "Grand total"; the darker band gray stood
out against the other captions; phases with many subprojects should be
collapsible to keep the table narrow; totals should stand out typographically.
