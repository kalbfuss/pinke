# Tasks

## 1. Domain model and seed mapping

- [x] 1.1 Add the stable `direct`/`indirect`/`reserves` keys, centralized nullable type validation, and `CbsEntry.entry_type` without disturbing existing positional fields; verify default, valid, invalid, and model-compatibility cases in `tests/test_cbs.py` and `tests/test_validation.py`.
- [x] 1.2 Add the separate BKP chapter/group mapping and seed-type lookup while preserving the three-element seed tuples; verify in `tests/test_cbs.py` that all 917 codes resolve, totals are 625 direct/286 indirect/6 reserves, group 58 and its five descendants are reserves, and the documented exceptional groups have the expected types.

## 2. Persistence, migration, and history

- [x] 2.1 Add nullable `cbs_entries.entry_type` persistence and storage create/update handling, including omitted-versus-explicit-null updates and invalid-value rejection; verify CRUD, restart, reparent-without-clearing, explicit clearing, and invalid writes in `tests/test_storage.py` and `tests/test_validation.py`.
- [x] 2.2 Assign mapped types to new built-in seed rows and backfill only missing existing seed types while preserving explicit seed choices and user-added entries; verify fresh-database totals, legacy current/history column migration, selective backfill, and no spurious restart versions in `tests/test_storage.py` and `tests/test_versioning.py`.
- [x] 2.3 Preserve types through entry/template copies, snapshots, undo/redo restores, and version history, and reject invalid types during restore preflight; verify old/new values and unassigned states in the focused copy, snapshot, undo, and versioning tests.

## 3. Entry editor and localization

- [x] 3.1 Add the blank/direct/indirect/reserves combo to `CbsEntryEditorPanel` and pass its stable key through `CbsEntriesScreen` save operations; verify with offscreen Qt tests that create defaults to blank, edit round-trips every value, clearing works, and reparenting does not inherit a type.
- [x] 3.2 Add the English source strings and German translations (`Typ`, `Direkt`, `Indirekt`, `Reserven`) using the repository catalog workflow; verify language switching preserves the selected key, labels remain keyboard accessible, and `tests/test_i18n.py` plus the offscreen editor tests pass.

## 4. Export and import

- [x] 4.1 Add nullable `entry_type` to portable entry data, emit JSON `type`, and accept the optional field while rejecting invalid values and unknown fields; verify codec round-trips for all three keys and null, old archives with no field, and pre-write validation failures in `tests/test_portability.py`.
- [x] 4.2 Carry types through user-template and built-in-user-entry import/export, including protected built-in matching/conflict behavior and atomic rollback; verify custom-template round-trips, old built-in archives, user additions, seed/user-entry conflicts, and unchanged local data after rejection in `tests/test_storage_portability.py`.

## 5. Integration verification

- [x] 5.1 Run all affected test modules together with `env -u LD_LIBRARY_PATH .venv/bin/python -m pytest tests/test_cbs.py tests/test_validation.py tests/test_storage.py tests/test_versioning.py tests/test_undo.py tests/test_cbs_screens.py tests/test_i18n.py tests/test_portability.py tests/test_storage_portability.py` and verify the complete selection passes.
- [x] 5.2 Run exactly one full suite with `env -u LD_LIBRARY_PATH .venv/bin/python -m pytest`, verify every test passes, and inspect the diff to confirm only the intended implementation, catalog, test, and OpenSpec files changed.

## Workflow follow-up

- Sync the three delta specs into the main specs and validate the change and resulting specs with OpenSpec.
- Archive the completed change using the current date, then verify the archived artifacts.
- Review the final diff, create exactly one commit on `vibe/cbs-entry-types-fb0748`, push without force, and open a draft pull request.
