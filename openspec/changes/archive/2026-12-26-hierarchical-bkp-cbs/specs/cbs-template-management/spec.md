# Spec Delta

## MODIFIED Requirements

### Requirement: Seed the SIA BKP as a built-in template
The system SHALL create the SIA BKP template, marked as built-in, on first run when it does not exist yet, seeded with the full BKP code hierarchy as listed at https://edict.ch/de/bkp — main chapters, groups, trades, and sub-positions (codes such as `2`, `21`, `211`, `211.0`) with their official titles and parent links.

#### Scenario: First launch on an empty database
- **WHEN** the application starts with a fresh, empty database
- **THEN** the SIA BKP template exists, is marked as built-in, and contains the full BKP hierarchy (e.g. chapter `2` with group `21`, trade `211`, and sub-position `211.0` linked as parent and child)

## ADDED Requirements

### Requirement: Synchronize the built-in template with the bundled BKP seed on startup
The system SHALL synchronize the built-in SIA BKP template with the bundled seed on every startup: entries missing from the database are added, seed entries carry the official title and parent link, and entries the user added on top of the seed are kept.

#### Scenario: Upgrading an existing database
- **WHEN** the application starts with a database whose built-in template contains only some of the BKP entries
- **THEN** the missing BKP entries are added with their parent links, the seed entries show the official titles, and user-added entries of the built-in template remain
