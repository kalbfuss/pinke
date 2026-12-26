# Spec Delta

## ADDED Requirements

### Requirement: Show the total cost per project in the overview
The system SHALL display each project's total cost in a "Total" column of the project overview table, formatted as a currency amount with two decimal places, and SHALL show updated totals whenever the overview tab is displayed.

#### Scenario: Project with line items
- **WHEN** the project overview is displayed and a project has line items of 2 x 50.00 and 3 x 10.50
- **THEN** the project's row shows 131.50 in the Total column

#### Scenario: Project without line items
- **WHEN** the project overview is displayed and a project has no line items
- **THEN** the project's row shows 0.00 in the Total column

#### Scenario: Totals update after edits
- **WHEN** the user changes line items in a project tab and switches back to the project overview tab
- **THEN** the Total column shows the updated totals
