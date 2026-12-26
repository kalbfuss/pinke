# Design

## Context

The repository is greenfield: only a README ("Project cost estimation software") and the OpenSpec planning tree exist. See `proposal.md` for motivation and `specs/*/spec.md` for the behavior contract. This design covers how to build the initial Kivy application: a Python package that runs on Windows, macOS, Linux, Android, and iOS, with an English UI, project management, line-item estimation with computed totals, and SQLite persistence.

## Goals / Non-Goals

**Goals:**
- A runnable Kivy application (`python -m pinke` or console entry point) showing the project list, project detail with line items, and the live project total.
- Projects and line items persisted in a local SQLite database.
- Clean layering so storage and calculation logic are testable without a display.

**Non-Goals:**
- Export (PDF/Excel), roles/hourly rates, overhead or profit margins, multi-user or network features.
- Localization beyond English; the UI language is fixed to English in this change.
- Authentication or cloud sync.

## Decisions

### D1: Kivy as the GUI toolkit
The user explicitly requested Kivy. Alternatives (BeeWare/Toga, PyQt) were considered and rejected: Kivy is the only option here that covers both desktop and the Android/iOS targets from a single codebase.

### D2: UI constructed in Python, not .kv files
Screens and widgets are built in Python code using `ScreenManager`, `BoxLayout`, and list widgets. Alternative: a separate `.kv` layout file. Python-built UI keeps the whole UI in greppable, unit-testable code and avoids kv-loader pitfalls on mobile packaging; the app is small enough that kv would not pay off yet.

### D3: Storage with the stdlib `sqlite3`, no ORM
Projects and line items live in two relational tables with a foreign key; totals are computed with `SUM(quantity * unit_price)`. Alternatives: SQLAlchemy or storing JSON blobs. Rejected — an ORM adds a dependency for two tables, and JSON blobs make per-project totals and edits harder. `sqlite3` is in the stdlib and sufficient for single-user local data.

### D4: Database location via Kivy's `App.user_data_dir`
The SQLite file is created inside the running app's `user_data_dir` (e.g. `pinke.db`), which Kivy resolves per platform and per user. This directly satisfies the sqlite-persistence spec on all five target platforms without hand-rolled platform paths.

### D5: Data model — `Project` and `LineItem` dataclasses over a thin storage layer
- `pinke/models.py`: `Project(id, name)` and `LineItem(id, project_id, description, quantity, unit_price)` dataclasses plus total computation.
- `pinke/storage.py`: `Storage` class wrapping `sqlite3` with CRUD methods (`create_project`, `list_projects`, `delete_project`, `add_line_item`, `update_line_item`, `delete_line_item`, `line_items_for_project`, `project_total`).
- `pinke/app.py`: Kivy `App` + screens (project list, project detail) calling the storage layer.

Total is always computed on the fly from line items (single source of truth); nothing derived is stored.

### D6: Money as REAL with 2-decimal formatting
Quantities and prices are stored as `REAL`; display formats with `f"{value:.2f}"` (matching the spec scenarios, e.g. `131.50`, `0.00`). No currency symbol is bound to a locale in this change.

### D7: Packaging — `pyproject.toml` with a console script
`pyproject.toml` (setuptools backend) declares the `kivy` dependency and a `pinke = "pinke.app:main"` console script; package layout `src/pinke/`. Tests with `pytest` cover models and storage headlessly (no window needed).

## Risks / Trade-offs

- [Risk] iOS/Android builds need kivy-ios / buildozer toolchains and (for iOS) an Apple developer setup → Mitigation: implement and verify desktop first; mobile packaging is a later change with CI builds.
- [Risk] Floating-point rounding for money → Mitigation: values are formatted to 2 decimals at display and stored as REAL; if cent-exact accounting is needed later, migrate to integer cents in a dedicated change.
- [Risk] Kivy GUI code is hard to test headless on CI → Mitigation: keep all logic in `models.py`/`storage.py` and unit-test those; GUI layer stays thin.
- [Trade-off] Python-built UI instead of .kv → slightly more verbose widget code, but testable and single-language.

## Migration Plan

Not applicable — greenfield project, no existing users or data. Rollback is simply deleting the change; no deployment steps exist.

## Open Questions

- Exact currency symbol/locale formatting for displayed amounts (specs pin only the 2-decimal numeric format) — can be decided when export features arrive.
- Whether project names must be unique — specs currently only require non-empty names; can be tightened later without affecting storage schema.
