# Proposal: items-tree-zero-costs-as-dash

## What
In the line-item tree, cost cells that are missing or zero are shown as
"-" instead of an empty cell or "0.00": the (phase, subproject) combination
columns, the phase "Total" columns, the "Grand total" column, and the
static "Total in local currency" column (item rows with a zero total,
entry rows whose local total is not aggregated).

## Why
Empty or "0.00" cells in the grouped cost columns are noise; a dash reads
clearly as "no cost here".
