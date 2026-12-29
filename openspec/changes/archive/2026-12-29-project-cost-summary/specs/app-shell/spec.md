# Spec Delta

## ADDED Requirements

### Requirement: Open a cost summary from project views
The system SHALL add a Cost summary icon action to the project overview and project detail toolbars. It SHALL open the selected or current project's summary in a new closable tab, or focus that project's existing summary tab. The overview action SHALL require a selected project and SHALL show a localized selection error otherwise.

#### Scenario: Open from the project overview
- **WHEN** the user selects a project on the overview and activates Cost summary
- **THEN** a summary tab for that project opens and becomes active without opening a project detail tab

#### Scenario: Open from project details
- **WHEN** the user activates Cost summary on a project detail tab
- **THEN** a summary tab for the same project opens and becomes active

#### Scenario: Reopen an existing summary
- **WHEN** the user activates Cost summary for a project whose summary tab is already open
- **THEN** the existing summary tab becomes active and no duplicate tab is created

#### Scenario: No overview project selected
- **WHEN** the user activates Cost summary on the overview with no project selected or with only a folder selected
- **THEN** no summary tab opens and a localized selection error is shown

### Requirement: Refresh a cost summary on demand
The system SHALL show a Refresh icon action with a localized tooltip when a cost-summary tab is active. Opening a summary SHALL compute it initially. Activating Refresh SHALL recompute it from current stored data while preserving both level-switch states. Changes in other views SHALL NOT automatically recompute an open summary.

#### Scenario: Refresh after data changes
- **WHEN** line items or allocations change after a summary was opened and the user activates Refresh
- **THEN** the summary shows the recalculated amounts and its two switch states remain unchanged

#### Scenario: Other views do not refresh the summary implicitly
- **WHEN** project data changes in a detail or overview view while the summary remains open
- **THEN** the summary keeps its last computed amounts until Refresh is activated or the summary is reopened

#### Scenario: Initial computation
- **WHEN** a cost-summary tab is opened for a project with stored line items
- **THEN** the summary immediately shows amounts computed from the current stored data

### Requirement: Keep cost summary tab lifecycle independent
Cost summary tabs SHALL be closable and SHALL close when their project no longer exists. Closing a project's detail tab SHALL NOT close its summary tab.

#### Scenario: Close the detail tab only
- **WHEN** a project has both detail and summary tabs open and the user closes the detail tab
- **THEN** the summary tab remains open and usable

#### Scenario: Delete the owning project
- **WHEN** a project with an open summary tab is deleted
- **THEN** its summary tab closes and its tab registry entry is removed
