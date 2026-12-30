# Design

## Context

See proposal.md. The example container is a ZIP payload behind an 18-byte
header, read and written with the app's own codec (`pinke.portability`
`read_container` / `write_container` with an `ExportPackageData` aggregate),
the same workflow the previous example fixes used. The project package
references the built-in SIA BKP template by UUID and does not embed it.
In the package, the affected line item is key 28 ("Beleuchtungsanlage
Auditorium", 1 pc x 95'000 CHF, allocated wholly to Ausführung/Auditorium)
with `cbs_code = "233"`.

## Goals / Non-Goals

**Goals:**
- The recoded item resolves to a lowest-level entry, removing the legacy
  warning in the project detail tree.
- All other package content (UUIDs, timestamps, keys, quantities, prices,
  allocations, phases, subprojects) stays byte-identical at the data level.
- Cost summary facts stay identical: `233`, `233.0`, and `233.1` are all
  `direct` entries under top-level `2`, so the item's summary row key
  `(direct, "2")` and every amount are unchanged.

**Non-Goals:**
- No application code changes, no container-format changes.
- No changes to the other two example projects or to the SIA BKP template.
- No change to quantities, prices, or allocations of the recoded item.

## Decisions

### Leaf code `233.0` "Lieferung"

Entry `233` "Leuchten und Lampen" has exactly two children: `233.0`
"Lieferung" and `233.1` "Montage". The user chose `233.0`. This matches the
example's own convention: complete technical systems are coded to the
supply/apparatus leaf ("Heizungsanlagen, Apparate" → `242.0` "Apparate",
"Lufttechnische Anlagen, Apparate" → `244.0`, "Kälteanlagen, Apparate" →
`246.0`), while `233.1` "Montage" is reserved for items that explicitly
name installation work ("Sanitärapparate, Montage" → `251.1`).

### One-off rewrite script instead of a committed generator

A throwaway script reads the container, replaces `cbs_code` on line item
key 28, and writes the container back with `write_container`. Alternatives
considered: (a) importing into a temporary `Storage`, updating the item via
the storage API, and re-exporting with `build_project_export` — rejected
because re-export renumbers file-local keys and rewrites timestamps,
producing a much larger data-level diff; (b) hand-editing the ZIP payload —
rejected as error-prone. The rewrite is verified by re-reading the written
container and comparing every field against the original except the one
changed code.

### Regression guard in the examples-import test

`test_install_examples_imports_into_examples_folders` gains the assertion
that every example line item's code resolves to an entry without children.
This is a data/behavior assertion on shipped example content, not a visual
test, and it fails exactly when an example would show a legacy warning.

## Risks / Trade-offs

- [ZIP bytes change wholesale on rewrite] → Mitigation: verify at the data
  level (re-read and field-by-field comparison), not by byte diff.
- [Future example edits could reintroduce a non-leaf code] → Mitigation:
  the new test assertion and the new spec scenario catch it on import.

## Migration Plan

None — the file is shipped example data, re-imported only into empty
databases; existing user databases are untouched.
