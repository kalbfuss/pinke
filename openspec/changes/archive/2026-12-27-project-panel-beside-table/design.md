# Design

## Context

The detail panel (`ProjectEditorPanel` in src/pinke/app.py) currently sits
below the overview table in a QVBoxLayout, edits the short description in a
single-line QLineEdit, and offers a "Close" text button next to Save and
Delete. UI state persistence in this project uses QSettings (column widths
under `columns/<key>`, window geometry under `window/*`); the overview
screen already receives `window.settings`. Prototypes (offscreen) verified
the splitter mechanics below.

## Decisions

### Layout: panel right of the table

`ProjectListScreen` wraps table and panel in a QHBoxLayout row (table with
stretch 1, panel fixed width 320 px) between the title/empty labels and the
error label. The panel keeps its vertical internal layout; its height follows
the row height (the table's height).

### Multi-line description with persisted height

- The description input becomes a `QPlainTextEdit` (`description_edit`);
  `field_values()` reads `toPlainText()`, `show_project`/`show_new` use
  `setPlainText`/`clear`.
- A vertical `QSplitter` inside the panel separates the upper form pane
  (name, template, sponsor, manager, location) from the description pane
  (label + text field). Dragging the handle adjusts the description height;
  the splitter takes the panel's remaining height (stretch 1), the buttons
  and error label stay below it.
- Save: `splitterMoved` (fires only on user drags, not on programmatic
  `setSizes`) persists the description pane's height
  (`splitter.widget(1).height()`) under the QSettings key
  `projectPanel/descriptionHeight`. Nothing is saved unless the user
  adjusted the height.
- Restore: the saved height is read at construction into a pending value; an
  event filter on the splitter applies it on the splitter's first Resize
  (the splitter has no meaningful geometry at construction time, and
  `setSizes` before show only scales proportionally — verified by
  prototype). The restore computes
  `setSizes([total - handleWidth - height, height])` so the pane reopens at
  exactly the saved height, then removes the filter. This mirrors the
  eventFilter pattern `ColumnWidths` already uses.

### Close symbol in the top-right corner

The "Close" text button leaves the button row; a small flat `QToolButton`
with the text "×" sits at the top of the panel, aligned right
(`layout.addWidget(button, 0, Qt.AlignRight)`), with the translatable
tooltip `tr("Close")`. Its `clicked` signal still hides the panel, so the
`ProjectListScreen` wiring is unchanged. No new msgids — "Close" already
exists in the catalogs, so no pybabel run is needed.

## Alternatives considered

- **Restoring via `setSizes` in the constructor**: rejected — verified by
  prototype that Qt only scales the requested sizes proportionally before
  the splitter has its real geometry.
- **Persisting the text field's own height instead of the pane's**: rejected
  — the pane includes the label, so pane height round-trips exactly while
  the field height would drift by the label height on every restore.
- **Horizontal splitter between table and panel for width resizing**: not
  requested; the panel gets a fixed width.

## Consequences

- Panel tests that used `description_input.setText` move to
  `description_edit.setPlainText`/`toPlainText`; the language test asserts
  the close button's tooltip instead of its text.
- New tests cover the panel position right of the table, the height
  persistence round-trip across two MainWindow instances, and the corner
  button placement.
