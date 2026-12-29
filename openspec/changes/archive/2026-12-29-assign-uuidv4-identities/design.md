# Design

## Context

See `proposal.md` and the three delta specs for the required behavior. Projects and templates currently have only database-local integer IDs. Creation occurs in `Storage`, the built-in template is seeded during startup, and project copies use `_clone_project`. The additive `_migrate` processes every metadata table, including history tables. A temporary SQLAlchemy probe confirmed that history tables inherit new data columns but not the data table's unique index.

User-created objects need random UUIDv4 identities. The application-provided SIA BKP template instead needs one stable identity across independent installations so that later export/reimport workflows can recognize it even when its name changes.

## Goals / Non-Goals

**Goals:**

- Use one shared UUIDv4 generator for projects and user-created templates, stored as a canonical lowercase hyphenated string.
- Define one reviewed, literal UUIDv4 constant for the built-in SIA BKP template and use it in every fresh or migrated database.
- Add UUID storage to old SQLite databases without table rebuilds; validate conflicts before writing, backfill current rows, commit, and only then create unique indexes.
- Preserve identity through updates, restarts, seed synchronization, copying rules, and snapshot restores.

**Non-Goals:**

- No export/reimport implementation and no UUIDs for folders, line items, or CBS entries.
- No database trigger or protection against manual SQL edits; immutability applies to application write paths.
- No fabricated UUIDs for legacy history rows whose original identity cannot be established safely.

## Decisions

1. **Separate random user identities from the fixed built-in identity.** Share `generate_uuid4()` from `models.py`; it returns `str(uuid.uuid4())`. `Project.uuid` uses it as a dataclass default factory. `CbsTemplate` appends its UUID field after all existing fields and initializes a missing UUID in `__post_init__`: built-in instances receive `BUILTIN_SIA_BKP_UUID`, while user instances receive `generate_uuid4()`. This prevents a directly constructed built-in domain object from accidentally receiving a random identity. Both dataclasses still accept an explicit UUID for migration, restores, and future imports, and appending the fields keeps existing positional constructor arguments unchanged.
2. **Govern the built-in constant in `cbs.py`.** Define `BUILTIN_SIA_BKP_UUID = "437799a5-4f6b-4692-8bac-90b16c5961e5"` next to `DEFAULT_TEMPLATE_NAME`. The literal was generated once with `uuid.uuid4()` and is verified as version 4 with the RFC 4122 variant. It is source-controlled documentation, not a value regenerated at startup. Random UUIDv4 independently in each database was rejected because independent installations would disagree about the built-in identity. UUIDv5 could provide determinism but was rejected because this change explicitly requires UUIDv4.
3. **Use nullable `String(36)` columns for additive SQLite migration.** `ProjectRow` and `CbsTemplateRow` receive random UUID insert defaults for ordinary rows and unique indexes on `uuid`; the built-in seed path explicitly supplies `BUILTIN_SIA_BKP_UUID`, so its identity never depends on the random default. Nullability is a migration accommodation, not permission for application writes to omit identity: startup backfills every current row and all application creation paths assign a UUID. A NOT NULL column with a non-UUID server default was rejected because it would leave invalid values and cannot be added cleanly with a unique constraint on existing SQLite tables.
4. **Preflight conflicts before any backfill write.** After `create_all` and `_migrate`, open the session and inspect current project and template rows before changing them. Reject noncanonical or non-v4 nonempty UUIDs, duplicate UUIDs within either entity table, more than one built-in template, a built-in UUID different from the fixed constant, or use of the reserved built-in constant by a non-built-in template. Fail loudly and leave existing identities unchanged; do not silently repair, merge, delete, or regenerate conflicting rows.
5. **Order startup migration explicitly.** After successful preflight, backfill only missing/empty UUIDs: random UUIDv4 for projects and user templates, the fixed constant for the built-in SIA BKP row. Commit, then create the missing unique indexes with `checkfirst=True`, and only afterwards run built-in seed synchronization and the other backfills. Fresh databases already have defaults and indexes, so their backfill is a no-op. If index creation is interrupted after the backfill commit, the next startup validates the recorded UUIDs and retries index creation without regenerating identities.
6. **Enforce one built-in row in SQLite.** Add a partial unique index on `cbs_templates(is_builtin) WHERE is_builtin = 1`, in addition to the unique index on `cbs_templates(uuid)`. The UUID index rejects duplicate identities; the partial index rejects a second built-in row even when its UUID differs. Unique indexes belong only to current data tables, not history tables.
7. **Keep history semantics explicit.** The additive migration also adds the column to history tables, but legacy history rows may remain NULL. Every newly written history row receives the data row's UUID. Backfilling old history was rejected because a reused local integer ID does not prove one continuous logical identity.
8. **Make write paths preserve or intentionally replace identity.** `_to_project` and `_to_template` pass the stored UUID through. Update and rename methods never assign it. `_clone_project` does not copy the source UUID, so the insert default gives each intentional project copy a fresh identity. Built-in synchronization inserts an explicit fixed UUID when no row exists and validates the constant when a row exists; it never generates a replacement. Snapshots already include every table column; restores reuse recorded UUIDs and must not introduce a conflicting built-in UUID or a second built-in row.
9. **Enforce immutability at the application boundary.** No update API accepts a UUID and no normal operation regenerates it. Direct SQL manipulation and a database-level immutability trigger are intentionally outside this change.

## Risks / Trade-offs

- [The built-in constant could accidentally change or be reused] → Treat it as a permanent public identity: never change it for SIA BKP or reuse it for another template. Future built-in templates need their own one-time-generated, documented UUIDv4 constants and exact-value tests.
- [Random-per-database built-in UUIDs would not match across installations] → Use the single source-controlled constant in fresh creation, legacy backfill, synchronization, and restore validation.
- [Creating a unique index before backfill would fail on multiple empty values] → Preflight, backfill, and commit current rows first, then create indexes with `checkfirst=True`.
- [Invalid, duplicate, or conflicting existing UUIDs could make startup fail] → Detect them during preflight before writes and report the conflict without rewriting identity; require deliberate manual remediation.
- [Nullable columns permit NULL through manual SQL] → Backfill on every startup and keep all application inserts on explicit UUID assignment; validate UUIDs again when export/import is implemented.
- [Legacy history rows lack trustworthy identities] → Leave them NULL rather than inventing data; only new history rows are guaranteed to carry UUIDs.

## Migration Plan

Back up the SQLite file before upgrading. On first startup with the new version, run preflight before any identity write; then backfill and commit missing current-row UUIDs and create the unique and partial unique indexes. Verify that two independent fresh databases assign exactly `437799a5-4f6b-4692-8bac-90b16c5961e5` to SIA BKP while user-created templates receive distinct random UUIDv4 values. Reopen each database and verify that no UUID changes and no extra backfill occurs. Verify that duplicate built-in rows and conflicting built-in UUIDs fail before backfill. For rollback, restore the pre-upgrade backup; removing the new columns manually is not required and is not the supported rollback path.
