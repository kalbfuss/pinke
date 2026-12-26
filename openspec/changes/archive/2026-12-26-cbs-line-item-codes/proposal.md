# Proposal

## Why

Cost estimates in `pinke` are currently flat lists of line items. In practice, estimates are structured along a Cost Breakdown Structure (CBS, German: Kostenstrukturplan): every expense is classified under a code from a CBS template, such as the SIA BKP (Baukostenplan). Without CBS codes, users cannot group, compare, or report costs by structural element. This change adds user-managed CBS templates and CBS codes on line items so estimates follow a breakdown structure.

## What Changes

- New capability `cbs-template-management`: CBS templates (Kostenstrukturplan) are managed in their own area of the app — create, list, rename, and delete templates; within a template, add, edit, and remove entries, each with a code and an optional description. Templates live in the SQLite database; the SIA BKP is seeded once as a built-in template that cannot be deleted.
- New capability `cost-breakdown-structure`: each project selects one CBS template (default: SIA BKP); every line item carries a code from that template. The code is validated against the template's entries when a line item is added or edited; several line items may carry the same code (no uniqueness constraint).
- Line items gain a `cbs_code`, shown in the line-item list; projects gain a `cbs_template_id` reference.
- SQLite schema: new tables `cbs_templates` and `cbs_entries`, plus columns `projects.cbs_template_id` and `line_items.cbs_code`; additive migration preserves existing data.
- Storage layer: all database access is moved to SQLAlchemy (added as a dependency) — the existing `projects`/`line_items` tables and the new CBS tables are accessed exclusively through SQLAlchemy; no raw SQL or direct `sqlite3` manipulation remains.
- UI: a separate CBS management screen (template list plus entry editor with code and description), a template picker on the project form, a code picker showing entry descriptions in the line-item form, and the code displayed on each line-item row.

## Capabilities

### New Capabilities

- `cbs-template-management`: managing CBS templates separately — multiple templates with create/list/rename/delete, and entries per template with a code and an optional description; the SIA BKP is seeded as a non-deletable built-in template.
- `cost-breakdown-structure`: per-project CBS template selection and CBS codes on line items; every code comes from an entry of the project's template and multiple line items may share the same code.

### Modified Capabilities

- `line-item-estimation`: line items carry a CBS code that is required and validated against the project's template when adding or editing, and is displayed with the line item.
- `project-management`: creating a project selects its CBS template (default: the built-in SIA BKP), and the project detail view shows the active template.
- `sqlite-persistence`: schema gains the `cbs_templates`/`cbs_entries` tables and the new columns; migration preserves existing data and seeds the built-in template.

## Impact

- `src/pinke/storage.py`: rewritten on SQLAlchemy (ORM mappings for projects, line items, CBS templates/entries) with built-in seeding and additive migration; no direct SQL. The public CRUD interface stays the same so views and validation do not change.
- `pyproject.toml`: add `sqlalchemy>=2` to the project dependencies.
- `src/pinke/cbs.py`: `CbsTemplate`/`CbsEntry` dataclasses and the SIA BKP seed data (models layer).
- `src/pinke/models.py`: `Project` gains `cbs_template_id`, `LineItem` gains `cbs_code`.
- `src/pinke/validation.py`: shared rules for template names, entry codes and descriptions, and line-item CBS codes.
- `src/pinke/app.py`: new CBS management screen; template picker on the project form; code picker and code display in the project detail screen (views only).
- Tests under `tests/` for models, validation, storage (including migration and seeding), and UI.
- Assumptions: the CBS template is selected per project; entry descriptions are optional; entry codes are unique within a template; deleting a template or entry is allowed even while in use — existing line items keep their code as plain text, and new or edited line items are validated against the project's current template; the built-in SIA BKP template cannot be deleted.
