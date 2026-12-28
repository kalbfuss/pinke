# Design: items-tree-zero-costs-as-dash

## Approach
In `src/pinke/project_detail.py`:
- `_set_group_cells` renders every group-column amount through a small
  `money()` helper: `format_amount(...)` when non-zero, else "-".
- The item row's static "Total in local currency" cell is "-" when the
  line total is zero; the entry row's "Total in local currency" cell is
  "-" (entries aggregate only in the "Grand total" column).
- Non-cost columns (CBS code, Description, Qty, Unit price, Currency) are
  unchanged; the overview tree and the line-item panel's allocation table
  are unchanged.

## Affected code
- `src/pinke/project_detail.py` — row tuples in `refresh()`, `_set_group_cells`.
- `tests/test_project_detail.py` — expectations for empty/zero cost cells
  become "-"; new test for a zero-total item row.
