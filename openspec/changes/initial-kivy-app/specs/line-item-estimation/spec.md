# Spec Delta

## Purpose

Lets users capture the cost-driving line items of a project — each with a description, quantity, and unit price — and computes the project total from them.

## ADDED Requirements

### Requirement: Add a line item with valid values
The system SHALL add a line item only when it has a non-empty description, a quantity greater than zero, and a unit price of zero or more.

#### Scenario: Adding a valid line item
- **WHEN** the user enters a description, a positive quantity, and a unit price, then confirms
- **THEN** the line item is added to the project and shown in the project's line-item list

#### Scenario: Rejecting invalid values
- **WHEN** the user attempts to add a line item with an empty description, a quantity of zero or less, or a negative unit price
- **THEN** the line item is not added and an error message is shown

### Requirement: Edit an existing line item
The system SHALL allow editing the description, quantity, and unit price of an existing line item, subject to the same validity rules as adding.

#### Scenario: Editing a line item
- **WHEN** the user changes a line item's values to valid ones and confirms
- **THEN** the line item is updated and the project total reflects the new values

### Requirement: Remove a line item
The system SHALL remove a line item from the project when the user deletes it.

#### Scenario: Deleting a line item
- **WHEN** the user deletes a line item
- **THEN** the line item is removed from the project and the project total is recomputed without it

### Requirement: Compute the project total
The system SHALL display the project total as the sum of quantity × unit price over all line items, formatted as a currency amount with two decimal places.

#### Scenario: Total with several line items
- **WHEN** a project has line items of 2 × 50.00 and 3 × 10.50
- **THEN** the displayed project total is 131.50

#### Scenario: Total of an empty project
- **WHEN** a project has no line items
- **THEN** the displayed project total is 0.00
