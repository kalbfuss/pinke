# Design

One-line change in the shared factory `make_error_label` (`uistyle.py`): the
`QLabel` gets `setWordWrap(True)`. All error labels in the app (editor panels,
overview/CBS screens, dialogs) are built by this factory, so they all wrap.
qt-ui-design skill: text expansion must not be truncated (WCAG "understandable"
+ localisation text-expansion rule); contrast and target-size sections are
unchanged and still satisfied by the existing token. Non-applicable sections
for this one-line fix: layout structure, motion, typography scale, keyboard
navigation (no new interactive element).
