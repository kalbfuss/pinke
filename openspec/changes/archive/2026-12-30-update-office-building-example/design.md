# Design

## Context

See proposal.md. The example container is a ZIP payload behind an 18-byte
header, written with the app's own codec (`pinke.portability.write_container`
with an `ExportPackageData` aggregate). The import
(`pinke.storage_portability`) creates phases, subprojects, line items, and
allocation rows directly from the file; the model invariant is that a line
item's quantity equals the sum of its allocation quantities. All amounts are
CHF (the project currency), so `totalDefault` equals quantity x unit price.

## Goals / Non-Goals

- Goals: a realistic, internally consistent example that demonstrates phase
  and subproject cost breakdown, with the planning phase carrying only
  indirect costs (BKP entry type `indirect`).
- Non-Goals: no application code changes, no container-format changes, no
  changes to the other two example projects.

## Decisions

### Research: indirect costs in the execution phase

Grounded in the bundled SIA BKP template (`examples/cbs templates/SIA-BKP.pinke`),
which types every entry `direct`, `indirect`, or `reserves`, plus a web check
of the BKP structure. Indirect costs that accrue during execution
(Ausführung) rather than planning:

- BKP group 13 "Gemeinsame Baustelleneinrichtung" (type `indirect`): 133
  Büro Bauleitung, 136 Kosten für Energie, Wasser und dgl. (site power/water).
- BKP group 5 "Baunebenkosten" (type `indirect`): 531 Bauzeitversicherungen,
  542 Baukreditzinsen/Bankspesen, 521.1 Materialprüfungen, 558
  Projektleitung/Projektbegleitung.
- BKP group 29 "Honorare" (type `indirect`): the construction-supervision
  share of the architect/engineer fees falls in the execution phase.

Planning-phase indirect costs: the planning shares of 291/292/296, plus 511
Bewilligungen/Gebühren (permits) and 297.4 Akustiker (acoustic planner for
the auditorium).

### Allocation model

- Every line item gets allocation rows whose quantities sum to the item
  quantity; each (phase, subproject) pair is unique per item.
- Direct construction costs (BKP group 2) are allocated to phase
  "Ausführung" and to the subproject they physically belong to. Shared
  building services (electrical distribution, heating, ventilation,
  sanitary fixtures, interior plaster, joinery, floor coverings) are split
  across the served subprojects by allocation keys; for 1-pc lump sums the
  keys produce fractional quantities (e.g. 0.6/0.2/0.2), which the data
  model supports (allocation quantity is "the part of the item's
  quantity").
- Indirect costs and reserves are project-level (BKP main groups 0/1/5 are
  separate from group 2 "Gebäude"), so they get a phase only, no
  subproject. Reserves (583) are assigned to "Ausführung" as an
  execution-risk buffer.
- Alternatives considered: (a) `use_unit=false` direct-cost items carrying
  CHF amounts in allocations — rejected to keep the example consistent with
  the existing all-`use_unit=true` style; (b) leaving shared plants
  unassigned to any subproject — rejected because splitting them
  demonstrates the subproject breakdown the example exists to show.

### Structure

- Phases: "Planung" (position 0), "Ausführung" (position 1).
- Subprojects: "Grundausbau" (0), "Büros" (1), "Kantine" (2), "Auditorium" (3).
- Project renamed to "Bürogebäude"; description extended with the
  auditorium (200 seats, matching the new seating item). UUID, createdAt,
  template reference, sponsor, project manager, location, and currency stay
  unchanged.
- New line items (keys 18-29): 133 Büro Bauleitung (30'000), 136
  Energie/Wasser Baustelle (40'000), 531 Bauzeitversicherungen (55'000),
  542 Baukreditzinsen (70'000), 521.1 Materialprüfungen (18'000), 558
  Projektleitung (120'000, Ausführung), 511 Bewilligungen/Gebühren (25'000,
  Planung), 297.4 Akustiker (28'000, Planung), 282.5 Akustik-Wandverkleidung
  (400 m2 x 190), 283.3 Akustik-Deckenbekleidung (500 m2 x 120), 233
  Beleuchtungsanlage Auditorium (95'000), 909 Auditorium-Bestuhlung
  (200 pc x 450) — the last four allocated to Ausführung/Auditorium.
- Existing items keep keys 1-17, codes, quantities, and prices; only
  allocations are added. Architect fee split 0.8 Planung / 0.2 Ausführung
  (construction supervision); Bauingenieur and Landschaftsarchitekt wholly
  to Planung.

### File generation

A one-off script (not committed) reads the existing container with
`read_container`, applies the changes to the `ProjectData` aggregate, and
writes `examples/projects/office-building.pinke` with `write_container`;
the old file is deleted. Using the app's own codec guarantees a valid,
deterministic container.

## Risks / Trade-offs

- [Fractional pc quantities look unusual] → Mitigation: they are standard
  allocation-key shares; the item row still shows the full quantity, only
  the allocation rows carry the parts.
- [Example content drifts from spec prose] → Mitigation: the spec delta
  updates the requirement text and adds a scenario; the import test asserts
  the new structure.

## Migration Plan

Not applicable (bundled example data, imported only on first start with an
empty database). Existing user databases are untouched.

## Open Questions

None.
