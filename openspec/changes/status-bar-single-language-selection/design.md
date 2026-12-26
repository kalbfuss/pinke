# Design

## Context

The status bar language menu (`MainWindow._build_status_bar` in
`src/pinke/app.py`) creates one checkable `QAction` per language choice.
Checkable actions toggle their checkmark when activated — before any
application handler runs. The handler (`_select_language` →
`apply_language()` → `retranslate()` → `_retranslate_status_bar()`)
restores a consistent state afterwards by checking the action that matches
the saved preference. See the archived `status-bar-language-switcher`
change for the original design.

## Goals / Non-Goals

**Goals:**
- Enforce single-selection at the widget level, independent of handler
  timing: at most one menu action is ever checked.

**Non-Goals:**
- No change to switching, persistence, resolution, or retranslation
  behavior; the handler-side check-state sync stays as a consistency net.

## Decisions

### 1. Exclusive QActionGroup for the menu actions
All language menu actions are added to a `QActionGroup` with
`setExclusive(True)` (Qt's radio-button semantics for actions). Checking
one action unchecks the others immediately inside Qt's activation path —
before and independently of any application handler — and activating the
already-checked action does not uncheck it. This removes the window in
which several actions can carry a checkmark, regardless of platform or
event timing. Alternative considered: keeping independent checkable
actions and relying on the handler to restore state — rejected; that is
the current design and leaves the multi-checkmark window the user hit.

### 2. Handler-side sync remains
`_retranslate_status_bar()` keeps setting the checked action from the
saved preference, so the mark always matches the persisted preference
(e.g. after a change via the Preferences dialog). With the exclusive
group, checking the preference action auto-unmarks the others.

## Risks / Trade-offs

- [Risk] Programmatically unchecking every action (e.g. a corrupt saved
  preference value matching no choice) may leave no action checked —
  accepted; resolution falls back to English and the next valid pick
  restores a mark.

## Migration Plan

None: purely a widget-semantics change; no persisted state is affected.
