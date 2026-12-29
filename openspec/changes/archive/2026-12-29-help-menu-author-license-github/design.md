# Design

Menu structure: the Help menu keeps About (F1) first, then a separator,
then "License…" and "Project on GitHub". All texts go through `tr()` and are
set in `retranslate()` like every other menu entry, so a language switch
updates them immediately.

- About: `QMessageBox.about` with `pinke {__version__}` (imported from
  `pinke.__init__`, single source of truth with `pyproject.toml`), the
  existing description, and the author line. The author name, alias, and
  email are proper nouns and stay untranslated; only the "Author" label is a
  msgid.
- License…: a static `QMessageBox.information` call (same call pattern the
  tests already monkeypatch for other boxes) with a `trf()` notice naming
  GPL-3.0-only and the full-text URL https://www.gnu.org/licenses/gpl-3.0.html.
  The shipped `LICENSE` file is the authoritative full text; the dialog points
  to its canonical URL.
- Project on GitHub: `QDesktopServices.openUrl(QUrl("https://github.com/kalbfuss/pinke"))`
  — derived from the git remote `git@github.com:kalbfuss/pinke.git`.

qt-ui-design skill: menu entries are native QActions with text (no new
icons, no target-size change); the new message box inherits the word-wrap
filter from `error-messages-fully-visible`, so the license notice stays
fully readable. Non-applicable sections: typography scale, color tokens,
keyboard navigation beyond the existing menu shortcuts, text expansion
(covered by wrapping).
