# sqlite-persistence Specification

## Purpose

Stores projects and their line items in a local SQLite database on the user's device so that estimates survive application restarts.

## Requirements

### Requirement: Persist changes immediately
The system SHALL write every project and line-item change (create, edit, delete) to the SQLite database at the time it happens.

#### Scenario: Creating a project and restarting
- **WHEN** the user creates a project and then quits and relaunches the application
- **THEN** the project is still present in the project list after relaunch

#### Scenario: Editing a line item and restarting
- **WHEN** the user edits a line item, quits, and relaunches the application
- **THEN** the edited values and the recomputed total are shown after relaunch

### Requirement: Load stored data on startup
The system SHALL read all projects and line items from the SQLite database when the application starts.

#### Scenario: Startup with existing data
- **WHEN** the application starts and the database contains projects
- **THEN** all stored projects and their line items are loaded and displayed

### Requirement: Store the database in the platform app-data location
The system SHALL place the SQLite database file in the application's per-user data directory of the host platform.

#### Scenario: Locating the database file
- **WHEN** the application has stored at least one project
- **THEN** a SQLite database file exists in the platform's per-user application data directory

### Requirement: Start with an empty database when none exists
The system SHALL create a fresh, empty database when no database file exists yet, instead of failing.

#### Scenario: First launch on a new device
- **WHEN** the application is started for the first time on a device
- **THEN** an empty database is created and the project list shows the empty state

### Requirement: Store CBS templates and their entries
The system SHALL store every CBS template (name, built-in flag, description, optional folder, sibling position) and every entry (template, code, description, optional parent entry reference, sibling position) in the SQLite database in the tables `cbs_templates` and `cbs_entries`, and SHALL reload them on startup.

#### Scenario: Template and entry columns
- **WHEN** the database is inspected
- **THEN** entry codes are unique per template, the parent reference is the nullable `cbs_entries.parent_id` column (NULL for top-level entries), and the sibling position is the nullable `cbs_entries.position` column (NULL = order by code)

#### Scenario: Template survives a restart
- **WHEN** the user creates a CBS template with entries, quits, and relaunches the application
- **THEN** the template and its entries are shown after relaunch

#### Scenario: Parent reference survives a restart
- **WHEN** the user adds a child entry under a parent entry, quits, and relaunches the application
- **THEN** the child entry is shown after relaunch below its parent

#### Scenario: Custom order survives a restart
- **WHEN** the user reorders entries, quits, and relaunches the application
- **THEN** the entries are shown after relaunch in the reordered sequence

### Requirement: Template folders and descriptions are persisted
The database SHALL persist a `description`, an optional `folder_id`, and a manual-order `position` for every CBS template, and a `kind` ("project"/"template") for every folder, so template folders form their own hierarchy separate from project folders. Older databases SHALL be migrated additively on startup (missing columns added with defaults; existing rows get kind "project" and empty descriptions).

#### Scenario: Upgrading an older database
- **WHEN** the application opens a database created before template folders existed
- **THEN** the new columns exist with defaults (kind "project", empty description, NULL folder/position), all existing templates and folders are unchanged, and no data is lost

#### Scenario: Template folder hierarchy survives a restart
- **WHEN** the user organizes templates into folders, quits, and relaunches
- **THEN** the folders (kind "template") and the templates' folder assignments and positions are shown exactly as before

### Requirement: Persist Created and Last modified timestamps for projects and CBS templates
The database SHALL store a `created_at` and a `last_modified` ISO-8601 UTC timestamp for every row of `projects` and `cbs_templates`. `created_at` SHALL be set once at creation and never changed; `last_modified` SHALL be set at creation and bumped on every later change to the object or its contents (see scenarios). Copies SHALL get fresh timestamps. Older databases SHALL be migrated additively on startup with backfilled defaults.

#### Scenario: Creation sets both timestamps
- **WHEN** a project or CBS template is created
- **THEN** `created_at` and `last_modified` are stored and equal

#### Scenario: Editing a line item updates the project's Last modified
- **WHEN** a line item of a project is added, changed, deleted, or its allocations are changed
- **THEN** the project's `last_modified` is updated and `created_at` is unchanged

#### Scenario: Editing a CBS entry updates the template's Last modified
- **WHEN** an entry of a CBS template is added, changed, deleted, moved, indented, outdented, or copied
- **THEN** the template's `last_modified` is updated and `created_at` is unchanged

#### Scenario: Copying gets fresh timestamps
- **WHEN** a project or CBS template is copied (duplicate/paste)
- **THEN** the copy has its own `created_at`/`last_modified` equal to the copy time, independent of the original

