# Design

## Context

See `proposal.md` for the motivation and scope. The current domain model, ORM row, and portable entry data have no type field. `BKP_SEED_ENTRIES` contains 917 `(code, title, parent_code)` tuples and is also consumed directly by tests and built-in import validation. Startup synchronization creates missing seed rows, refreshes their official titles and parents, and preserves user-added rows. The existing additive migration inspects both current and versioned tables. Portable entry objects currently use strict field-set validation at format version 1.

The implementation must preserve the repository's MVC separation, existing Qt Widgets design, fully documented code style, and dependency set.

## Goals / Non-Goals

**Goals:**

- Use one nullable internal value across the domain, persistence, copy/history, and portability layers.
- Make the built-in mapping deterministic, complete, and testable without rewriting the existing seed tuples.
- Add a small, keyboard-accessible selector to the existing entry editor.
- Keep old databases and old portable archives readable while rejecting invalid values before writes.

**Non-Goals:**

- No claim that the mapping is an official SIA BKP classification axis.
- No automatic type inheritance when users create or reparent entries, and no cost rollup or line-item calculation based on the type.
- No new tree column, screen, dialog, icon, dependency, or change to project/template identity.
- No replacement of the protected built-in-template import behavior with general seed replacement.

## Decisions

### Research basis and classification perspective

The sources use different costing perspectives, so they do not define one universal direct/indirect BKP mapping:

