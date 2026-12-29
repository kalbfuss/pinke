# Tasks

## 1. Test environment

- [x] 1.1 Restore the test environment after the sandbox replacement: ensure `.venv` contains editable pinke with `.[test]` and install the Qt runtime packages from `.devcontainer/devcontainer.json` when missing; verify that `env -u LD_LIBRARY_PATH QT_QPA_PLATFORM=offscreen .venv/bin/python -c "from pinke.storage import Storage"` succeeds.

## 2. Domain identity

- [x] 2.1 Add `generate_uuid4()` to `src/pinke/models.py` and append a default-factory `uuid` field to `Project` without shifting existing positional fields; add tests proving canonical UUIDv4 values, distinct defaults, and preservation of explicitly supplied UUIDs.
- [x] 2.2 Add `BUILTIN_SIA_BKP_UUID = "437799a5-4f6b-4692-8bac-90b16c5961e5"` next to `DEFAULT_TEMPLATE_NAME` in `src/pinke/cbs.py`; append the `CbsTemplate.uuid` field without shifting positional arguments and initialize a missing UUID in `__post_init__` with the fixed constant for built-ins or `generate_uuid4()` for user templates. Add tests for the exact constant, UUID version 4 and RFC 4122 variant, direct built-in construction, distinct random user-template defaults, explicit UUID preservation, and positional constructor compatibility; then run `env -u LD_LIBRARY_PATH .venv/bin/python -m pytest tests/test_models.py tests/test_cbs.py`.

## 3. ORM identity and normal write paths

- [x] 3.1 Add nullable `String(36)` UUID columns with random insert defaults and unique indexes to `ProjectRow` and `CbsTemplateRow`, pass stored UUIDs through both converters, leave update/rename paths unchanged, and let `_clone_project` generate a fresh identity. Make built-in seed insertion explicitly use `BUILTIN_SIA_BKP_UUID`; add focused tests for creation, rename/restart stability, copy freshness, duplicate rejection, and distinct random user-template UUIDs, then run `env -u LD_LIBRARY_PATH .venv/bin/python -m pytest tests/test_storage.py -k uuid`.
- [x] 3.2 Add the partial unique index on `cbs_templates(is_builtin) WHERE is_builtin = 1` and make built-in synchronization validate the fixed constant without regenerating it; add tests proving that a second built-in row is rejected even with a different UUID, the fixed built-in UUID survives synchronization and restart, and a conflicting nonempty built-in UUID fails loudly, then run `env -u LD_LIBRARY_PATH .venv/bin/python -m pytest tests/test_storage.py -k "uuid and builtin"`.

## 4. Additive migration and uniqueness

- [x] 4.1 Implement preflight validation before any identity backfill: reject noncanonical/non-v4 nonempty UUIDs, duplicate UUIDs within an entity table, multiple built-in rows, built-in UUIDs conflicting with `BUILTIN_SIA_BKP_UUID`, and use of that reserved constant by a non-built-in template. Add tests proving each conflict fails before writes and leaves existing values unchanged, then run `env -u LD_LIBRARY_PATH .venv/bin/python -m pytest tests/test_storage.py -k "uuid and conflict"`.
- [x] 4.2 Implement startup backfill of missing/empty UUIDs with random UUIDv4 for projects and user templates and the fixed constant for built-in SIA BKP; commit before creating all missing unique indexes with `checkfirst=True`, and run this before built-in synchronization. Add old-database tests for random user backfill, constant built-in backfill, all indexes including the partial index, unchanged second startup, preserved data, and retry after an interrupted post-backfill index creation, then run `env -u LD_LIBRARY_PATH .venv/bin/python -m pytest tests/test_storage.py -k "uuid and migration"`.
- [x] 4.3 Add an integration test that initializes two independent fresh databases and proves both built-in SIA BKP rows have exactly `437799a5-4f6b-4692-8bac-90b16c5961e5`, user-created templates in each database receive distinct random UUIDv4 values, and reopening both databases preserves every UUID.

## 5. History and snapshot identity

- [x] 5.1 Ensure additive migration gives history tables nullable UUID storage while newly written history rows carry the current UUID, and ensure snapshots/restores reuse recorded UUIDs on update and reinsert without introducing a conflicting or second built-in template; add versioning and undo/redo tests for edits, deletes, intentional copies, and built-in template restoration, then run `env -u LD_LIBRARY_PATH .venv/bin/python -m pytest tests/test_versioning.py tests/test_undo.py`.

## 6. Integration verification

- [x] 6.1 Before committing, run `openspec validate "assign-uuidv4-identities" --strict` and exactly one full suite with `env -u LD_LIBRARY_PATH .venv/bin/python -m pytest`; confirm all validation checks and tests pass.

## Workflow follow-up

- Sync the `project-management`, `cbs-template-management`, and `sqlite-persistence` specs and archive this change after implementation and verification.
- Commit the implementation, spec sync, and archive together in exactly one commit referencing `assign-uuidv4-identities`.