#### Scenario: Upgrading an older database
- **WHEN** the application opens a database created before the timestamp columns existed
- **THEN** the columns exist, existing projects get `last_modified = created_at`, existing templates get both timestamps backfilled, and no data is lost

### Requirement: Persist the project's CBS template and the line-item CBS codes
The system SHALL store each project's CBS template reference and each line item's CBS code in the SQLite database and SHALL reload them on startup.

#### Scenario: CBS code survives a restart
- **WHEN** the user adds a line item with a CBS code, quits, and relaunches the application
- **THEN** the line item is shown after relaunch with its CBS code

### Requirement: Seed the built-in SIA BKP template
The system SHALL insert the built-in SIA BKP template with its entries when the database has no built-in template yet.

#### Scenario: Opening a fresh database
- **WHEN** the application starts with a newly created database
- **THEN** the built-in SIA BKP template with its entries exists

### Requirement: Migrate databases created by older versions
The system SHALL add the new tables and columns to an existing database on startup without losing data — including the `cbs_entries.parent_id` and `cbs_entries.position` columns — assigning existing projects the built-in SIA BKP template and existing line items an empty CBS code. Existing entries without a position SHALL receive positions in their current tree order (by code), so their order does not change.

#### Scenario: Opening an old database
- **WHEN** the application starts with a database that has no CBS tables or columns but contains projects and line items
- **THEN** the projects and line items are preserved, projects get the SIA BKP template, and line items get an empty CBS code

#### Scenario: Opening a database from before the hierarchy change
- **WHEN** the application starts with a database whose `cbs_entries` table has no `parent_id` column
- **THEN** the column is added with existing entries as top-level, the built-in template gains the missing BKP entries with their parent links, and all existing data is preserved

#### Scenario: Opening a database from before the position column
- **WHEN** the application starts with a database whose `cbs_entries` table has no `position` column
- **THEN** the column is added, every existing entry gets a position in its current tree order, the built-in template gains the missing BKP entries with their parent links, and all existing data is preserved

### Requirement: Create history tables automatically on startup
The system SHALL create the versioning history tables (one `transaction`
table and one `*_version` history table per versioned entity) automatically
when a database is opened, both for new databases and for databases created
before versioning was introduced, without altering or losing existing data.

#### Scenario: New database gets history tables
- **WHEN** the application creates a new database
- **THEN** the history tables exist alongside the data tables

#### Scenario: Existing database gains history tables without data loss
- **WHEN** the application opens a database that was created before versioning existed and that contains projects and line items
- **THEN** the history tables are added and all previously stored data is still present and unchanged

### Requirement: Version every data change including deletions
The system SHALL record every insert, update, and delete of projects, line
items, CBS templates, and CBS entries in the history tables, with one
transaction entry per committed change set, so that the full history of
each data row — including its deletion — can be traced.

#### Scenario: Creating a project is versioned
- **WHEN** the user creates a project
- **THEN** a history entry for the project exists, linked to a transaction entry

#### Scenario: Updating a line item records a new version
- **WHEN** the user edits a line item's description, quantity, or price
- **THEN** the history table holds the previous version and the new version of the line item

#### Scenario: Deleting data is versioned
- **WHEN** the user deletes a project, line item, template, or CBS entry
- **THEN** the deletion is recorded in the entity's history table

#### Scenario: Reparenting on entry deletion is versioned
- **WHEN** the user deletes a CBS entry that has children
- **THEN** the children's reparenting to top level is recorded in the history table like any other update

#### Scenario: Restarting creates no spurious versions
- **WHEN** the application is restarted and the built-in template is re-synced from its seed
- **THEN** no new history entries are created for unchanged data

### Requirement: Store additional project data
The system SHALL store each project's sponsor, project manager, location,
and short description in the SQLite database and SHALL reload them on
startup. Databases created by older versions SHALL gain the new columns on
open with empty values, without altering or losing existing data.

#### Scenario: Additional data survives a restart
- **WHEN** the user edits a project's sponsor, project manager, location, and short description, quits, and relaunches the application
- **THEN** the stored values are shown again in the project's detail panel

#### Scenario: Opening a database from before the additional fields
- **WHEN** the application opens a database whose `projects` table has no sponsor, project manager, location, or short description columns
- **THEN** the columns are added with empty values and all previously stored projects and line items are preserved

