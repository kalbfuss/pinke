# Spec Delta

## ADDED Requirements

### Requirement: Align table columns by content type
The system SHALL left-align text columns and right-align numeric columns in every table, and SHALL align each column header the same way as its column's content. Numeric columns are Qty, Unit price, and Total in the line-item table and Total in the project overview; all other columns, including CBS code, are text columns.

#### Scenario: Text column left-aligned
- **WHEN** the line-item table of a project is displayed
- **THEN** the Description column's cells and header are left-aligned

#### Scenario: Numeric columns right-aligned
- **WHEN** the line-item table of a project is displayed
- **THEN** the Qty, Unit price, and Total columns' cells and headers are right-aligned

#### Scenario: Overview Total column right-aligned
- **WHEN** the project overview is displayed
- **THEN** the Total column's cells and header are right-aligned while the Project and CBS columns stay left-aligned
