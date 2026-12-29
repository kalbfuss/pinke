# Design

`QMessageBox` creates its text label internally and sets `wordWrap` off after
style polish, so a stylesheet `qproperty-wordWrap` rule cannot reach the main
label (verified offscreen). Instead, a small `QObject` event filter
(`MessageBoxWrapFilter` in `uistyle.py`) is installed on the `QApplication`
by `MainWindow.__init__`. On `Polish`/`Show` of any `QMessageBox` it sets
`wordWrap(True)` on the box's `qt_msgbox*` text labels (skipping the icon
label); the box then relayouts wrapped and Qt keeps the dialog within the
screen. Because the filter sits at the application level, the static
helpers `QMessageBox.question`/`warning`/`information`/`about` — which create
the box internally — are covered too, and existing call sites (and the
tests that monkeypatch those static helpers) keep working unchanged.

qt-ui-design skill: text must not be truncated (WCAG "understandable" +
localisation text-expansion rule); wrapping keeps the full message readable.
Non-applicable sections for this change: color contrast (no color change),
target sizes and keyboard navigation (no new interactive element), typography
scale (label font unchanged), layout structure of panels.
