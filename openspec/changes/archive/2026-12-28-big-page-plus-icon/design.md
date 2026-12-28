# Design

## Context

`make_page_with_plus_icon` (ui_helpers.py) draws a single white page with a
plus badge for the Add project / Add item toolbar actions. Currently the
page is shrunk (`page = size - 2*margin - offset`, offset by `size//4`) so
the badge fits beside it — the sheet occupies only about half of the icon.

## Decision

Draw the page large: `page = size - 2*margin`, starting at the margin, so
the sheet fills about three quarters of the icon canvas. The plus badge
(ellipse, `size//2`) stays at the bottom-right corner, now overlapping the
page's corner — a big sheet with a plus badge. The drawing stays
QPainter-based (identical on every platform, theme-independent), and the
badge style stays consistent with `make_pages_icon(with_plus=True)`
(Duplicate).

## Non-applicable qt-ui-design sections

Icon is drawn, not a text/layout change; the toolbar's touch target (the
QAction button) is unchanged, so target-size rules are unaffected.
