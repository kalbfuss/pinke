# Proposal

## Why

The office building example project ("Bürogebäude") ships a line item
"Beleuchtungsanlage Auditorium" whose CBS code `233` is not a lowest-level
entry in the SIA BKP template (it has the children `233.0` and `233.1`).
The project detail tree therefore marks the row with the legacy warning icon
("CBS code is not a lowest-level entry"), which reads as a data error in a
shipped example.

## What Changes

- Recode the item from `233` to the leaf entry `233.0` "Lieferung" in
  `examples/projects/office-building.pinke`, consistent with the example's
  convention of coding complete technical systems to the supply/apparatus
  leaf (e.g. "Heizungsanlagen, Apparate" → `242.0` "Apparate"); the alternative
  `233.1` "Montage" was considered and rejected by the user.
- Extend the examples-import test so that every example line item's CBS code
  must resolve to an existing lowest-level entry of the referenced template
  (regression guard against legacy warnings in shipped examples).
- Add a scenario to the `cbs-template-management` spec documenting that
  invariant.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `cbs-template-management`: the requirement "Import the bundled examples on
  first start" gains a scenario stating that every example line item
  references a lowest-level CBS entry.

## Impact

- `examples/projects/office-building.pinke` (one field in one line item)
- `tests/test_storage_portability.py` (one added assertion block)
- `openspec/specs/cbs-template-management/spec.md` (one added scenario)
- No application code changes; cost summary values are unaffected because
  `233`, `233.0`, and `233.1` all sit under top-level `2` with type `direct`.
