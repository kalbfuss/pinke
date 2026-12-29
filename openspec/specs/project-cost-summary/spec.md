# project-cost-summary Specification

## Purpose

Lets users analyze a project's allocated costs as a read-only pivot table by CBS cost type, top-level CBS element, project phase, and subproject without losing incomplete or legacy amounts.

## Requirements

### Requirement: Calculate allocated costs in the project currency
The system SHALL calculate pivot amounts from line-item allocations. Unit-based allocations SHALL use allocation quantity × unit price; direct-cost allocations SHALL use their entered amount. Each allocation SHALL be converted independently into the project's primary currency before aggregation.

#### Scenario: Unit-based allocations
- **WHEN** a line item with quantity 2 and unit price 50 is split into two allocations of quantity 1
- **THEN** each allocation contributes 50 in the item currency before conversion and the two pivot cells sum to 100 after conversion

#### Scenario: Direct costs and credits use their own conversion direction
- **WHEN** direct-cost allocations contain a positive amount and a negative credit in a foreign currency
- **THEN** the positive amount uses the project's buy rate, the credit uses its sell rate, and each converted amount is aggregated independently

### Requirement: Group rows by direct CBS type and top-level ancestor
The system SHALL use the type stored on each line item's directly assigned CBS entry as the first row level and that entry's top-level ancestor as the second level. Types SHALL NOT be inherited from ancestors. Cost types SHALL be ordered direct, indirect, reserves, then Not assigned; CBS rows SHALL follow template order and omit entries without line items.

#### Scenario: Leaf type differs from its ancestor type
- **WHEN** a line item is assigned to a direct child entry whose top-level ancestor is indirect
- **THEN** its amount appears under the Direct cost type and that top-level ancestor, not under Indirect

#### Scenario: One ancestor has differently typed descendants
- **WHEN** line items below the same top-level entry use direct and indirect child entries
- **THEN** the top-level entry appears once under Direct and once under Indirect with the respective amounts

#### Scenario: Missing leaf type is not inherited
- **WHEN** the directly assigned entry has no type but its parent has a type
- **THEN** the amount appears under Not assigned rather than the parent's type

### Requirement: Group columns by phase and subproject
The system SHALL use project phases as the first column level and subprojects as the second level, each in configured order. Every configured phase/subproject combination SHALL have a detail column, including combinations without costs.

#### Scenario: Complete phase and subproject matrix
- **WHEN** a project has two phases and two subprojects
- **THEN** the summary provides four phase/subproject detail columns in configured order

#### Scenario: Combination without an allocation
- **WHEN** one configured phase/subproject combination has no allocated amount
- **THEN** its detail column remains present and its empty cells follow the zero-display rule

### Requirement: Retain unassigned, unknown, and legacy amounts
The system SHALL NOT drop amounts because classifications are incomplete. Missing cost types and missing phase or subproject IDs SHALL use localized Not assigned groups. Unresolvable CBS codes SHALL use an Unknown second-level row under Not assigned. Legacy items without allocation rows SHALL count as one wholly unassigned allocation.

#### Scenario: Unknown CBS code
- **WHEN** a line item references a code absent from the project's CBS template
- **THEN** its amount appears in an Unknown row under Not assigned and remains included in all applicable totals

#### Scenario: Partially unassigned allocation
- **WHEN** an allocation has only a phase, only a subproject, or neither
- **THEN** its amount appears in the corresponding Not assigned phase and/or subproject group without being omitted or duplicated

#### Scenario: Legacy item without allocations
- **WHEN** a legacy line item has no allocation rows
- **THEN** its whole quantity or direct-cost amount is treated as one allocation with no phase and no subproject, matching the existing cost editor

### Requirement: Hide first pivot levels independently
The system SHALL provide independent switches for hiding the cost-type row level and the phase column level. The second level SHALL move up and amounts SHALL be summed across the hidden level. Both switches SHALL work independently and together without changing stored data.

#### Scenario: Hide cost types
- **WHEN** the cost-type switch is activated while one top-level CBS element has direct and indirect amounts
- **THEN** those amounts combine into one row for that top-level CBS element and the cost-type groups disappear

#### Scenario: Hide phases
- **WHEN** the phase switch is activated while one subproject has amounts in two phases
- **THEN** those amounts combine into one column for that subproject and the phase groups disappear

#### Scenario: Restore both levels
- **WHEN** both switches have been activated and then deactivated
- **THEN** the original cost-type/top-level CBS rows and phase/subproject columns return with their unaggregated amounts

### Requirement: Show group subtotals and overall totals
The system SHALL show cost-type group rows as subtotals, a Total column per visible phase, row totals in the rightmost Grand total column, column totals in the bottom Grand total row, and one grand total at their intersection. Hidden-level subtotals SHALL disappear without changing the grand total. Amounts SHALL be summed before locale-aware currency formatting; zero or missing detail cells SHALL display `-`.

#### Scenario: Totals reconcile without double counting
- **WHEN** several cost types, CBS elements, phases, and subprojects contain amounts
- **THEN** group subtotals, row totals, column totals, and the grand total each equal the sum of their underlying detail amounts and the grand total equals the converted project total

#### Scenario: Hidden-level subtotals disappear
- **WHEN** a first level is hidden while its groups have nonzero subtotals
- **THEN** those group subtotals disappear and the remaining row, column, and grand totals still include all underlying amounts

#### Scenario: Zero and missing detail amounts
- **WHEN** a detail cell has no allocation or allocates a net zero amount
- **THEN** the cell displays `-` while its row remains present if it has line items and total cells show their computed amounts

### Requirement: Keep the pivot read-only
The system SHALL NOT create, modify, or delete project, CBS, line-item, allocation, phase, subproject, currency, or exchange-rate data when a summary is opened, its switches are changed, or it is refreshed.

#### Scenario: Interactive summary operations do not mutate the estimate
- **WHEN** a user opens a summary, toggles both switches, and activates Refresh
- **THEN** the stored project data and line-item totals remain unchanged and the pivot cells do not accept editing
