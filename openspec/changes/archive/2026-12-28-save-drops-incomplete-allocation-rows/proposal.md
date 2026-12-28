# Proposal: save-drops-incomplete-allocation-rows

## What
Allocation rows in the line-item panel's cost table must have both a project
phase and a subproject assigned. When the user activates Save, rows where the
phase or the subproject is not set are deleted: they are not stored, and they
disappear from the reloaded panel.

## Why
Unassigned cost rows carried no phase/subproject information in the grouped
cost columns and made the totals ambiguous; incomplete entries should not be
accepted at all.
