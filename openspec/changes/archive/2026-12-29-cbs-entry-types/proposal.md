# Proposal

## Why

CBS entries currently carry only a code, description, parent, and position, so users cannot distinguish direct construction costs, indirect project costs, and reserves. Research shows that the terminology depends on the costing perspective; this change uses an explicit owner/project view: physical creation is direct, supporting and administrative project costs are indirect, and the SIA BKP group 58 is reserves.

## What Changes

- Add an optional type to every CBS entry using stable keys `direct`, `indirect`, and `reserves`, displayed with the localized labels `Direkt`, `Indirekt`, and `Reserven`.
- Add the type selector to the existing CBS entry detail panel; custom and legacy entries remain unassigned until the user chooses a type.
- Assign all 917 entries of the built-in SIA BKP template using the documented chapter/group mapping in `design.md`: 625 direct, 286 indirect, and 6 reserves. Group 58 and all its descendants are reserves.
- Preserve the type during copying, undo/redo snapshots, and project/template export and import; add the column through an additive SQLite migration.
- Planning assumption for review: seed children receive an explicit type from their second-level BKP group, but user entries do not automatically inherit or change type when reparented.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `cbs-template-management`: users can assign entry types and the built-in SIA BKP receives its type assignments.
- `sqlite-persistence`: CBS entry types are persisted and migrated without losing existing data.
- `data-portability`: CBS entry types survive portable export and import.

## Impact

- `src/pinke/cbs.py`, `src/pinke/bkp_seed.py`, and `src/pinke/storage.py`: entry model, seed mapping, persistence, migration, and copy behavior.
- `src/pinke/panels.py` and `src/pinke/cbs_screens.py`: type selection and display in the existing entry editor.
- `src/pinke/portability.py` and `src/pinke/storage_portability.py`: portable type field and validation.
- English/German catalogs and focused model, storage, UI, portability, and migration tests.
- No new dependency or change to project line-item calculations is proposed.
