# Proposal: alloc-table-layout-and-interaction

## What
Rework the allocation table in the line-item panel:
- "Project phase" and "Subproject" headers and cells are left-aligned; the
  "Quantity", "Total in local currency", and "Total" headers and cells are
  right-aligned.
- The grand totals become part of the table: a read-only last row labeled
  "Grand total" carrying the totals in local and project currency; new entries
  are made in the row before it (filling it inserts the next empty row there).
- A single click (not only a double-click) opens the combo editor of a
  phase/subproject cell.
- The cost table is moved below the Notes text field.

## Why
Consistent numeric alignment, grand totals visible as part of the table
itself, faster combo editing with one click, and the notes above the cost
table.
