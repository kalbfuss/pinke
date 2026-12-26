# Proposal

## Why

`pinke` is intended to be project cost estimation software, but the repository currently contains only a README — there is no application code yet. This change establishes the initial application: a cross-platform Python/Kivy app in which users create projects, enter line items (quantity × unit price), and see the computed project total. Estimates are stored in a local SQLite database so they survive restarts.

## What Changes

- New Kivy application skeleton (Python package `pinke`) with an app entry point and screen-based navigation.
- Project management: create, list, open, and delete projects.
- Line-item estimation: within a project, add, edit, and remove line items (description, quantity, unit price); the project total is computed live.
- SQLite persistence layer that stores projects and their line items.
- English-language UI. Targets Windows, macOS, and Linux desktop plus Android and iOS via Kivy.

## Capabilities

### New Capabilities

- `app-shell`: Kivy application lifecycle, screen navigation, and English UI on all target platforms (Windows, macOS, Linux, Android, iOS).
- `project-management`: Creating, listing, opening, and deleting cost-estimation projects.
- `line-item-estimation`: Line items per project with description, quantity, and unit price; automatic per-project totals.
- `sqlite-persistence`: SQLite-backed storage and retrieval of projects and line items.

### Modified Capabilities

None — the project is greenfield; there are no existing specs to modify.

## Impact

- New Python package (e.g. `pinke/`) with Kivy as the GUI dependency (declared via `pyproject.toml`/`requirements.txt`).
- New source tree for the application; no existing code is modified.
- A SQLite database file created at runtime in the app's data directory.
- UI language is English; no localization framework in this change.
