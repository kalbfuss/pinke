# Spec Delta

## ADDED Requirements

### Requirement: Accessible typography, colors, and interaction targets
The system SHALL apply the qt-ui-design skill's desktop guidelines: screen
titles use a typographic role derived from the system font, error messages
use a semantic color token with at least 4.5:1 contrast on light and dark
backgrounds, interactive targets are at least 24×24 px, and the keyboard
tab order follows the visual order.

#### Scenario: Screen titles use a type role
- **WHEN** a screen with a title is displayed
- **THEN** the title is rendered in a larger, medium-weight font derived from the system font size

#### Scenario: Error text keeps contrast on any background
- **WHEN** a validation error is shown on a light or dark desktop theme
- **THEN** the error text uses a color token with at least 4.5:1 contrast against the background

#### Scenario: Close symbol meets the minimum target size
- **WHEN** the detail panel's close symbol is displayed
- **THEN** its clickable area is at least 24×24 px

#### Scenario: Tab order follows the visual order
- **WHEN** the user navigates the detail panel by keyboard
- **THEN** the focus order follows the visual order (close symbol, then fields, then buttons)