### Requirement: Persist line-item currencies and converted totals
The system SHALL store each line item's currency in a nullable
`line_items.currency_code` column and its converted total in the project's
primary currency in a nullable `line_items.total_default` column, adding
both columns to existing databases and backfilling them (currency = the
project's primary currency, converted total = quantity × unit price).

#### Scenario: Old database is migrated
- **WHEN** an existing database without the new columns is opened
- **THEN** the columns are added and every existing line item gets the project's primary currency and total_default = quantity × unit price

### Requirement: Persist the per-project exchange-rate table
The system SHALL store the exchange-rate table in an `exchange_rates` table
(id, project_id, currency_code, buy_price, sell_price; unique per
project+currency) in the SQLite database, SHALL reload it on startup, and
SHALL include it in undo/redo snapshots.

#### Scenario: Rates survive a restart
- **WHEN** the user edits a buy price, quits, and relaunches the application
- **THEN** the exchange-rates tab shows the edited price after relaunch

### Requirement: Persist line-item notes
The system SHALL store each line item's free-text notes in a
`line_items.notes` column (empty string default), adding the column to
existing databases with empty values for all previously stored line items.

#### Scenario: Old database is migrated
- **WHEN** an existing database without the `notes` column is opened
- **THEN** the column is added and every existing line item gets empty notes

#### Scenario: Notes roundtrip
- **WHEN** a line item is saved with notes text
- **THEN** the notes are stored and returned with the line item

### Requirement: Persist subprojects
The system SHALL store each subproject in a `subprojects` table (id,
project_id, name, description, position), creating the table on existing
databases and backfilling the position in creation order. Deleting a
project SHALL delete its subprojects; subprojects SHALL be snapshot-versioned
and undoable like the other data tables. New subprojects SHALL be appended
at the end; deleting or reordering SHALL renumber positions densely.

#### Scenario: Old database gains the subprojects table
- **WHEN** an existing database without the `subprojects` table is opened
- **THEN** the table (and its history table) is created and the project's subproject list is empty

#### Scenario: Subprojects roundtrip
- **WHEN** a subproject is created for a project and the projects are listed again
- **THEN** the subproject is returned with its project, name, description, and position in list order

#### Scenario: Deleting a project deletes its subprojects
- **WHEN** a project with subprojects is deleted
- **THEN** its subprojects are deleted with it

#### Scenario: Subproject creation is undoable and versioned
- **WHEN** a subproject is created and then undone
- **THEN** the subproject is removed again, and the `subprojects_version` history table records the insert and the delete

#### Scenario: Reordering and deleting subprojects renumbers positions
- **WHEN** subprojects are reordered or one is deleted
- **THEN** the remaining subprojects have dense consecutive positions in the new order, and the changes are versioned and undoable

### Requirement: Persist units of measure in a versioned table
The system SHALL store the configured units of measure in a new versioned
`units` table (unique `code`, `label`), included in snapshots and restores,
seeded with "h"/"Work hours" and "pc"/"Pieces" when empty, and migrated
into existing databases on startup. The line items table SHALL gain a
nullable `unit_code` column referencing a unit's code (NULL = no unit),
added to existing databases by the additive startup migration; existing line
items keep NULL (no unit).

#### Scenario: Fresh database schema
- **WHEN** a new database is created
- **THEN** the `units` and `units_version` tables exist and `line_items` has a nullable `unit_code` column

#### Scenario: Migration of an existing database
- **WHEN** an existing database without the units table and without `line_items.unit_code` is opened
- **THEN** the `units` table is created, seeded with "h" and "pc", the `unit_code` column is added, and existing line items have NULL

#### Scenario: Snapshot and restore cover units and unit codes
- **WHEN** units are added/edited/deleted or a line item's unit changes and a snapshot is restored
- **THEN** the units table and all line items' `unit_code` values return to the snapshotted state

### Requirement: Persist the use_unit flag on line items
The system SHALL store a NOT NULL boolean ``use_unit`` on every line item
(default true), added to existing databases by the additive startup
migration with existing rows backfilled to true. Snapshots and restores
SHALL include the flag, and copying a project SHALL copy it.

#### Scenario: Migration of an existing database
- **WHEN** an existing database without the ``use_unit`` column is opened
- **THEN** the column is added with default true and all existing line items have use_unit = true

#### Scenario: Snapshot and restore cover the flag
- **WHEN** a line item's use_unit is changed and a snapshot is restored
- **THEN** the flag returns to the snapshotted value

### Requirement: Persist unique UUIDv4 identities
The system SHALL store a canonical UUIDv4 string for every current project and CBS template, enforce uniqueness of `uuid` per entity table, and include the UUID in newly written history rows. The CBS template table SHALL also have a partial unique index on `is_builtin WHERE is_builtin = 1` so that at most one built-in template can exist. The built-in SIA BKP template SHALL use the fixed UUID `437799a5-4f6b-4692-8bac-90b16c5961e5` in every database.

#### Scenario: Identity survives a restart
- **WHEN** a project or CBS template is stored and the application restarts
- **THEN** the reloaded row returns exactly the same UUID

#### Scenario: Built-in identity matches across fresh databases
- **WHEN** two independent fresh databases are initialized
- **THEN** both built-in SIA BKP rows have exactly the UUID `437799a5-4f6b-4692-8bac-90b16c5961e5`

#### Scenario: Duplicate identity is rejected
- **WHEN** persistence is asked to store the same UUID twice in one entity table
- **THEN** the duplicate is rejected rather than silently replacing either identity

#### Scenario: Duplicate built-in template is rejected
- **WHEN** persistence is asked to store a second built-in CBS template, even with a different UUID
- **THEN** the partial unique index rejects the insert rather than permitting multiple built-in templates

#### Scenario: New history row carries identity
- **WHEN** a project or CBS template change is versioned
- **THEN** the new history row contains the same UUID as the current data row

### Requirement: Migrate existing rows to UUIDv4
The system SHALL add missing UUID storage to older databases and backfill current rows before creating unique indexes. Projects and user templates SHALL receive random UUIDv4 values; the built-in SIA BKP template SHALL receive `437799a5-4f6b-4692-8bac-90b16c5961e5`. Backfill SHALL be committed before index creation, and existing names and other data SHALL NOT change.

#### Scenario: Opening a database without UUID columns
- **WHEN** startup opens a database whose current project and template rows have no UUID storage
- **THEN** every project and user template receives a valid, distinct random UUIDv4, the built-in SIA BKP row receives `437799a5-4f6b-4692-8bac-90b16c5961e5`, and all unique indexes exist after the backfill

#### Scenario: Existing identities are validated before backfill
- **WHEN** startup finds an invalid nonempty UUID or duplicate existing identity
- **THEN** startup fails loudly before backfilling and leaves the existing values unchanged

#### Scenario: Backfill commits before index creation
- **WHEN** startup has assigned UUIDs to existing rows
- **THEN** the backfill is committed successfully before any missing unique index is created

#### Scenario: Reopening a migrated database
- **WHEN** the migrated database is opened again
- **THEN** all UUIDs remain unchanged and no additional backfill occurs

#### Scenario: Conflicting built-in UUID blocks migration
- **WHEN** startup finds a built-in SIA BKP row whose nonempty UUID differs from `437799a5-4f6b-4692-8bac-90b16c5961e5`
- **THEN** startup fails loudly before backfilling and leaves the conflicting UUID unchanged

#### Scenario: Duplicate built-in rows block migration
- **WHEN** startup finds more than one existing built-in CBS template row
- **THEN** startup fails loudly before backfilling rather than merging, deleting, or rewriting either row

### Requirement: Preserve UUIDs across snapshots and restores
The system SHALL include project and template UUIDs in snapshots and SHALL reuse the recorded values on restore instead of generating replacements. A restore SHALL NOT introduce a built-in SIA BKP UUID that conflicts with `437799a5-4f6b-4692-8bac-90b16c5961e5` or a second built-in template.

#### Scenario: Undoing and redoing an edit
- **WHEN** a project or template edit is undone and redone
- **THEN** every restored version keeps the entity's original UUID

#### Scenario: Restoring a deleted or copied row
- **WHEN** a delete or intentional copy is undone and redone
- **THEN** a reinserted row reuses its recorded UUID rather than receiving a new one

#### Scenario: Restoring the built-in template
- **WHEN** a snapshot containing the built-in SIA BKP template is restored
- **THEN** the restored row reuses exactly `437799a5-4f6b-4692-8bac-90b16c5961e5` and remains the only built-in template

### Requirement: Persist CBS entry types
The system SHALL store a nullable type key of `direct`, `indirect`, or `reserves` for every row in `cbs_entries`, include it in snapshots and version history, and reload it on startup. Missing columns in older databases SHALL be added additively without changing existing entry data.

#### Scenario: Type survives a restart
- **WHEN** a user assigns a type to a CBS entry and reopens the database
- **THEN** the entry returns with exactly the same type key

#### Scenario: Snapshot and history preserve the type
- **WHEN** an entry type is changed and the change is undone or inspected in history
- **THEN** the previous and new type values are preserved with their respective row versions

#### Scenario: Migrating an older database
- **WHEN** startup opens a database without the entry-type column
- **THEN** the column is added, custom entries remain unassigned, and built-in seed entries receive their mapped types without losing codes, descriptions, parents, or positions

#### Scenario: Rejecting an invalid type
- **WHEN** persistence receives a type other than `direct`, `indirect`, `reserves`, or null
- **THEN** the write is rejected and the stored entry remains unchanged
