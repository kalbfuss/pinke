# Spec Delta

## ADDED Requirements

### Requirement: Remember the window size and maximized state across restarts
The system SHALL open with a larger default window size when no saved state exists, SHALL save the window size and maximized state when the application closes, and SHALL restore them on the next start.

#### Scenario: First start with a larger default size
- **WHEN** the application starts and no window state has been saved yet
- **THEN** the window opens with the larger default size

#### Scenario: Restoring the saved size
- **WHEN** the user resizes the window, quits, and relaunches the application
- **THEN** the window opens with the saved size

#### Scenario: Restoring the maximized state
- **WHEN** the window was maximized when the application closed
- **THEN** the window opens maximized on the next start
