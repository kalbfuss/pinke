# app-shell Delta

## MODIFIED Requirements

### Requirement: Accessible typography, colors, and interaction targets
The system SHALL apply the qt-ui-design skill's desktop guidelines: screen
titles use a typographic role derived from the system font, error messages
use a semantic color token with at least 4.5:1 contrast on light and dark
backgrounds, error labels SHALL wrap long messages onto multiple lines
instead of clipping them, message-box texts SHALL wrap onto multiple lines
instead of overflowing the dialog or screen, interactive targets are at
least 24×24 px, and the keyboard tab order follows the visual order.

#### Scenario: Screen titles use a type role
- **WHEN** a screen with a title is displayed
- **THEN** the title is rendered in a larger, medium-weight font derived from the system font size

#### Scenario: Error text keeps contrast on any background
- **WHEN** a validation error is shown on a light or dark desktop theme
- **THEN** the error text uses a color token with at least 4.5:1 contrast against the background

#### Scenario: Long error messages wrap instead of being clipped
- **WHEN** a long validation message (e.g. a German sentence longer than the panel width) is shown in an error label
- **THEN** the label wraps the text onto multiple lines and the full message is readable

#### Scenario: Long message-box texts wrap instead of being clipped
- **WHEN** a message box (confirmation, warning, or error) shows a text longer than the available dialog width, e.g. a long German error sentence
- **THEN** the text label wraps the text onto multiple lines and the full message stays visible inside the dialog

#### Scenario: Close symbol meets the minimum target size
- **WHEN** the detail panel's close symbol is displayed
- **THEN** its clickable area is at least 24×24 px

#### Scenario: Tab order follows the visual order
- **WHEN** the user navigates the detail panel by keyboard
- **THEN** the focus order follows the visual order (close symbol, then fields, then buttons)
