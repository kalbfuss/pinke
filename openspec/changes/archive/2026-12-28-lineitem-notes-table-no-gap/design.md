# Design: lineitem-notes-table-no-gap

## Approach
Mirror the `ProjectEditorPanel` construction in `LineItemEditorPanel`
(`src/pinke/panels.py`):

1. The Notes `DescriptionField` is created with `push_down=True` (like the
   project panel's short description): no splitter buffer pane, a
   `DescriptionDragHandle` grip at the field's bottom edge sets the field's
   fixed height (clamped to the minimum), persisted under the existing
   `itemPanel/notesHeight` setting and applied at construction.
2. The panel's main `QVBoxLayout` uses `setSpacing(0)`; the style-default gap
   is re-added explicitly via `addSpacing(gap)` where a gap is wanted (after
   the close button, after the form, after the table before the error label,
   after the error label before the buttons). No spacer is added between
   `self.notes` and `self.alloc_table`, so the cost table sits flush under
   the Notes field's bottom edge. The trailing stretch keeps spare space at
   the bottom.

## Affected code
- `src/pinke/panels.py` — `LineItemEditorPanel.__init__` (field construction
  and layout) plus the class docstring.
- `tests/test_project_detail.py` — the Notes-height persistence test is
  rewritten for push mode (drag handle instead of splitter); a layout test
  asserts the flush placement (spacing 0, adjacent layout items).

## Non-goals
- No scroll area is added to the line-item panel (not requested).
- The folder panel's buffer-mode description field is unchanged.
