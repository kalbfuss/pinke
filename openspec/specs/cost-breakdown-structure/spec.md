# cost-breakdown-structure Specification

## Purpose

Structures cost estimates along a Cost Breakdown Structure (CBS, Kostenstrukturplan): every line item carries a code taken from an entry of the project's CBS template, and several line items may share the same code.

## Requirements

### Requirement: Assign a CBS template to each project
The system SHALL assign every project a CBS template, defaulting to the built-in SIA BKP template when the user does not choose another one, and SHALL show the project's template in the project detail view.

#### Scenario: Creating a project without choosing a template
- **WHEN** the user creates a project and does not pick a template
- **THEN** the project uses the built-in SIA BKP template

#### Scenario: Creating a project with another template
- **WHEN** the user creates a project and picks a different template
- **THEN** the project uses that template

### Requirement: Validate the line-item CBS code against the project's template entries
The system SHALL accept a line item's CBS code only when it is a non-empty code of an entry in the project's CBS template.

#### Scenario: Accepting a code from the template
- **WHEN** the user adds a line item whose CBS code matches an entry of the project's template
- **THEN** the line item is added with that code

#### Scenario: Rejecting an unknown code
- **WHEN** the user adds a line item whose CBS code does not exist in the project's template
- **THEN** the line item is not added and an error message is shown

#### Scenario: Rejecting an empty code
- **WHEN** the user adds a line item without a CBS code
- **THEN** the line item is not added and an error message is shown

### Requirement: Show the entry description when picking a code
The system SHALL show each entry's description next to its code when the user picks a CBS code for a line item.

#### Scenario: Picking a code
- **WHEN** the code picker for a line item is opened
- **THEN** each listed code is shown together with its entry description

### Requirement: Allow several line items with the same CBS code
The system SHALL NOT require CBS codes to be unique within a project; multiple line items may carry the same code.

#### Scenario: Two line items sharing one code
- **WHEN** the user adds two line items with the same CBS code
- **THEN** both line items are stored with that code and both are included in the project total
