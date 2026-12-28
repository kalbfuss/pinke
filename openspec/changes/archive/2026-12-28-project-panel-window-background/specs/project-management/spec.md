# project-management Delta

## ADDED Requirements

### Requirement: The project detail panel blends with the window background
The editable detail panel right of the project overview tree SHALL NOT paint
its own darker background; it SHALL show the same background as the rest of
the window (the scroll area's viewport SHALL NOT auto-fill a separate color).

#### Scenario: Panel background matches the window
- **WHEN** the project detail panel is open right of the overview tree
- **THEN** the panel's background is the same lighter gray as the rest of the window, not a darker gray
