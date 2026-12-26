# Design

## Context

The main window (`MainWindow` in `src/pinke/app.py`) currently has no status
bar. Language switching exists via the Preferences dialog (File →
Preferences…), which saves the choice to the QSettings key
`i18n/language` and retranslates via `MainWindow.apply_language()`.
`pinke.i18n` provides `language_choices()` (system/en/de with translated
"System language" label and endonym language names), `current_language()`,
`resolve_language()`, and `LANGUAGE_SETTING_KEY`. See the
`add-internationalization` change (archived) for that foundation.

## Goals / Non-Goals

**Goals:**
- A always-visible language indicator at the bottom right of the main
  window showing the resolved active language as an uppercase two-letter
  code.
- One-click language switching with immediate effect and immediate
  persistence, reusing the existing resolution and retranslation paths.

**Non-Goals:**
- No changes to the Preferences dialog, catalogs, or resolution rules.
- No additional languages; the menu offers exactly the choices
  `language_choices()` returns.
- The indicator shows the resolved language, not the raw preference (with
  "system" saved, it shows the locale-resolved code, e.g. `EN`).

## Decisions

### 1. QToolButton with an instant-popup QMenu as a permanent status-bar widget
`QMainWindow.statusBar()` provides the status bar;
`addPermanentWidget(button)` pins the indicator to its right edge. A
`QToolButton` with `InstantPopup` and a `QMenu` gives native menu behavior
on all platforms. Alternative considered: a `QComboBox` in the status bar —
rejected because a combo looks like a form field and does not read as a
click-for-menu indicator.

### 2. Uppercase two-letter code from `current_language()`
The button text is `current_language().upper()` (e.g. `EN`, `DE`), updated
wherever the UI is retranslated. Language codes are not translated — they
are codes. Uppercase was chosen for visibility as an indicator; the
resolved language is shown so a saved "system" preference still displays a
concrete code.

### 3. Menu actions are built once and updated in place
The menu holds one checkable action per `language_choices()` entry, stored
in a dict by preference value. `retranslate()` updates action texts (the
"System language" label follows the active language; endonyms stay),
check state (checked = saved preference), the button code, and a
translated tooltip — instead of clearing and rebuilding the menu, which
would be unsafe while the menu is executing a selection.

### 4. Selection reuses the existing apply path
Picking a menu entry writes the preference to QSettings (with `sync()`),
then calls the same `_resolve_language()` + `apply_language()` sequence the
Preferences dialog uses, so behavior stays identical across both entry
points.

## Risks / Trade-offs

- [Risk] Mutating menu actions while the menu is handling a selection →
  Mitigation: actions are updated in place (text/check), never cleared or
  rebuilt during selection; covered by a test that picks an entry and
  asserts the menu state afterwards.
- [Trade-off] The status bar appears on all platforms including macOS,
  where status bars are less common — accepted for cross-platform
  consistency.

## Migration Plan

None: the status bar is additive; no persisted state changes (the same
`i18n/language` key is used).
