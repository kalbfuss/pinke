# line-item-estimation Delta

## MODIFIED Requirements

### Requirement: Drill down the CBS code picker level by level
The line-item panel's CBS code picker SHALL offer only lowest-level entries
of the project's CBS template as selectable codes. The picker field SHALL
display the selected code independently of the shown level. When the
picker's dropdown is opened, only the first-level entries SHALL be listed;
clicking an entry with children SHALL open the next level below that entry
and keep the dropdown open; clicking a lowest-level entry SHALL select its
code.

#### Scenario: Dropdown opens at the first level
- **WHEN** the user opens the CBS code picker's dropdown
- **THEN** only the first-level entries of the project's CBS template are listed

#### Scenario: Clicking an entry opens the next level
- **WHEN** the user clicks an entry with children in the CBS code picker's dropdown
- **THEN** the dropdown shows that entry's children (the next level) and stays open

#### Scenario: Clicking a lowest-level entry selects its code
- **WHEN** the user clicks a lowest-level entry in the CBS code picker's dropdown
- **THEN** the entry's code is selected, the field shows it, and the dropdown closes

## ADDED Requirements

### Requirement: Size the CBS code picker dropdown to its content
The CBS code picker's dropdown height SHALL adapt to the listed entries
(all of them when they fit, including the search field) and SHALL NOT exceed
the application window's bounds.

#### Scenario: Dropdown height follows its content
- **WHEN** the dropdown lists few entries
- **THEN** its height fits the listed entries and the search field, without reserving space for hidden rows

#### Scenario: Dropdown stays inside the application window
- **WHEN** the dropdown lists many entries (e.g. a broad search result) that would extend past the window's bottom edge
- **THEN** the dropdown's height is capped so it does not exceed the application window's bounds
