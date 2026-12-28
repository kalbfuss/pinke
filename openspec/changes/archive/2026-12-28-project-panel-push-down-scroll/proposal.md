# Proposal

## Why

In the project detail view (the panel right of the overview tree), the
"Short description" field carries an internal buffer pane below the text
edit: the field is laid out with stretch, and the empty buffer absorbs the
leftover space. So a visible blank gap sits between the field and the
"Subprojects" section, and enlarging the field only shrinks the buffer
instead of moving the sections below it. The subprojects and phases
sections also sit flush against each other, and when the window is short
the panel content is clipped with no way to reach the lower elements.

## What Changes

- **`DescriptionField` push mode** (`ui_helpers.py`): new keyword-only
  `push_down` mode — no internal buffer pane; a drag strip at the field's
  bottom edge sets the field's own fixed height (persisted under the same
  settings key), so enlarging the field pushes the content below it down.
  The default buffer mode stays for the folder panel and the line-item
  notes field.
- **`ProjectEditorPanel`** (`panels.py`): the panel content lives in a
  `QScrollArea` (vertical scrollbar when the view is too short, horizontal
  off); the description field is added without stretch; the subprojects
  section sits flush under the field (no buffer, no spacing), a normal
  spacer separates the subprojects section from the phases section, and a
  trailing stretch keeps spare space at the bottom.
- **Tests** (`tests/test_overview.py`): flush/spacer layout assertions,
  drag pushes content down, height persistence across restarts, vertical
  scrollbar at a small window size.

## Capabilities

### New Capabilities
(none)

### Modified Capabilities
- `project-management`: project detail view layout — the subprojects section
  sits flush under the "Short description" field with no buffer or spacing, a
  normal gap separates the subprojects and phases sections, enlarging the
  description field pushes the content down, and the view scrolls vertically
  when its height is insufficient.

## Impact

- `src/pinke/ui_helpers.py`, `src/pinke/panels.py`, `tests/test_overview.py`.
