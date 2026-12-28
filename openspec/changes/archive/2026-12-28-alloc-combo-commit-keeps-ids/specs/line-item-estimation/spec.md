# line-item-estimation Delta

## ADDED Requirements

### Requirement: Combo-cell picks in the allocation table keep their ids through save
Picking a phase or subproject in a combo cell of the allocation table via its
combo editor SHALL store both the entry's id and its name in the cell, and
activating Save SHALL store the allocation rows with those ids (not as
unassigned). Appending a new empty row when the last row is filled SHALL NOT
interrupt the delegate's cell write.

#### Scenario: Phase and subproject survive a save
- **WHEN** the user picks a phase and a subproject in the first row's combo cells and activates Save
- **THEN** the allocation row is stored with that phase and subproject id, and the reloaded panel shows the picked names (not the empty entry)
