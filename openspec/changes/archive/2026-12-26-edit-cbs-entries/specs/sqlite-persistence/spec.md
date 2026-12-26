# Spec Delta

## MODIFIED Requirements

### Requirement: Store CBS templates and their entries
The system SHALL store every CBS template (name, built-in flag) and every entry (template, code, description, optional parent entry reference, sibling position) in the SQLite database in the tables `cbs_templates` and `cbs_entries`, with entry codes unique per template, the parent reference in the nullable `cbs_entries.parent_id` column (NULL for top-level entries), and the sibling position in the nullable `cbs_entries.position` column (NULL = order by code), and SHALL reload them on startup.

#### Scenario: Template survives a restart
- **WHEN** the user creates a CBS template with entries, quits, and relaunches the application
- **THEN** the template and its entries are shown after relaunch

#### Scenario: Parent reference survives a restart
- **WHEN** the user adds a child entry under a parent entry, quits, and relaunches the application
- **THEN** the child entry is shown after relaunch below its parent

#### Scenario: Custom order survives a restart
- **WHEN** the user reorders entries, quits, and relaunches the application
- **THEN** the entries are shown after relaunch in the reordered sequence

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
