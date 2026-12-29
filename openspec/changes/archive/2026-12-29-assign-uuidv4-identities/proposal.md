# Proposal

## Why

Project and template names and database-local integer IDs are not stable identities across installations or export files. A persistent UUIDv4 gives every project and CBS template an identity that remains correct after renaming and provides the prerequisite for reliable export and reimport workflows. User-created objects need distinct random identities, while an application-provided template must have the same documented identity in every installation so that independent databases and export files refer to the same built-in template.

## What Changes

- Assign a canonical UUIDv4 string to every project and user-created CBS template when the domain object or database row is created. Assign the built-in SIA BKP template the fixed, documented UUIDv4 constant `BUILTIN_SIA_BKP_UUID = "437799a5-4f6b-4692-8bac-90b16c5961e5"` instead of generating a database-local random value.
- Backfill existing project and user-template rows once during startup migration with random UUIDv4 values; backfill a built-in SIA BKP row without a UUID with the fixed constant. After initial assignment, never regenerate the UUID on edits, renames, restarts, seed synchronization, or snapshot restores. A nonempty built-in UUID that conflicts with the documented constant fails loudly rather than being rewritten.
- Give intentionally duplicated projects a fresh UUID while preserving the recorded UUID during undo/redo restores.
- Persist UUIDs with per-entity uniqueness protection and a partial unique index that permits at most one built-in CBS template. Include UUIDs in snapshots and newly written history rows. Duplicate built-in rows or conflicting built-in identities fail loudly instead of being silently merged or replaced.
- Leave export/reimport matching, folders, line items, CBS entries, and other entity types outside this change.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `project-management`: add immutable UUIDv4 identity assignment for projects, including rename and copy behavior.
- `cbs-template-management`: add immutable UUIDv4 identity assignment for user CBS templates and a fixed, cross-installation UUIDv4 identity for the built-in SIA BKP template, including rename, migration, and seed synchronization.
- `sqlite-persistence`: add UUID persistence, uniqueness, migration/backfill, built-in singleton enforcement, conflict handling, and snapshot requirements.

## Impact

- `src/pinke/models.py` and `src/pinke/cbs.py`: domain identity fields, UUIDv4 generation for user-created objects, and the documented built-in SIA BKP UUID constant.
- `src/pinke/storage.py`: ORM fields, creation/conversion paths, migration/backfill, uniqueness, built-in synchronization and validation, copying, and snapshots.
- `tests/test_models.py`, `tests/test_cbs.py`, `tests/test_storage.py`, `tests/test_versioning.py`, and undo coverage as applicable.
- `openspec/specs/project-management/spec.md`, `openspec/specs/cbs-template-management/spec.md`, and `openspec/specs/sqlite-persistence/spec.md` when archived.
- No new dependencies; Python's standard `uuid` module is sufficient. No export/import implementation is included.
