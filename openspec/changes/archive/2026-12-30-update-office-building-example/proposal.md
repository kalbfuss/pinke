# Proposal

## Why

The bundled example project `office-building-with-canteen.pinke` is a flat
list of 17 line items without phases, subprojects, or allocations, so it cannot
demonstrate the phase/subproject cost breakdown the app supports. It should
showcase a realistic structure: planning phase with (mostly) indirect costs,
execution phase with direct construction costs plus execution-phase indirect
costs, and four subprojects including a new auditorium.

## What Changes

- Rename `examples/projects/office-building-with-canteen.pinke` to
  `examples/projects/office-building.pinke` and rename the project inside the
  container from "Bürogebäude mit Kantine" to "Bürogebäude" (description
  extended to mention the auditorium).
- Add two phases to the example project: "Planung" and "Ausführung".
- Add four subprojects: "Grundausbau", "Büros", "Kantine", "Auditorium".
- Allocate every line item's quantity across phase/subproject combinations
  (allocation quantities sum to the item quantity):
  - Phase "Planung" carries only indirect costs (BKP type `indirect`):
    planning shares of the fees (Architekt, Bauingenieur,
    Landschaftsarchitekt, Akustiker) plus permits/fees (511).
  - Phase "Ausführung" carries the direct construction costs plus
    execution-phase indirect costs researched from the bundled SIA BKP
    (site setup 133/136, construction-period insurances 531, construction
    loan interest 542, material testing 521.1, client project management
    558, execution share of the architect/engineer fees) and the reserves
    (583).
  - Direct costs are attributed to the subproject they physically belong
    to; shared building services are split across the served subprojects by
    allocation keys; indirect costs and reserves are project-level and get
    a phase only (no subproject).
- Add new line items: execution-phase indirect costs (133, 136, 531, 542,
  521.1, 558), a planning-phase permit item (511), an acoustic planner fee
  (297.4), and four auditorium items (282.5, 283.3, 233, 909).
- Update the two tests that assert the example project names, and extend
  the examples-import test with assertions on the new structure.

## Capabilities

### New Capabilities

- None.

### Modified Capabilities

- `cbs-template-management`: the "Import the bundled examples on first
  start" requirement names the shipped example projects; the office
  building example is renamed and gains phases, subprojects, and
  allocations, so the requirement text is updated.

## Impact

- `examples/projects/office-building-with-canteen.pinke` →
  `examples/projects/office-building.pinke` (data container, rewritten with
  the app's own portability codec).
- `tests/test_storage_portability.py` and
  `tests/test_main_window_portability.py` (asserted example project names).
- `openspec/specs/cbs-template-management/spec.md` (example project names in
  the first-start import requirement).
- No application code changes; the container format and import logic
  already support phases, subprojects, and allocations.
