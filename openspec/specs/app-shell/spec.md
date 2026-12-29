# app-shell Specification

## Purpose

Provides the graphical application shell that users launch on desktop or mobile devices, presenting a localized interface and navigation between the project list and project detail views.

## Requirements

### Requirement: Application starts on the project list
The system SHALL open directly into the project list view when launched.

#### Scenario: First launch with no projects
- **WHEN** the application is started and no projects exist yet
- **THEN** the project list is shown with an empty-state message indicating that no projects exist

#### Scenario: Launch with existing projects
- **WHEN** the application is started and projects have been created before
- **THEN** the project list shows all stored projects

### Requirement: Localized user interface
The system SHALL display all user-visible labels, buttons, and messages in
the active interface language chosen in the Preferences dialog (system
language by default, English as fallback) instead of hard-coded English.

#### Scenario: Inspecting visible text
- **WHEN** any screen of the application is displayed
- **THEN** every visible label, button, and message is in the active interface language

#### Scenario: Default language
- **WHEN** the user has never chosen a language
- **THEN** the visible texts follow the system language, falling back to English for unsupported locales

### Requirement: Navigation between project list and project detail
The system SHALL navigate between views by switching tabs in a tab widget below the toolbar instead of swapping a single stacked screen: the project overview is a permanent tab, and each opened project or CBS template is shown in its own closable tab. The former Back actions are removed; users return to the overview by selecting its tab or by closing a detail tab.

#### Scenario: Opening a project
- **WHEN** the user opens a project from the project overview
- **THEN** a tab with that project's detail view is opened and selected

#### Scenario: Returning to the list
- **WHEN** the user selects the project overview tab or closes a project tab
- **THEN** the project overview is shown again

#### Scenario: Two projects open at the same time
- **WHEN** the user opens a second project while a first project tab is open
- **THEN** both project tabs exist and each shows its own project

### Requirement: Consistent behavior across platforms
The system SHALL provide the same core behavior on the desktop platforms Windows, macOS, and Linux.

#### Scenario: Using the app on any supported platform
- **WHEN** the application runs on Windows, macOS, or Linux
- **THEN** launching, project list, navigation, and totals behave identically on all platforms

### Requirement: Modern, friendly appearance
The system SHALL render the application in a modern, friendly, native desktop style provided by Qt (PySide6): native menu bar, toolbar, buttons, tables, input fields, and dialogs on every screen, without custom-drawn chrome.

#### Scenario: Inspecting the chrome of any screen
- **WHEN** any screen of the application is displayed
- **THEN** the screen uses the native platform style (native menu bar, toolbar, buttons, tables, dialogs)

### Requirement: Menu bar with dropdown menus
The system SHALL show a native menu bar (QMenuBar) at the top of the main
window with the menus File, CBS, and Help. Each menu opens as a dropdown
list of actions: File offers New project, Preferences…, and Quit; CBS
offers CBS templates; Help offers About, License…, and Project on GitHub.
New project opens the project detail panel below the overview table in
new-project mode; Preferences… opens the Preferences dialog; CBS templates
opens or focuses the CBS overview tab; License… shows the license notice;
Project on GitHub opens the project page in the system browser.

#### Scenario: Opening a menu
- **WHEN** the user activates a menu in the menu bar (e.g. CBS)
- **THEN** a dropdown with that menu's actions is shown

#### Scenario: Menu actions navigate
- **WHEN** the user picks "CBS templates" in the CBS menu, "New project" in the File menu, or "Preferences…" in the File menu
- **THEN** the CBS overview tab is opened or focused, the project detail panel is shown below the overview table, or the Preferences dialog is shown

#### Scenario: Quit and About
- **WHEN** the user picks Quit in the File menu
- **THEN** the application closes
- **WHEN** the user picks About in the Help menu
- **THEN** a dialog is shown with the application name, version, description, and the author line "Author: Bernd Kalbfuss (Langweiler) <kalbfuss@gmx.net>"

#### Scenario: License and project page in the Help menu
- **WHEN** the user picks License… in the Help menu
- **THEN** a dialog names the license (GNU General Public License v3.0 only, GPL-3.0-only) and points to the full license text
- **WHEN** the user picks Project on GitHub in the Help menu
- **THEN** https://github.com/kalbfuss/pinke is opened in the system web browser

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

### Requirement: Permanent project overview tab
The system SHALL present the project overview as a tab that is always present and cannot be closed.

#### Scenario: Attempting to close the overview tab
- **WHEN** the user tries to close the project overview tab
- **THEN** the tab remains open and the overview stays available

### Requirement: One tab per open project or template
The system SHALL open each project and each CBS template in its own tab and SHALL focus the existing tab instead of opening a duplicate when the same project or template is opened again.

#### Scenario: Reopening an already open project
- **WHEN** the user opens a project whose tab is already open
- **THEN** the existing tab is focused and no second tab for that project is opened

