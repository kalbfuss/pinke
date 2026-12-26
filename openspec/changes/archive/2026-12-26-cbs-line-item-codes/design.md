# Design

## Context

`pinke` is a Python/Kivy app. Data and business logic live in `src/pinke/models.py` (plus a new `src/pinke/cbs.py`), shared input rules in `src/pinke/validation.py`, persistence in `src/pinke/storage.py` (the coordinating controller layer), and the Kivy screens in `src/pinke/app.py` (views). The current `storage.py` talks to SQLite via raw `sqlite3` and handwritten SQL strings. Per the project decision, the database is no longer manipulated directly: **all database access goes through SQLAlchemy**, which is added as a dependency. See proposal.md for motivation and the delta specs for requirements.

## Goals / Non-Goals

**Goals:**
- SQLAlchemy is the only database access layer: no raw SQL strings and no direct `sqlite3` usage remain in `src/pinke/`; `pyproject.toml` declares `sqlalchemy>=2`.
- CBS templates (Kostenstrukturplan) are managed in their own app area: multiple templates, each with entries that have a code and an optional description.
- Line items carry a CBS code from the project's template; codes are validated centrally on write and may repeat across line items.
- The SIA BKP is available out of the box as a built-in template; existing databases migrate in place without data loss.

**Non-Goals:**
- Deleting templates or entries is allowed even while in use (no delete protection); line items keep their code as plain text. Only the built-in SIA BKP template is protected from deletion.
- Subtotals or grouping of the project total by CBS code (codes are stored and displayed, not aggregated).
- The full hierarchical BKP tree — the seed ships the top-level groups; more entries can be added by the user or later in the seed without schema changes.
- Switching database backends beyond SQLite (SQLAlchemy makes that possible later, but only SQLite is used here).

## Decisions

- **SQLAlchemy ORM is the single gateway to the database.** `pyproject.toml` gains `sqlalchemy>=2`. `storage.py` defines SQLAlchemy ORM mappings (`Base` + `ProjectRow`, `LineItemRow`, `CbsTemplateRow`, `CbsEntryRow`) for the four tables and rewrites `Storage` on top of an `Engine`/`Session`, keeping its public CRUD method signatures unchanged so `app.py` and the validation layer only change where the CBS features require it. Alternative considered: SQLAlchemy Core with handwritten statements. Rejected — the ORM gives typed mappings, relationship handling (template → entries, project → template), and constraint enforcement (UNIQUE) with less code, and the app's data is small and relational.
- **Templates are persisted via the ORM.** Tables: `cbs_templates(id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE, is_builtin BOOLEAN NOT NULL DEFAULT FALSE)` and `cbs_entries(id INTEGER PRIMARY KEY, template_id INTEGER NOT NULL REFERENCES cbs_templates(id) ON DELETE CASCADE, code TEXT NOT NULL, description TEXT NOT NULL DEFAULT '', UNIQUE(template_id, code))`. `src/pinke/cbs.py` holds the plain dataclasses `CbsTemplate`/`CbsEntry`, the `SIA_BKP_ENTRIES` seed (top-level BKP groups 0-9 with English labels), and `DEFAULT_TEMPLATE_NAME = "SIA BKP"`; storage converts between ORM rows and these dataclasses.
- **Seeding via ORM on startup.** After `Base.metadata.create_all(engine, checkfirst=True)`, `Storage.__init__` checks with a SELECT whether a built-in template exists and inserts the SIA BKP template plus its entries in one transaction if not.
- **The CBS template is selected per project.** `projects.cbs_template_id INTEGER NOT NULL REFERENCES cbs_templates(id)`; project creation defaults to the built-in template's id (resolved after seeding). Alternative: one global template — rejected because different projects follow different breakdowns.
- **Line items store the code as plain text.** `line_items.cbs_code TEXT NOT NULL DEFAULT ''`. Validity (non-empty, code exists among the project template's entries) is enforced on write via shared validation, not on read, so legacy rows (empty code) and codes whose entry was later deleted keep working. No uniqueness constraint — several line items may share a code.
- **Validation lives in `validation.py` and is shared between UI and storage.** New rules: `require_template_name(name)` (non-empty), `require_entry_code(code)` (non-empty; per-template uniqueness is enforced by the ORM UNIQUE constraint and surfaced as a `ValidationError` by storage), optional entry description (stored trimmed), and `require_cbs_code(code, template)` (non-empty and present among the template's entry codes). `Storage` calls these in its CRUD methods; the Kivy forms call the same functions.
- **Migration is additive and runs through SQLAlchemy.** Fresh databases get the full schema from `Base.metadata.create_all(engine, checkfirst=True)`. For older databases, `Storage.__init__` uses `sqlalchemy.inspect(engine)` to detect missing columns and adds them via SQLAlchemy DDL (`table.append_column(...)` + `metadata.create_all(..., checkfirst=True)` or an `op.add_column` operation), then seeds the built-in template, points existing projects at it, and sets existing line items' `cbs_code` to `''`. No raw SQL; no data loss; the database file is not recreated. Alternative considered: Alembic — rejected as an extra dependency for additive, checkfirst-able changes.
- **MVC mapping.** `cbs.py` and the extended dataclasses in `models.py` are the model; `validation.py` holds the shared rules; `storage.py` (SQLAlchemy engine/session, ORM rows, seeding, migration, CRUD) is the controller; `app.py` only renders and collects input (view): a new `CbsManagerScreen` (template list with create/rename/delete, and per template an entry editor with code + description fields), a template `Spinner` on the project-creation form, the template name in the detail header, a code `Spinner` fed from the project template's entries (showing "code — description"), and the code on each line-item row.

## Risks / Trade-offs

- [Risk] Rewriting `storage.py` on SQLAlchemy could break existing behavior → Mitigation: the public CRUD interface is unchanged and the existing `tests/test_storage.py` suite must pass before the CBS work starts.
- [Risk] Deleting a template still referenced by projects violates the foreign key → Mitigation: on template delete, first re-point affected projects to the built-in template inside the same ORM transaction.
- [Risk] Deleting an entry still referenced leaves line items with codes no longer in the template → accepted per user decision: stored codes are plain text, only new/edited line items are validated; the UI lists only current entries, so the mismatch is visible when editing.
- [Risk] Built-in seed is a BKP subset, not the full norm → Mitigation: keep the seed in one obvious place (`SIA_BKP_ENTRIES` in `cbs.py`); users can extend it like any template except that it cannot be deleted.

## Migration Plan

- Fresh installs: `Base.metadata.create_all` creates all four tables, then the built-in SIA BKP template is seeded; no further action.
- Existing installs (databases from the released app, without any CBS structures): on `Storage.__init__`, missing columns/tables are added additively via SQLAlchemy inspection and DDL, the built-in template is seeded, existing projects are pointed at it, and existing line items get `cbs_code = ''`. No user action, no data loss; the database file is not recreated.

## Open Questions

None blocking. Deferrable: depth of the BKP seed hierarchy, whether templates may later be exported/imported, and a future Alembic setup if migrations become non-additive.
