# Design

## Currency model and formatting (models.py, validation.py)

- `Currency` dataclass: `code` (3 uppercase letters), `symbol` (optional
  free text, default ""), `symbol_position` ("prefix" or "suffix",
  constants `PREFIX`/`SUFFIX`), `id`.
- `format_amount(value, currency=None)` keeps its current plain formatting
  when no currency is passed (input fields keep plain numbers for editing)
  and appends/prepends the currency token when one is passed:
  - symbol + prefix: "$1000.00" (no space, common convention),
  - symbol + suffix: "1000.00 €" (space),
  - no symbol (code fallback), either position: "1000.00 CHF" /
    "CHF 1000.00" (space, codes read better separated).
- Validation shared by UI and storage (validation.py): code must be exactly
  3 uppercase letters A–Z; symbol position must be "prefix" or "suffix";
  the symbol is optional free text (stripped).

## Storage (storage.py)

- New `CurrencyRow` table (`__versioned__` like the other rows): surrogate
  integer `id` primary key (the snapshot/restore machinery keys rows by
  `id`), unique `code`, `symbol` (default ""), `symbol_position`
  (default "suffix").
- `ProjectRow.currency_code`: nullable `String(3)` column without a database
  foreign key; referential integrity is enforced in the storage methods
  (consistent with the existing parent checks), which keeps the additive
  column migration simple. `Project` gains `currency_code: str | None`.
- Seeding: on startup, an empty currencies table is filled with CHF ("", 
  suffix), EUR ("€", suffix), USD ("$", prefix). Backfill: projects with a
  NULL currency_code get the default currency (CHF when present, else the
  first currency by code, else NULL).
- `create_project(..., currency_code=None)`: None means the default
  currency; the code must exist. `update_project(..., currency_code=None)`:
  None means "leave unchanged" so existing callers keep their semantics;
  the panel always passes an explicit code. `_clone_project` carries the
  currency_code over (copy/duplicate keep the primary currency).
- Currency CRUD: `list_currencies` (by code), `get_currency`,
  `create_currency` (rejects duplicate/malformed codes),
  `update_currency` (symbol and position; the code is immutable — changing
  it means delete + re-add), `delete_currency` (rejects when any project
  uses the code). All validate through validation.py and raise
  ValidationError with translatable messages.
- Snapshot/restore: `CurrencyRow` joins the snapshot table list and all
  three restore loops — deletes after ProjectRow (projects reference
  currencies), inserts before ProjectRow, updates anywhere. Undo recording:
  `create_currency`/`update_currency`/`delete_currency` join
  `UndoableStorage.MUTATING_METHODS`; project currency changes ride on the
  already-registered `create_project`/`update_project`.

## UI (dialogs.py, app.py)

- `CurrencyDialog`: modal add/edit dialog with code input (read-only in edit
  mode), optional symbol input, position combo ("Before the amount" /
  "After the amount"), error label, OK/Cancel. Validation on accept.
- `PreferencesDialog` becomes tabbed: "General" keeps language and undo
  steps (QSettings, applied on OK as today); "Currencies" embeds a table
  (Code, Symbol, Position) with Add/Edit/Delete buttons operating directly
  on the storage passed to the constructor — currency edits are data changes
  and therefore immediately effective and undoable, unlike the QSettings
  preferences. Delete asks for confirmation and shows storage validation
  errors (e.g. currency in use) in an error label. The dialog constructor
  gains a `storage` parameter; `_open_preferences` passes the recording
  facade.
- `ProjectEditorPanel` gains a currency combo (label "Currency") filled from
  `storage.list_currencies()` (display "CODE" or "CODE (symbol)", userData =
  code); `show_new` selects the default currency, `show_project` the
  project's, `field_values()` returns `currency_code`.
- Formatting call sites switch from plain `format_amount` to
  `format_amount(value, currency)` with the project's currency
  (`storage.get_currency(project.currency_code)`):
  - overview tree Total column (`_project_cells`),
  - project detail screen: unit price, line total, total label.
  - The line-item dialog's price input keeps plain `format_amount`
    (editing needs a plain number).

## i18n

New msgids (Currency, Currencies, Symbol, Symbol position, Before the
amount, After the amount, Add currency, Edit currency, Delete currency,
validation messages) go through `tr()` with literal strings so
`pybabel extract` finds them; the pybabel cycle per AGENTS.md
(extract → update → fill German msgstrs → compile both domains) follows.
No variable-looked-up msgids are introduced, so
`_declare_variable_msgids()` needs no new entries.

## Testing

- models: format_amount with each currency shape (prefix symbol, suffix
  symbol, code fallback, no currency).
- validation: code/position rules.
- storage: seeding, backfill of existing projects, CRUD incl. duplicate and
  in-use deletion rejection, project create/update/copy currency handling,
  migration of a pre-currency database, snapshot/restore roundtrip.
- undo: currency mutations recorded.
- app/dialogs: preferences currency tab (add/edit/delete through the UI),
  project panel currency picker, overview and detail-screen amounts rendered
  with the project's currency; existing amount assertions updated to the
  default "<amount> CHF" format.
