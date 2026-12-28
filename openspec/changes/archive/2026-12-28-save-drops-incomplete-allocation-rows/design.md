# Design: save-drops-incomplete-allocation-rows

## Approach
`ProjectDetailScreen._save_item_panel` skips allocation rows whose phase_id or
subproject_id is None when building the parsed rows for `set_allocations` —
the rows are dropped on save instead of being stored as unassigned. The panel
reloads after save, so the dropped rows disappear from the table. The item's
quantity remains the sum of the surviving rows' quantities (so an item whose
rows are all incomplete fails the existing positive-quantity validation).
The storage API keeps accepting None for legacy compatibility; the tree's
legacy fallback for items without stored allocations is unchanged.
Tests: new drop-on-save test; existing panel tests now assign phase+subproject
to the saved rows.