#### Scenario: Opening two different projects
- **WHEN** the user opens two different projects
- **THEN** two separate project tabs exist, each showing its own project

### Requirement: Tables use the full available width
The system SHALL let the user adjust column widths by dragging header
boundaries and SHALL persist them per table across restarts. Every column
SHALL have a content-derived minimum width that layout never undershoots;
when space runs out, columns overflow past the window edge (horizontal
scrollbar) instead. The last column absorbs remaining space so tables fill
the view width — the project overview and the line-item table are exempt
and always content-fit their columns (each at its content plus the spacing
allowance, every column width user-adjustable and persisted; see
project-management and line-item-estimation).

#### Scenario: Resizing the window
- **WHEN** the user widens or narrows the main window
- **THEN** a stretching table (e.g. the CBS template list) still fills the available width, while the project overview and the line-item table stay content-fitted

#### Scenario: First run without saved widths
- **WHEN** no column widths have been saved for a stretching table
- **THEN** its columns stretch to fill the available width, each at least at its content minimum

#### Scenario: Dragging a column boundary
- **WHEN** the user drags a column boundary in the table header
- **THEN** the column left of the boundary takes the dragged width, never below its content minimum

#### Scenario: Widening past the minimum
- **WHEN** the user widens a column so far that the last column would shrink below its content minimum
- **THEN** the columns overflow past the window edge and a horizontal scrollbar appears instead of undershooting the minimum

#### Scenario: Narrowing past the minimum
- **WHEN** the user drags a boundary left beyond the column's content minimum
- **THEN** the column stops at its content minimum

#### Scenario: Adjusted widths persist across restarts
- **WHEN** the user adjusts column widths, quits, and relaunches the application
- **THEN** the table shows the adjusted widths again

### Requirement: Column width provides the spacing between columns
Every table and tree SHALL size each column from its content plus a fixed
spacing allowance, so the content is fully visible and keeps sufficient
distance to the neighboring columns; no stylesheet cell padding SHALL be
used for this. Columns SHALL never become narrower than their content, and
the user SHALL still be able to adjust column widths by dragging header
boundaries.

#### Scenario: Content fully visible with spacing to neighbors
- **WHEN** a column's width is derived from its content
- **THEN** the width is the content plus the spacing allowance, so the content is fully shown and neighboring column contents keep sufficient distance

#### Scenario: Never narrower than the content
- **WHEN** the user drags a column boundary below the content-based minimum
- **THEN** the column stops at the minimum (content plus allowance), never narrower than its content

#### Scenario: Resizing still works and persists
- **WHEN** the user drags a column boundary of a resizable table (e.g. the project overview) to a width above the minimum
- **THEN** the column takes the dragged width and the width is persisted across restarts, exactly as before

### Requirement: Align table columns by content type
The system SHALL left-align text columns and right-align numeric columns in every table, and SHALL align each column header the same way as its column's content. Numeric columns are Qty, Unit price, and Total in the line-item table and Total in the project overview; all other columns, including CBS code, are text columns.

#### Scenario: Text column left-aligned
- **WHEN** the line-item table of a project is displayed
- **THEN** the Description column's cells and header are left-aligned

#### Scenario: Numeric columns right-aligned
- **WHEN** the line-item table of a project is displayed
- **THEN** the Qty, Unit price, and Total columns' cells and headers are right-aligned

#### Scenario: Overview Total column right-aligned
- **WHEN** the project overview is displayed
- **THEN** the Total column's cells and header are right-aligned while the Project and CBS columns stay left-aligned

### Requirement: Sort tables by clicking a column header
The system SHALL sort the project overview, line-item, and CBS template tables by the clicked column's content: the first click on a column header sorts ascending, clicking the same header again sorts descending, and the active sort column and direction SHALL be shown by an arrow in the header. Numeric columns SHALL compare by numeric value and text columns lexicographically. The CBS entry table SHALL NOT be sortable and SHALL remain in tree order.

#### Scenario: First click sorts ascending
- **WHEN** the user clicks the "Total" column header of the project overview
- **THEN** the rows are sorted by total ascending and the header shows an ascending sort arrow

#### Scenario: Second click sorts descending
- **WHEN** the user clicks the same column header again
- **THEN** the rows are sorted by that column descending and the header shows a descending sort arrow

#### Scenario: Clicking another column switches the sort
- **WHEN** the user clicks a different column header
- **THEN** the table is sorted by that column ascending

#### Scenario: Numeric columns compare by value
- **WHEN** the user sorts the line-item table by Qty and the items have quantities 2 and 10
- **THEN** the item with quantity 2 appears before the item with quantity 10

#### Scenario: Sort survives a data refresh
- **WHEN** the user has sorted a table and the table's data changes (e.g. a line item is added)
- **THEN** the table remains sorted by the active column and direction

