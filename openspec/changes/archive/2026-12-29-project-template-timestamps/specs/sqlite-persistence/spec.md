# sqlite-persistence Delta

## ADDED Requirements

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
