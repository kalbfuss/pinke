# app-shell Delta

## MODIFIED Requirements

### Requirement: Toolbar with the screen's primary actions
The system SHALL show a toolbar (QToolBar) directly below the menu bar whose actions are icons with tooltips instead of text buttons. The toolbar SHALL show the primary actions of the active tab's view, each exactly once as QActions. On project detail tabs, the Exchange rates action SHALL use a euro sign (€) as its icon. The Add project, Add item, Add template, and CBS editor Add actions SHALL use the same large white page icon with a plus badge. On the project overview, the CBS templates action SHALL use a hierarchical-list icon.

#### Scenario: Toolbar on the project list
- **WHEN** the project overview tab is active
- **THEN** the toolbar shows icon actions with tooltips for Add project (displayed as a large white page with a plus badge), Delete (acting on the selected project row), and CBS templates (displayed as a hierarchical list), each exactly once

#### Scenario: Toolbar on a project detail tab
- **WHEN** a project detail tab is active
- **THEN** the toolbar shows icon actions with tooltips for Add item (displayed as the same large white page with a plus badge as Add project), Delete (acting on the selected line-item row), and Exchange rates (displayed as a euro sign (€) and opening the project's exchange-rate table in a modal dialog), each exactly once

#### Scenario: Toolbar on the CBS overview tab
- **WHEN** the CBS overview tab is active
- **THEN** the toolbar mirrors the project overview: icon actions with tooltips for Add template, New folder, Delete, Copy, Cut, Paste, Duplicate, Expand all, Collapse all, and Expand to level…, each exactly once, acting on the selected template or folder node

#### Scenario: Toolbar on the CBS editor
- **WHEN** the entry view of a template is displayed in its tab
- **THEN** the toolbar shows icon actions with tooltips for Add (displayed as the same large white page with a plus badge as Add project), Up, Down, In, Out, Delete, Copy, Cut, Paste, Duplicate, Expand all, Collapse all, Expand to level…, each exactly once, and they act on the selected entry node
