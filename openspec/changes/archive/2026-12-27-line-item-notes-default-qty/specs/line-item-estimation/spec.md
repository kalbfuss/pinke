# line-item-estimation Delta

## MODIFIED Requirements

### Requirement: Edit line items in a detail panel
The system SHALL show an editable line-item detail panel beside the items
tree, oriented at the project detail panel: a CBS code picker whose dropdown
opens with a search field at its top edge, fields Description, Qty, and Unit
price, Save and Delete buttons, a close symbol in its top-right corner, and a
user-adjustable persisted width. The panel SHALL support a create mode
(Add item action) and an edit mode (row selection).

#### Scenario: Selecting a row opens the panel
- **WHEN** the user selects a line-item row
- **THEN** the detail panel shows that item's values in editable fields

#### Scenario: Closing the panel
- **WHEN** the user activates the close symbol
- **THEN** the panel is hidden and the tree remains usable

#### Scenario: Panel width persists
- **WHEN** the user drags the panel's left edge to a new width and restarts the application
- **THEN** the panel reopens at the adjusted width

#### Scenario: Legacy code must be reassigned
- **WHEN** the user opens a legacy line item whose CBS code belongs to an entry with children in the panel and activates Save without changing the code
- **THEN** the line item is not changed and an error message asks for a lowest-level entry

## MODIFIED Requirements

### Requirement: Show computed totals in the line-item panel
The line-item detail panel SHALL show two additional read-only labels,
"Total in local currency" and "Total" (the amount converted into the
project's primary currency). The labels SHALL NOT be editable fields and
SHALL be recomputed whenever Qty, Unit price, or the picked currency changes,
and whenever the project's exchange-rate table changes while the panel is open.

#### Scenario: Totals follow Qty and Unit price edits
- **WHEN** the user edits Qty or Unit price in the line-item panel
- **THEN** "Total in local currency" and "Total" show the recomputed values immediately

#### Scenario: Totals follow the picked currency
- **WHEN** the user picks a different currency in the panel
- **THEN** "Total in local currency" is shown in that currency and "Total" uses its exchange rate

#### Scenario: Totals follow exchange-rate changes
- **WHEN** the user changes a buy price in the exchange-rates dialog while a line-item panel of the project is open
- **THEN** the panel's "Total" label shows the recomputed converted total

#### Scenario: Fields are read-only
- **WHEN** the user tries to edit the "Total in local currency" or "Total" field
- **THEN** the field is a plain label and does not accept input

## ADDED Requirements

### Requirement: Notes field and Qty default in the line-item panel
Create mode of the line-item panel SHALL start with Qty "1". At the end of
the panel SHALL be a "Notes" text field (stored on the line item) whose height
the user can drag with the mouse; an adjusted height SHALL be persisted and
restored on the next start.

#### Scenario: New entry starts with Qty 1
- **WHEN** the user activates Add item
- **THEN** the Qty field shows "1" (and the CBS code field is empty until a code is picked)

#### Scenario: Notes field at the end of the panel
- **WHEN** the line-item panel is shown
- **THEN** a "Notes" text field is shown below the other fields, and its height can be dragged with the mouse

#### Scenario: Notes height persists
- **WHEN** the user drags the Notes field's height and restarts the application
- **THEN** the field reopens at the adjusted height
