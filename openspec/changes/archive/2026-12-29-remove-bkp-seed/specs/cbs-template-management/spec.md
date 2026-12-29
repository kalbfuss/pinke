# cbs-template-management Delta

## MODIFIED Requirements

### Requirement: Seed types in the built-in SIA BKP template
The built-in example archive `examples/cbs templates/SIA-BKP.pinke` SHALL be the single source of the SIA BKP data: codes, official German titles, parent links, positions, and entry types following the documented BKP chapter and second-level group mapping, with group 58 and all its descendants assigned to `reserves`. Installing the example on an empty database assigns every seed entry its type; startup does not modify seed types of an existing database.

#### Scenario: Fresh built-in template
- **WHEN** the built-in SIA BKP example is imported into an empty database
- **THEN** every seed entry has its mapped type, including direct building work, indirect fees and reserves group 58

#### Scenario: Representative group assignments
- **WHEN** the built-in seed is inspected
- **THEN** physical construction groups are direct, honorar and administrative groups are indirect, site overhead groups 12 and 13 are indirect, external infrastructure groups 05 and 06 are direct, and group 58 is reserves
