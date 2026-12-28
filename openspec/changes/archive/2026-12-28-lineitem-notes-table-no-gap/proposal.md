# Proposal: lineitem-notes-table-no-gap

## What
In the line-item detail panel, leave no gap between the "Notes" text field
and the cost (allocation) table. Build the panel layout the same way as the
project detail view: the main layout uses spacing 0 with explicit spacers
where gaps are wanted, and the Notes field is a push-mode `DescriptionField`
(drag grip at its bottom edge, fixed persisted height — no buffer pane), so
the cost table sits flush directly under the field.

## Why
In the project detail view the sections sit flush under the short
description field; the line-item panel should look and behave the same. The
buffer pane of the current Notes field currently appears as a gap between
the text field and the cost table.
