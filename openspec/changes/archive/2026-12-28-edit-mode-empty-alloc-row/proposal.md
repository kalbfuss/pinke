# Proposal: edit-mode-empty-alloc-row

## What
When an existing line item is opened for editing, the allocation table in the
line-item panel SHALL end with one empty row, so further cost rows can be
added immediately (filling the last row appends the next empty one, as in
create mode).

## Why
Previously the edit mode showed only the stored allocation rows; with no
trailing empty row there was no way to add another phase/subproject cost to
an existing line item.
