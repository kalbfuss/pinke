# Design: lineitem-notes-cost-table-gap

## Approach
In `LineItemEditorPanel.__init__` (`src/pinke/panels.py`) the panel layout
keeps `setSpacing(0)` with explicit spacers; one `addSpacing(gap)` (the
style-default gap, captured before `setSpacing(0)`) is inserted between
`self.notes` and `self.alloc_table` — the same construction the project
panel uses under the description field's drag grip. The Notes field stays
`push_down=True`. The class docstring is updated accordingly.

## Affected code
- `src/pinke/panels.py` — one spacer line plus comment, docstring.
- `tests/test_project_detail.py` — the flush-layout test becomes a
  normal-gap test (spacer item between the two widgets, spacing still 0).

## Non-goals
- The push-mode Notes field and its persisted height are unchanged.
