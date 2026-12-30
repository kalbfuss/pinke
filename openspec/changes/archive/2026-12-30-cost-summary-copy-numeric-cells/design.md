# Design

## Context

See proposal.md. `ProjectCostSummaryScreen.copy_table()` currently copies
the displayed cell texts (amounts include the currency symbol). The raw
amounts exist at row-build time in `_amounts()` (floats; `-` strings for
zero detail cells) but are not retained on the tree items.

## Goals / Non-Goals

- Goals: numeric amount cells with spreadsheet-interpretable format
  attributes; labels, phase headers, and `-` dashes unchanged; no new
  strings, no storage changes.
- Non-Goals: no change to the on-screen rendering, the TSV structure, or
  the copy action wiring; dash cells stay `-` text (the user declined the
  empty-cell variant).

## Decisions

### Retaining raw amounts

`_add_row` stores each float amount on its item under a dedicated item
data role (`AMOUNT_ROLE = UserRole + 1`), so `_copy_grid` can emit
either the raw float (amount cell) or the displayed text (label/dash
cell) per column.

### Cell text

Amount cell text (HTML and TSV) is the value at full precision with the
active decimal separator (custom override if set, else the language
locale's), no grouping, no currency symbol — e.g. `1234,5` in German,
`1234.5` in English. Rationale: spreadsheet number recognition on text
paste is locale-based, so a locale-matching separator parses as a number
in the target application, and omitting grouping avoids separator
ambiguity. Full precision (shortest round-trip representation, integral
values without `.0`) keeps the transferred value exact instead of
rounded to the display decimals.

### Format attributes (HTML only)

Every amount cell carries, mirroring the dialect both applications write
in their own HTML exports (verified against real Calc/Excel export
samples such as `SDVAL="1" SDNUM="1031;"` and `SDNUM="1033;0;@"`):

- `sdval="<invariant>"` — the value as a locale-independent decimal
  string (dot separator, no grouping); LibreOffice Calc reads this as
  the cell value regardless of locale.
- `sdnum="<ms-locale-id>;0;<format-code>"` — locale id (de 1031,
  en 1033) plus the number format code, matching the observed
  three-field form (`1033;0;@`).
- `style='mso-number-format:"<format-code>"'` — Excel's CSS dialect;
  quotes inside the code are backslash-escaped like Excel's own output,
  and the HTML attribute uses single quotes to keep the markup readable.
- `x:num="<invariant>"` — Excel's raw-clipboard value attribute; the
  `xmlns:x` namespace is declared on the `<table>` element.

The format code mirrors the app's amount format: `#,##0` (grouping on)
or `0`, plus `.` + zeros for the active decimals, wrapped with the
currency token as a quoted literal (`"SFr. "#,##0` prefix,
`#,##0" SFr."` suffix) so the pasted cell displays the currency while
the value stays numeric. When the project has no currency, the code is
the plain number pattern.

### Uncertainties (honest)

- The middle `sdnum` field is emitted as `0`, matching every observed
  real-world sample that carries a format code; its exact semantics are
  not publicly documented. If a target application ignores it, `sdval`
  still delivers the numeric value — graceful degradation.
- Excel parses HTML cell text locale-dependently; with matching
  app/spreadsheet locales the symbol-free locale text parses as a
  number, and `sdval`/`x:num`/`mso-number-format` cover the
  locale-independent path. This cannot be verified in this environment
  (no Excel/Calc available) — the user should verify one paste in their
  target application.

### Alternatives considered

- SpreadsheetML (typed XML) on the clipboard — Excel-native, but
  LibreOffice clipboard support is uncertain; HTML with the numeric
  attributes covers both applications with one format.
- Raw XLSX/ODS bytes on the clipboard — neither application reliably
  accepts foreign binary formats on paste.
- Copying display-rounded numbers — rejected; full precision preserves
  the exact values for further computation.

## Risks / Trade-offs

- [Attribute dialect drift between application versions] → Mitigation:
  multiple redundant attributes (sdval + x:num + mso-number-format);
  text fallback remains locale-formatted numbers.
- [Float representation noise in sums] → Mitigation: shortest
  round-trip representation transfers the exact stored value; display
  formatting in the target application rounds per the format code.

## Migration Plan

Not applicable (clipboard format only).

## Open Questions

None.
