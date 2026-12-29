# Design

`MainWindow.apply_language()` already calls `retranslate()` on every open
screen, and the screens forward it to their panels. The bug: the panels set the
timestamp value labels only in `show_project()`/`show_template()`/
`show_new()`, not in `retranslate()`.

Fix: each panel stores the currently shown `(created_at, last_modified)`
pair in `self._shown_timestamps` (set in `show_new` to `(None, None)`, in
`show_project`/`show_template` from the object) and `retranslate()` re-renders
both value labels via `timestamp_text()`, which uses the active language's
locale. No storage or model changes.
