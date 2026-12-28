# Proposal: alloc-combo-commit-keeps-ids

## What
Fix a loss of the selected phase/subproject when saving the allocation table:
picking a value in a combo cell went through the view's editor commit, where the
delegate's two-role write (UserRole id, then DisplayRole text) was interrupted
re-entrantly by the auto-append of a new empty row inside the itemChanged
handler — the pending second write was clobbered, so the cell kept its text
but lost its id. Saving then stored the row as unassigned and the panel showed
"—" again after the reload.

## Why
The ids drive the stored allocations and the grouped cost columns; losing
them silently on save made phase/subproject assignments impossible to keep.
