# Tasks

## 1. Style foundation

- [x] 1.1 New `src/pinke/uistyle.py`: type roles derived from the system font (minor-third scale, title role = ms(2) at Medium weight) and the semantic error color token (luminance-aware light/dark) behind one shared `make_error_label`.
- [x] 1.2 `src/pinke/app.py` and `src/pinke/dialogs.py`: replace both local error-label helpers with `uistyle.make_error_label`; apply the title role to the four screen title labels.

## 2. Locale-aware amounts

- [x] 2.1 `src/pinke/i18n.py`: `LANGUAGE_LOCALES` mapping and `amount_locale()` for the active language.
- [x] 2.2 `src/pinke/models.py`: `format_amount` via `amount_locale()` with `OmitGroupSeparator`.
- [x] 2.3 `src/pinke/validation.py`: `parse_number` accepts the comma decimal separator as fallback.

## 3. Panel interaction fixes

- [x] 3.1 `ProjectEditorPanel`: create the close button before the form fields (tab order), `setMinimumSize(24, 24)`, `wordWrap(True)` on the form labels.

## 4. Standing rule

- [x] 4.1 `AGENTS.md`: list `uistyle.py` in the layout section and add the rule that the `qt-ui-design` skill must be considered for every GUI adjustment.

## 5. Tests

- [x] 5.1 New `tests/test_uistyle.py`: error token color, title role larger than body.
- [x] 5.2 `tests/test_models.py`: German amount format; `tests/test_validation.py`: comma parsing; `tests/test_app.py`: close button minimum size.
- [x] 5.3 Targeted tests, then exactly one full suite run (`env -u LD_LIBRARY_PATH .venv/bin/python -m pytest -q`).

## 6. Workflow

- [x] 6.1 Validate (`openspec validate --strict qt-ui-design-compliance`), archive (ADDED-only deltas: try `openspec archive -y` first), and make exactly one git commit at the end referencing the change name.
