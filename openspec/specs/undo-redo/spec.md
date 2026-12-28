# undo-redo Specification

## Purpose

Lets users reverse and re-apply any data change made in the running
session, with a configurable history depth and always-available toolbar
access.

## Requirements

### Requirement: Undo and redo all data changes
The system SHALL record every change to project, line-item, CBS template,
and CBS entry data made through the UI and SHALL undo and redo these
changes in LIFO order within the running session. A new change after an
undo SHALL clear the redo history. Undone deletes SHALL restore the deleted
data including its dependent rows.

#### Scenario: Undo an added project
- **WHEN** the user adds a project and then triggers undo
- **THEN** the project is gone again and the project list shows the previous state

#### Scenario: Undo a deleted project restores its line items
- **WHEN** the user deletes a project with line items and then triggers undo
- **THEN** the project and all its line items are restored with their previous values

#### Scenario: Redo re-applies an undone change
- **WHEN** the user undoes a change and then triggers redo
- **THEN** the change is applied again as if it had never been undone

#### Scenario: A new change clears the redo history
- **WHEN** the user undoes a change and then makes a different change
- **THEN** redo is no longer available

#### Scenario: Failed or empty changes create no undo step
- **WHEN** a change fails validation or is a no-op (e.g. moving an entry at the edge of its sibling group)
- **THEN** no undo step is recorded for it

### Requirement: Configure the maximum number of undo steps
The system SHALL offer a numeric "Maximum undo steps" setting in the
Preferences dialog, persisted per user outside the project database with a
default of 50. Lowering the limit SHALL discard the oldest recorded steps
immediately; a limit of 0 SHALL disable the undo history.

#### Scenario: Default limit
- **WHEN** the user has never changed the setting
- **THEN** up to 50 undo steps are recorded

#### Scenario: Limit survives a restart
- **WHEN** the user sets the maximum undo steps to 10, quits, and relaunches
- **THEN** the setting still shows 10 and the history holds at most 10 steps

#### Scenario: Lowering the limit trims the history
- **WHEN** the user lowers the limit below the number of recorded steps
- **THEN** the oldest steps are discarded immediately

#### Scenario: Zero disables the history
- **WHEN** the user sets the maximum undo steps to 0
- **THEN** no steps are recorded and undo/redo are unavailable

### Requirement: Undo and redo buttons in the toolbar
The system SHALL show Undo and Redo buttons in the toolbar on every tab.
Each button SHALL be enabled exactly when an undo respectively redo step is
available. The shortcuts Ctrl+Z (undo) and Ctrl+Shift+Z or Ctrl+Y (redo)
SHALL trigger the same actions. After an undo or redo, all open views SHALL
refresh, and tabs whose project or template no longer exists SHALL close.

#### Scenario: Buttons are enabled exactly when steps exist
- **WHEN** no undo step is recorded
- **THEN** the Undo button is disabled; after a data change it is enabled

#### Scenario: Buttons appear on every tab
- **WHEN** the user switches between the overview, project, and CBS tabs
- **THEN** the toolbar shows the Undo and Redo buttons on each tab

#### Scenario: Keyboard shortcuts trigger undo and redo
- **WHEN** the user presses Ctrl+Z or Ctrl+Shift+Z
- **THEN** the same undo respectively redo action runs as with the buttons

#### Scenario: Views refresh and stale tabs close after undo
- **WHEN** the user undoes a change while project or template tabs are open
- **THEN** all open views show the restored data and tabs of deleted projects or templates are closed

#### Scenario: Buttons show the usual symbols
- **WHEN** the user looks at the toolbar
- **THEN** the Undo and Redo buttons display the usual curved-arrow symbols, independent of the desktop icon theme

### Requirement: Undo exchange-rate edits and rate conversions
The system SHALL record `set_exchange_rate` calls and the exchange-rate
changes caused by changing a project's primary currency (`update_project`)
in the undo history, so undoing restores the previous rates and all line
items' previous converted totals.

#### Scenario: Undoing a rate change
- **WHEN** the user changes a buy price in the exchange-rates tab and then undoes
- **THEN** the old buy price and the previously computed converted totals are restored

#### Scenario: Undoing a primary-currency change
- **WHEN** the user changes the project's primary currency (converting the rate table) and then undoes
- **THEN** the old primary currency, the old rate table, and the old converted totals are restored

### Requirement: Unit-of-measure changes are undoable
The system SHALL record `create_unit`, `update_unit`, and `delete_unit` as
mutating storage methods, so adding, editing, or deleting a unit of measure
in the Preferences dialog can be undone and redone like other data changes.

#### Scenario: Undoing a unit deletion
- **WHEN** the user deletes a unit of measure and then undoes
- **THEN** the unit reappears in the units list with its code and label

#### Scenario: Undoing a unit edit
- **WHEN** the user edits a unit's label and then undoes
- **THEN** the previous label is restored