- [Bauprofessor: Direkte Kosten](https://www.bauprofessor.de/direkte-kosten/) describes costs directly allocable to an individual or partial service, including labor, material, equipment, and subcontractor services.
- [Bauprofessor: Indirekte Kosten](https://www.bauprofessor.de/indirekte-kosten/) describes costs allocated through a predetermined basis, especially site overhead and general business overhead.
- [ProjectManager: Hard Costs vs. Soft Costs](https://www.projectmanager.com/blog/hard-soft-costs-construction) distinguishes physical construction from supporting costs such as design, permits, financing, accounting, and insurance.
- [Procore: Indirect Costs in Construction](https://www.procore.com/library/indirect-costs-in-construction) similarly distinguishes onsite labor/materials from administrative and other supporting costs.
- [ETH map: Kostenplanung](https://map.arch.ethz.ch/artikel/30/kostenplanung) and [CRB: Baukostenplan BKP](https://www.crb.ch/de/normen-standards/baukostenplane/baukostenplan-bkp) provide BKP context, not a direct/indirect type for every entry.

This design therefore uses an explicit **owner/project-cost view**: physical creation is `direct`; supporting, administrative, financing, and fee costs are `indirect`; group 58 is `reserves` as requested. This is an application-specific proposal for review, not an official SIA classification.

### Built-in SIA BKP mapping

Top-level rows use these chapter defaults:

| Chapter | Type | Basis |
| --- | --- | --- |
| `0` Grundstück | `indirect` | Acquisition, studies, and financing unless a physical infrastructure exception applies |
| `1` Vorbereitungsarbeiten | `direct` | Physical preparation unless a supporting-group exception applies |
| `2` Gebäude | `direct` | Physical building construction |
| `3` Betriebseinrichtungen | `direct` | Physical operating facilities |
| `4` Umgebung | `direct` | Physical surroundings and external works |
| `5` Baunebenkosten | `indirect` | Supporting project costs, except reserves |
| `9` Ausstattung | `direct` | Physical furnishings and equipment, except fees |

Second-level groups and all their seed descendants use the following mapping. Ranges include only groups present in the seed; `43` and `95` are absent.

| Second-level group(s) | Type | Basis |
| --- | --- | --- |
| `00`–`04`, `09` | `indirect` | Studies, acquisition, compensation, financing, and fees |
| `05`, `06` | `direct` | Physical utility lines and traffic infrastructure outside the property |
| `10` | `indirect` | Surveys and ground investigations |
| `11` | `direct` | Clearance and physical terrain preparation |
| `12`, `13` | `indirect` | Temporary protections and shared site overhead |
| `14`–`17` | `direct` | Physical adaptations and specialist civil engineering |
| `19` | `indirect` | Fees |
| `20`–`28` | `direct` | Physical building work |
| `29` | `indirect` | Fees |
| `30`–`38` | `direct` | Physical operating-facility work |
| `39` | `indirect` | Fees |
| existing `40`–`48` groups | `direct` | Physical surrounding and external work |
| `49` | `indirect` | Fees |
| `50`–`57` | `indirect` | Competition, permits, documentation, insurance, financing, owner services, other ancillary costs, and VAT |
| `58` | `reserves` | Explicit user requirement for reserves |
| `59` | `indirect` | Transitional fee accounts |
| existing `90`–`98` groups | `direct` | Physical furnishings, equipment, materials, and art |
| `99` | `indirect` | Fees |

Group 58 therefore assigns `reserves` to exactly `58`, `580`, `581`, `582`, `583`, and `589`. Applying the tables to all 917 seed entries yields **625 `direct`, 286 `indirect`, and 6 `reserves`**, with no unmapped seed code.

Add separate chapter/group mapping constants and a seed-type lookup helper in `bkp_seed.py`; keep the existing three-element `BKP_SEED_ENTRIES` tuples unchanged. The helper uses the chapter table for one-character codes and the second-level group for longer codes, and fails loudly for an unknown seed code. Tests assert complete coverage, the totals, and representative exceptions rather than duplicating all 917 expected rows.

New seed rows receive their mapped type during `_sync_builtin_template()`. For an existing seed row, startup fills only a missing (`NULL`) type; an explicit non-null user choice is not overwritten. User-added rows are never mapped automatically, including when their code resembles a BKP code.

### Domain value and persistence

Use `entry_type: str | None` internally to avoid shadowing Python's `type` builtin. The allowed stored keys are exactly `direct`, `indirect`, and `reserves`; `NULL`/`None` means unassigned. German and English labels are presentation only and are never persisted.

Add a nullable string column `cbs_entries.entry_type`. The existing `_migrate()` mechanism adds it additively to the current table and the sqlalchemy-history version table when either is missing; no table rebuild or new migration framework is needed. Validate the key at storage write boundaries, snapshot restore preflight, and portable decoding. Do not rely solely on a SQLite `CHECK` constraint because the additive column migration cannot consistently add a table constraint to every existing database.

Extend entry creation and update without changing unrelated argument order. Creation defaults to unassigned. Update distinguishes an omitted type from an explicit `None` with an internal sentinel, so existing callers that only change code, description, or parent preserve the current type while the editor can deliberately clear it. Entry/template copying copies the value. Existing snapshot column enumeration then includes it automatically, and versioned ORM changes record old and new values.

Reparenting, indent/outdent, cut/paste, and ordering operations do not derive or change a user entry's type. Copy operations preserve it because they duplicate the entry rather than classify it again.

### Entry editor and localization

Add one `QComboBox` row to the existing `CbsEntryEditorPanel`, after the current parent row to preserve the existing focus sequence. Its items are a blank unassigned choice plus `Direct`, `Indirect`, and `Reserves`, with stable keys in `userData`. The German catalog displays `Direkt`, `Indirekt`, and `Reserven`; the field label is localized as `Typ`.

`show_new()` selects the blank choice. `show_entry()` selects the stored key or blank. Retranslation rebuilds visible texts without losing the selected key. `CbsEntriesScreen` passes the selected key through the existing save action; the panel remains responsible only for presentation and input. No type column is added to the tree in this change.

Use the existing Qt Widgets style, palette, fonts, and `QFormLayout`: no custom colors, fixed-width label, icon, or animation. The type is always textual, never color-only. Keep the row keyboard reachable with the style's visible focus indicator and allow labels/combo width to grow for translation and large system fonts.

### Portable JSON and built-in import behavior

Add `entry_type` to `CbsEntryData` and export it as the JSON field `type`, including an explicit null for unassigned entries. The decoder accepts the five existing required fields plus optional `type`; absence and null both decode as unassigned, and every other value must be one of the three stable keys. Unknown fields remain invalid. Invalid types fail during package decoding, before inspection or database writes, using the existing structured schema-error mechanism.

Keep JSON `FORMAT_VERSION` at 1: this is an optional additive field and the new reader remains backward-compatible with every valid version-1 archive. The trade-off is that older Pinke readers with strict field validation may reject newly written archives; supporting those old readers is not part of this change.

User-template create/replace import and user additions to the built-in template copy the decoded type. Built-in seed rows remain protected: an older archive with no type is accepted and local startup synchronization supplies missing bundled types; a matching explicit type is accepted; an explicit seed-type conflict is rejected as a `builtin_conflict` rather than silently discarded. Existing user-entry conflict checks likewise include type. The existing atomic import transaction remains unchanged. Users needing a fully portable customized BKP can copy the built-in template to a user template first.

## Risks / Trade-offs

- [The research supports several costing perspectives] → Publish the exact mapping and owner/project assumption for review; do not label it an official SIA mapping.
- [Startup backfill could overwrite customized built-in seed types] → Fill only `NULL`; preserve explicit values and test restart behavior.
- [An omitted update argument could accidentally clear a type] → Use and test the omitted-versus-null sentinel distinction.
- [Version-1 archives written by the new version may be rejected by older strict readers] → Document the one-way compatibility limit; old archives remain readable by the new version.
- [Backfilling 917 rows could create unnecessary history writes] → Update only missing values in the existing synchronization transaction and perform no writes when already current.
- [Protected built-in import can reject a customized seed-type archive] → Reject explicitly instead of losing data silently; use a user-template copy for unrestricted portable customization.
- [Validation scattered across write paths could miss restores or imports] → Cover storage create/update, snapshot restore, portable decode, and built-in conflict checks with focused tests.

## Migration Plan

1. Back up the SQLite database before upgrading.
2. On startup, let the existing additive migration add the nullable current/history columns.
3. Run built-in synchronization: create missing seed rows with mapped types and backfill only missing seed types; leave custom entries and explicit existing values unchanged.
4. Read old portable archives with absent types as unassigned; write new archives with the optional `type` field.
5. Verify targeted migration, history, copy, UI, and portability tests, then run the full suite once before delivery.

Rollback by restoring the database backup. Merely running older code does not remove the additive column, and an older strict portable reader may reject newly written type fields; use a pre-change export when rolling back both application and data.

## UI Verification

**Applicable:**

- Verify Tab order, visible focus, accessible label association, and operation without a pointer.
- Verify German/English retranslation, blank versus assigned state, long-text expansion, and large-font layout without fixed widths or truncation.
- Use the existing palette and text labels; no state depends on color alone.
- Add offscreen Qt tests for create/edit selection, clearing, saving, and retranslation.

**Not applicable:** no new screen, navigation, dialog, icon, animation, AI feature, embedded/MCU layout, or new design system is introduced.