#### Scenario: CBS entry table is not sortable
- **WHEN** the user clicks a column header of the CBS entry table
- **THEN** the entry order does not change and the tree order is preserved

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

### Requirement: Edit menu with the usual entries
The system SHALL show an Edit menu between File and CBS listing Undo, Redo, a separator, then Cut, Copy, Paste, Duplicate, and Delete. The clipboard/delete entries SHALL be the active tab's own toolbar actions when the tab provides them (so the menu shows their shortcuts) and disabled otherwise. The toolbar and the Edit menu SHALL share the same QAction objects for those entries, so every action appears with one consistent text, icon, and shortcut.

#### Scenario: Edit menu shows the clipboard entries for the CBS editor
- **WHEN** a CBS editor tab is active
- **THEN** the Edit menu shows Undo, Redo, Cut, Copy, Paste, Duplicate, Delete, and the clipboard entries are the same actions as in the CBS editor toolbar

#### Scenario: Edit menu disables entries the active tab does not provide
- **WHEN** a project detail tab is active (it has no copy/cut/paste/duplicate)
- **THEN** the Edit menu still lists Cut, Copy, Paste, and Duplicate, disabled

### Requirement: Windows-typical keyboard shortcuts
The system SHALL assign the Windows-typical keyboard shortcuts to the menu and toolbar actions: New project Ctrl+N, Preferences… Ctrl+,, Quit Ctrl+Q, About F1, Undo Ctrl+Z, Redo Ctrl+Y (and Ctrl+Shift+Z), Cut Ctrl+X, Copy Ctrl+C, Paste Ctrl+V, Duplicate Ctrl+D, Delete Del, Rename F2, Open Ctrl+O, New (template) Ctrl+Shift+N, and Up/Down/In/Out Alt+Up/Alt+Down/Alt+Right/Alt+Left. Each shortcut SHALL be owned by exactly one action (no ambiguous shortcuts), and the shortcuts SHALL be shown in the menus.

#### Scenario: File menu shortcuts
- **WHEN** the menu bar is shown
- **THEN** File lists New project with Ctrl+N, Preferences… with Ctrl+,, and Quit with Ctrl+Q, and Help lists About with F1

#### Scenario: Edit menu shortcuts
- **WHEN** a tab with clipboard actions is active
- **THEN** the Edit menu lists Cut Ctrl+X, Copy Ctrl+C, Paste Ctrl+V, Duplicate Ctrl+D, Delete Del, and Undo Ctrl+Z / Redo Ctrl+Y

#### Scenario: Triggering a menu entry runs the toolbar action
- **WHEN** the user activates an entry of the Actions or Edit menu
- **THEN** the same handler runs as when the corresponding toolbar button is clicked

### Requirement: Integrate export and import commands in application menus
Beyond the existing menu actions, the system SHALL add Export project… and Import project… to the File menu and Export CBS template… and Import CBS template… to the CBS menu. Export commands SHALL act on the selected or open object, and project export SHALL ask whether to include the assigned CBS template. Import commands SHALL open a native file dialog for `.pinke` archives.

#### Scenario: Keeping existing menu actions
- **WHEN** the user opens the File, CBS, or Help menu after the change
- **THEN** all previous actions remain available alongside the new export and import commands

#### Scenario: Exporting from the menus
- **WHEN** the user picks Export project… with a selected or open project, or Export CBS template… with a selected or open template
- **THEN** a native save dialog for a `.pinke` archive is shown for that object, followed by the template-inclusion question for project export

#### Scenario: Importing from the menus
- **WHEN** the user picks Import project… in the File menu or Import CBS template… in the CBS menu
- **THEN** a native open dialog filtered to `.pinke` archives is shown and the selected package enters the corresponding validated import flow

#### Scenario: Exporting without a selection
- **WHEN** the user invokes an export command without a selected or open object of the requested kind
- **THEN** no file dialog or archive is created and a localized selection error is shown

### Requirement: Open Pinke containers from the Linux desktop
On Linux, the application integration SHALL register `application/vnd.pinke.export` for the Pinke magic and `*.pinke`, provide a desktop entry that invokes `pinke --import PATH`, and allow the user to make Pinke the default handler for this MIME type. Associations for `application/zip` and other file types SHALL remain unchanged.

#### Scenario: Resolving the container MIME type
- **WHEN** the desktop MIME database includes the Pinke integration and inspects a file with the Pinke header
- **THEN** the file is recognized as `application/vnd.pinke.export` rather than generic `application/zip`

#### Scenario: Opening a container with Pinke
- **WHEN** the user opens a `.pinke` file with Pinke as the default handler
- **THEN** the desktop entry invokes `pinke --import PATH` with the exact file path and the validated import flow starts

#### Scenario: Preserving other ZIP associations
- **WHEN** the user opens an ordinary `.zip` file after installing the Pinke integration
- **THEN** its existing application association remains unchanged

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
