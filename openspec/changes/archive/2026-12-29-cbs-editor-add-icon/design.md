# Design

One-line change in `MainWindow._toolbar_actions` (`app.py`): the CBS entry
editor's `add` ActionSpec takes `make_page_with_plus_icon()` (already used
for Add project, Add item, and Add template) instead of the
`QStyle.SP_FileDialogNewFolder` standard pixmap. The drawn icon is
theme-independent, so it matches on every platform and in light/dark
themes.

qt-ui-design skill: icons must be recognizable and consistent for the same
semantic action ("create"); a drawn, theme-independent glyph satisfies this
better than a style pixmap that varies by platform theme. Non-applicable
sections for this one-icon swap: typography scale, color tokens, target sizes
(the toolbar target is unchanged), keyboard navigation, text expansion.
