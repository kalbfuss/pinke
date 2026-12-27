# Design

## Audit findings (qt-ui-design skill, desktop Qt Widgets target)

Context check (skill section 0): target is a resizable desktop app
(Windows/macOS/Linux, PySide6 Widgets, native style per the app-shell spec),
rectangle screens, desk viewing distance (~60 cm), locales English/German
(LTR only), input keyboard + mouse. No intake questions were needed; the
project state answered all seven items.

| Finding | Severity | Skill reference | Fix |
|---|---|---|---|
| Error text uses raw `color: red` (~4.0:1 on light backgrounds, below 4.5:1), helper duplicated in app.py and dialogs.py, no dark-background variant | Critical (WCAG 1.4.3) | §1.4, §2 | Semantic error token chosen by background luminance; one shared `make_error_label` in `uistyle.py` |
| No typographic hierarchy; screen titles use the default font | Warning | §1.2 | Type roles derived from the system font; title role on the four screen titles |
| `format_amount` hardcodes the dot decimal separator | Warning | §1.5 | `QLocale` per active language; `parse_number` accepts comma |
| Panel close symbol is created last (tab order) though visually first; target size not guaranteed ≥ 24×24 px | Warning (WCAG 2.4.3, 2.5.8) | §1.3, §2 | Create it first; `setMinimumSize(24, 24)` |
| Fixed-width panel labels cannot wrap for 30–40% longer translations | Warning | §1.5 | `wordWrap` on the panel's form labels |

Not applicable (recorded per the skill's audit rules): QML-specific
guidance (TypeScale singleton, LayoutMirroring — this is a Widgets app;
RTL mirroring becomes relevant only if an RTL catalog is added), the
embedded/MCU section, the AI-UX section, and motion/reduced-motion (the app
has no animations).

## Decisions

### `src/pinke/uistyle.py` — the skill's guidelines as code

- **Type roles.** Base is `QApplication.font().pointSizeF()` (falls back to
  9 pt when the font is pixel-defined), so OS font scaling is respected
  instead of hardcoded pixels. Ratio: minor third (1.2), the skill's
  recommendation for general desktop apps. Title role = ms(2) (base × 1.44)
  at Medium weight (never Bold in body text). Screens use at most two sizes
  (title + body), within the skill's three-to-four limit. Applied to the
  four screen title labels at construction; retranslation only changes
  texts, not fonts.
- **Semantic error color.** Role-based tokens, not raw names:
  `ERROR_ON_LIGHT = #B00020` (≈7.3:1 on white, ≈6.4:1 on the default light
  gray) and `ERROR_ON_DARK = #FF8A80` (≈6:1 on #2B2B2B). `error_color(widget)`
  picks by the window background's luminance (Rec. 601 weights, threshold
  0.5). The color is applied once at label construction; the app has no
  runtime theme switching (noted as a future consideration if one is added).
- **One shared `make_error_label`** replaces the duplicated helpers in
  app.py and dialogs.py; the error text itself remains the non-color cue
  (color is never the sole carrier).

### Locale-aware amounts

- `i18n.amount_locale()` maps the active language to a `QLocale` (English/
  German; C locale as fallback) — the i18n module owns language knowledge.
- `models.format_amount` uses that locale with `OmitGroupSeparator`, so only
  the decimal separator localizes (dot ↔ comma) and existing displays keep
  their shape. `models` gains a QtCore import for this formatting function;
  the pure calculations stay untouched.
- `validation.parse_number` tries `float(text)` first and falls back to
  `float(text.replace(",", "."))`, so German-prefilled fields round-trip and
  users may type either separator. Assumption: no group separators in input
  (display omits them too).

### Panel interaction fixes

- The close `QToolButton` is created before the form fields so the default
  tab order (creation order) matches the visual order, and gets
  `setMinimumSize(24, 24)` per WCAG 2.5.8.
- The panel's six form labels get `wordWrap(True)` so longer translations
  wrap inside the fixed 320 px panel instead of clipping.

### Standing rule

AGENTS.md gains: the `qt-ui-design` skill must be loaded and considered for
every GUI adjustment (design or audit), with non-applicable sections
recorded in the change's design doc; `uistyle.py` is listed in the layout
section as the home of type roles and color tokens.

## Consequences

- Error label color changes from pure red to the token color; no test
  asserts the old color.
- Amounts render with a comma in German UI; English-test expectations are
  unchanged (conftest pins English). New tests cover the German format, the
  comma parsing round-trip, the error token, the title role, and the close
  button's minimum size.
