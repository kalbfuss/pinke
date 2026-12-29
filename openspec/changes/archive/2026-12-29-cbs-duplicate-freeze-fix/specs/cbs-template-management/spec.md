# cbs-template-management Delta

## MODIFIED Requirements

### Requirement: Clipboard operations on CBS entries
The system SHALL offer Copy, Cut, Paste, and Duplicate actions for the selected entry: Copy places the entry on the session clipboard, Cut places it as a move, Paste inserts the clipboard entry under the selected entry (or at top level when nothing is selected) — a cut moves the whole subtree and clears the clipboard, a copy deep-copies the subtree with fresh unique codes and keeps the clipboard — and Duplicate copies the entry into its own parent. Moving an entry into its own descendant SHALL be rejected with an error message; copied entries SHALL get unique codes within the template (e.g. "<code> (copy)"). These operations SHALL respond immediately even for large subtrees (hundreds of entries): the storage SHALL not reload or flush row-by-row (no per-row session lookup, one flush per batch).

#### Scenario: Duplicating an entry
- **WHEN** the user selects an entry with children and activates Duplicate
- **THEN** the whole subtree is copied into the same parent with fresh unique codes and the copy is selected

#### Scenario: Copy and paste under another entry
- **WHEN** the user copies an entry, selects another entry, and activates Paste
- **THEN** a deep copy of the subtree appears under the selected entry with unique codes, and the clipboard stays for further pastes

#### Scenario: Cut and paste moves the subtree
- **WHEN** the user cuts an entry, selects another entry, and activates Paste
- **THEN** the entry and its subtree move under the selected entry and the clipboard is cleared

#### Scenario: Pasting into its own descendant is rejected
- **WHEN** the user cuts an entry and pastes it under one of its own descendants
- **THEN** nothing is moved and an error message is shown

#### Scenario: Duplicating a large subtree responds immediately
- **WHEN** the user selects an entry whose subtree has hundreds of entries (e.g. a chapter of the built-in SIA BKP) and activates Duplicate
- **THEN** the whole subtree is copied without a noticeable delay
