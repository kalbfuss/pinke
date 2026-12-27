# Proposal

## Why

A line item's free-text property is called "Description" in the data model
(`LineItem.description`, DB column `description`, shown in the items tree's
Description column), but the detail panel still labels its field "Details"
(`details_label` / `details_input`, msgid "Details"). The naming should be
consistent: the property is "Description" everywhere.

## What Changes

- **Detail panel:** the field is renamed to "Description" — widgets
  `description_label` / `description_input`, label text `tr("Description")`
  (existing msgid, German "Beschreibung"). The old "Details" msgid becomes
  obsolete and is dropped from the catalogs.
- **Data model:** `LineItem.description` keeps its name (already correct); a
  class docstring documents it as the property shown in the Description
  column.
- Panel focus call in `project_detail.py` follows the rename.

## Capabilities

### New Capabilities
(none)

### Modified Capabilities
- `line-item-estimation`: "Add a line item with valid values" and "Edit line
  items in a detail panel" — the property is called "Description" (not
  "Details").

## Impact

- `src/pinke/panels.py`, `src/pinke/project_detail.py`, `src/pinke/models.py`.
- `src/pinke/locale/`: "Details" msgid removed (obsolete), pot/po/mo
  refreshed.
- `tests/test_project_detail.py`, `tests/test_exchange_rates.py`,
  `tests/test_storage.py` (comment): renamed usages.
- Spec `line-item-estimation` updated.
