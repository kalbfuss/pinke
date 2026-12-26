# cbs-template-management Specification

## Purpose

Lets users manage Cost Breakdown Structure templates (Kostenstrukturplan) separately from projects: multiple templates, each with entries that carry a code and an optional description.

## Requirements

### Requirement: Create a CBS template with a non-empty, unique name
The system SHALL allow creating a CBS template with a non-empty name that is unique among all templates, and SHALL reject empty or duplicate names.

#### Scenario: Creating a template
- **WHEN** the user enters a new, non-empty template name and confirms
- **THEN** the template is created, stored, and appears in the template list

#### Scenario: Rejecting an empty or duplicate name
- **WHEN** the user attempts to create a template with an empty name or a name that already exists
- **THEN** no template is created and an error message is shown

### Requirement: List all CBS templates
The system SHALL show every stored CBS template in the CBS management view, including the built-in SIA BKP template.

#### Scenario: Viewing the template list
- **WHEN** the CBS management view is displayed
- **THEN** every stored template is listed by name

### Requirement: Rename a CBS template
The system SHALL allow renaming a template, subject to the same non-empty, unique name rule as creation.

#### Scenario: Renaming a template
- **WHEN** the user changes a template's name to a valid one and confirms
- **THEN** the template is renamed and the new name is shown in the template list

### Requirement: Delete a CBS template
The system SHALL delete a user-created template when the user confirms deletion, and SHALL NOT allow deleting the built-in SIA BKP template. Deleting a template SHALL NOT delete or change projects or line items; existing line items keep their stored CBS code as plain text.

#### Scenario: Deleting a user-created template
- **WHEN** the user confirms deletion of a user-created template
- **THEN** the template and its entries are removed; projects and line items remain unchanged

#### Scenario: Built-in template cannot be deleted
- **WHEN** the user attempts to delete the built-in SIA BKP template
- **THEN** the template is not deleted and an error message is shown

### Requirement: Add an entry with a code and an optional description
The system SHALL allow adding an entry to a template with a code that is unique within that template and an optional description.

#### Scenario: Adding an entry with a description
- **WHEN** the user adds an entry with a code not yet used in the template and a description
- **THEN** the entry is stored with its code and description and shown in the template's entry list

#### Scenario: Adding an entry without a description
- **WHEN** the user adds an entry with a code and leaves the description empty
- **THEN** the entry is stored with an empty description

#### Scenario: Rejecting a duplicate code within the template
- **WHEN** the user adds an entry whose code already exists in the same template
- **THEN** the entry is not added and an error message is shown

### Requirement: Edit and remove entries
The system SHALL allow editing an entry's code and description (subject to the same code-uniqueness rule) and removing an entry. Removing an entry SHALL NOT change existing line items, which keep their stored code.

#### Scenario: Editing an entry
- **WHEN** the user changes an entry's description and confirms
- **THEN** the entry shows the new description

#### Scenario: Removing an entry
- **WHEN** the user deletes an entry
- **THEN** the entry is removed from the template; line items that referenced its code keep their code

### Requirement: Seed the SIA BKP as a built-in template
The system SHALL create the SIA BKP template, marked as built-in, on first run when it does not exist yet, seeded with the full BKP code hierarchy as listed at https://edict.ch/de/bkp — main chapters, groups, trades, and sub-positions (codes such as `2`, `21`, `211`, `211.0`) with their official titles and parent links.

#### Scenario: First launch on an empty database
- **WHEN** the application starts with a fresh, empty database
- **THEN** the SIA BKP template exists, is marked as built-in, and contains the full BKP hierarchy (e.g. chapter `2` with group `21`, trade `211`, and sub-position `211.0` linked as parent and child)

### Requirement: Synchronize the built-in template with the bundled BKP seed on startup
The system SHALL synchronize the built-in SIA BKP template with the bundled seed on every startup: entries missing from the database are added, seed entries carry the official title and parent link, and entries the user added on top of the seed are kept.

#### Scenario: Upgrading an existing database
- **WHEN** the application starts with a database whose built-in template contains only some of the BKP entries
- **THEN** the missing BKP entries are added with their parent links, the seed entries show the official titles, and user-added entries of the built-in template remain
