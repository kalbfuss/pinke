# Design

## Icon choices

The user reviewed rendered mockups and approved two variants:

- Copy: grid-with-copy-badge (`variant-2-grid-badge`) over a grid
  printed on the front page of the two-pages symbol. The grid carries
  the spreadsheet reference; the badge keeps the app's established copy
  metaphor (two pages), so the action stays recognizable as Copy next
  to the other Copy actions that keep the plain pages icon.
- Refresh: slim circular arrow with the head on the upper-right arc
  end (`refresh-B-head-upper-right`). An earlier proposal misaligned
  the head (pointing outward instead of along the tangent); the
  approved variant sits the head on the arc end, aligned to the
  tangent, pointing clockwise into the gap.

## Drawing

Both icons follow the existing conventions in `ui_helpers.py`:
QPainter on a transparent pixmap, antialiasing, pen in the palette's
Text color, white fills where pages are drawn (as `make_pages_icon`
and `make_clipboard_icon` already use), no embedded text
(localization), no direction-dependent shapes (RTL-safe). The copy
icon uses an opaque white backing behind the badge so no grid line
shows through the mini pages. The refresh arrowhead is a filled
triangle computed from the arc-end point and the tangent direction
(`math.sin`/`math.cos` at 60 degrees). Geometry scales from the `size`
parameter like the other icons.

No visual tests are added: the project convention excludes tests that
assert only appearance; both icons were verified by rendering
byte-identical to the approved mockups at 32/64/128 px.

## Spec coverage

The Copy requirement explicitly covers the toolbar action, so its icon
joins that requirement. No requirement previously covered the Refresh
action at all; a small added requirement now specifies it together
with its icon.
