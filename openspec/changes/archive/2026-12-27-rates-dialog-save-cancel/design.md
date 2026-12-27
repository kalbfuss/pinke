# Design

## Context

`ExchangeRatesDialog` (dialogs.py) currently saves every cell edit
immediately via `set_exchange_rate` and has only a Close button; its size
is the plain layout hint. The `LineItemEditorPanel` (panels.py) has fields
CBS code, Details, Qty, Unit price, Currency but no computed totals.
`MainWindow.refresh_project_tabs()` already refreshes open project detail
screens after rate changes.

## Goals / Non-Goals

**Goals:** Save/Cancel buttons on the rates dialog with Cancel discarding
all edits; the dialog sized so the whole table fits without scrolling; two
read-only total fields in the line-item panel that update on Qty/Unit
price/currency edits and on exchange-rate changes.

**Non-Goals:** per-cell autosave (replaced by staged edits), changing the
conversion rules, editable total fields.

## Decisions

1. **Staged edits + Save/Cancel.** The dialog no longer writes to storage on
   `itemChanged`; edits live in the table cells. `accept()` (wired to the
   Save button) parses and validates every row, applies each via
   `set_exchange_rate`, emits `rates_changed` once, and closes; on a
   `ValidationError` it shows the error and stays open (the same pattern as
   `CurrencyDialog.accept`). Cancel (button box `rejected`) closes without
   any storage call, so all edits are discarded.
2. **Sizing.** After building the table, `resizeColumnsToContents()` and a
   `resize()` to at least `sizeHint()` and at least the table's full header
   length plus header/margins, with a minimum height — the test criterion is
   that the horizontal header length fits the viewport (no horizontal
   scrollbar).
3. **Panel totals.** `LineItemEditorPanel` gains two read-only `QLineEdit`s
   ("Total in local currency", "Total"). `update_totals()` parses Qty/Unit
   price (empty/invalid → fields cleared), computes `quantity x unit price`,
   formats it with the picked currency, and converts it for the "Total" field
   via a new pure storage helper `Storage.convert_amount(project_id, code,
   amount)` (rate 1 for the primary currency, else the stored buy/sell row,
   sign-dependent per `convert_to_default`). Wired to the Qty/Unit price
   `textChanged` and currency combo signals; `ProjectDetailScreen.refresh()`
   calls `panel.update_totals()` so rate changes (via
   `refresh_project_tabs`) update an open panel.

## qt-ui-design considerations

Applied (desktop, pointer + keyboard): Save is the default button, Cancel
and Esc close without saving; invalid input is reported in the dialog's error
label (no modal-on-modal); the read-only total fields are focusable for
copying but reject input; the dialog accommodates 30–40 % translation
expansion via word-wrapped info label and content-based sizing. Not
applicable: motion, color tokens, embedded sections, RTL flipping, AI-UX.

## Risks / Trade-offs

- Undo granularity changes from one step per cell to one step per Save
  (all rows of one Save are separate recorded calls, so undo still reverts
  row by row — acceptable).
- `update_totals()` recomputes from the raw input texts, so half-typed
  numbers show nothing until they parse — intentional.
