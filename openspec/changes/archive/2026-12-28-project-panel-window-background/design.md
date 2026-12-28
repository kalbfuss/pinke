# Design

## Context

`ProjectEditorPanel` (the project detail view right of the overview tree,
`panels.py`) assembles its content in a `QScrollArea` with `NoFrame`
(`EditorPanelBase._assemble_layout`). The scroll area's viewport auto-fills
with the palette `Window` color, which the Fusion style renders as a darker
gray (#efefef) than the tab page behind plain widgets (#fbfbfb) — hence the
panel looks darker than the rest of the window.

## Decision

Turn off auto-fill on the scroll area viewport
(`scroll_area.viewport().setAutoFillBackground(False)`). The scroll area
itself and the panel container are plain non-auto-filling widgets, so the
panel then shows exactly the background painted behind it — the same lighter
gray as the rest of the window — in every style and theme, without hardcoding
any color.

## qt-ui-design skill notes

Small edit to an existing design, so the full checklist does not apply.
- §1 (principles): "Uniform Connectedness" — the panel shares the window's
  background, i.e. it belongs to the same surface as the rest of the window.
- §2 (WCAG): no contrast change — text keeps the same effective background as
  everywhere else in the window; error-label token logic in `uistyle.py` is
  unaffected (it keys off the palette Window color, unchanged).
- Non-applicable sections: motion, typography scale, RTL, AI features — the
  change touches only the viewport background fill.
- Verification is visual by nature; per the project rule against purely visual
  tests, no automated test asserts colors — verified by rendering the app on
  the host display and comparing pixels (panel area before: #efefef, window:
  #fbfbfb; after the fix both #fbfbfb).
