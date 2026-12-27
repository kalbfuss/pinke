# Tasks

## 1. Panel restructure (src/pinke/app.py)

- [x] 1.1 `ProjectEditorPanel`: move the input form out of the vertical
  splitter into a fixed area above it; splitter becomes
  `[description_widget][buffer_widget]` (new empty `QWidget` below the
  field) with stretch (0, 1), `setChildrenCollapsible(False)`, handle
  width 6; update the class docstring.
- [x] 1.2 Persistence: `_on_splitter_moved` saves `splitter.widget(0).height()`;
  `_apply_pending_description_height` applies
  `setSizes([height, max(0, total - height)])`; add
  `DEFAULT_DESCRIPTION_HEIGHT = 320` used as the pending value when no
  height was saved (same deferred zero-timer pattern as the panel width).

## 2. Tests (tests/test_app.py)

- [x] 2.1 Update `test_description_height_persists_across_restarts` to the
  new pane order (`setSizes([260, total - 260])`, `splitter.widget(0)`).
- [x] 2.2 New real-mouse drag test using a `drag_handle` QTest helper:
  dragging down grows the field gradually, dragging up shrinks it, an
  extreme upward drag stops at the minimum without collapsing, and the
  form fields stay visible throughout.
- [x] 2.3 Targeted tests (`-n 0 -k "panel or description"`), then exactly
  one full suite run (`env -u LD_LIBRARY_PATH .venv/bin/python -m pytest -q`).

## 3. Workflow

- [x] 3.1 Validate (`openspec validate --strict description-field-drag`),
  archive with `openspec archive -y --skip-specs description-field-drag`
  (bug fix, no spec delta), and make exactly one git commit at the end
  referencing the change name.
