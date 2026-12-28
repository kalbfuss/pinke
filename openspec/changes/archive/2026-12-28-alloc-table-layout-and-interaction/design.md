# Design: alloc-table-layout-and-interaction

## Approach
- `LineItemEditorPanel._apply_header_alignment` sets the header alignment
  (left for phase/subproject, right for the numeric columns) after every
  `setHorizontalHeaderLabels`; `_fill_row_cells` aligns the cells the same way.
- The table always ends with a read-only grand-total row (`_add_totals_row`,
  all cells non-editable and color-distinguished, label "Grand total" in the
  first cell). `update_totals` writes the grand totals into that row;
  `allocations()` and the row-totals loop exclude it. The auto-append
  (`_on_alloc_changed` / deferred `_append_row_if_last_filled`) now inserts
  the new empty data row before the totals row when the last data row is
  filled, so new entries are made in the second-to-last row.
- The separate grand-total form below the table is removed.
- A viewport event filter on the table opens the combo editor on a single
  left-button release over a phase/subproject data cell (`editItem`).
- Layout order: form, Notes, allocation table, error label, buttons.
- Removed msgid "Grand total in local currency"; catalogs re-extracted and
  the obsolete entry dropped.
