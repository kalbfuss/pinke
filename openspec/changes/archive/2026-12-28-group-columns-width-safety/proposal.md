# Proposal: group-columns-width-safety

## What
Fix a crash of the column width/order machinery when the items tree has
dynamic group columns (phase/subproject columns appended beyond the
configured column registry): with persisted column widths the header is in
interactive mode, and saving the widths or the column order indexed the
registry by the dynamic columns' indices, raising IndexError. The exception
aborted the items-tree refresh after its clear(), so the cost table appeared
empty (observed when saving a line item).

## Why
Dynamic columns must be layout-only: they take part in the automatic layout
but are never persisted by key, and they must not break persisting the
configured columns.
