# Design

## Context

See `proposal.md` and the `data-portability` / `app-shell` deltas for the required behavior. Projects and CBS templates now have persistent UUIDv4 identities, but all relationships still use database-local integer IDs. Project-owned rows span line items, allocations, subprojects, phases, and exchange rates; currencies and units are global rows referenced by code. The built-in template is synchronized from `BKP_SEED_ENTRIES`.

`Storage.snapshot()` covers a complete database and is therefore not a safe selective-export or import mechanism. Existing create/update methods commit independently, so they cannot provide an atomic aggregate import unchanged. The File and CBS menus, overview selections, open detail tabs, and `UndoableStorage.MUTATING_METHODS` provide the existing integration points. The current `main()` entry point has no import argument parsing, and the repository has no Linux MIME or desktop integration. A plain ZIP payload alone would also allow content-based ZIP detection to associate the export with a generic archive manager.

## Goals / Non-Goals

**Goals:**

- Define an identified, versioned Pinke container with a neutral JSON representation independent of ORM table layout.
- Reuse Python's standard library for deterministic JSON, container, and ZIP handling, with atomic file writes and atomic database imports.
- Match logical objects by UUID, preserve recorded identities on first import, and remap every local reference.
- Integrate selection, native dialogs, confirmation, localization, refresh, and undo through the existing application patterns.
- Reuse the same validated import flow for menu commands, `pinke --import PATH`, and the Linux desktop entry without changing associations for unrelated file types.

**Non-Goals:**

- No full-database export, independent folder export, history-table export, multi-project packages, or multi-template packages.
- No automatic merge of conflicting objects, no silent renaming, and no separate import-as-copy mode with fresh UUIDs.
- No changes to normal project creation or intentional project-copy identity behavior.
- No new third-party packages, public sharing, network service, or cryptographic authenticity claim for the container magic.
- No Windows or macOS desktop association integration in this change.

## Decisions

1. **Use a small, explicit archive schema rather than serializing ORM rows.** `manifest.json` declares `format: "pinke-export"`, `formatVersion: 1`, `kind: "project" | "template"`, the project/template UUIDs, whether a template is included, and required currency/unit codes. `project.json` contains portable project metadata, `templateUuid`, line items with their allocations, subprojects, phases, and exchange rates. `cbs-template.json` contains template metadata and all entries. `currencies.json` and `units.json` are present only for definitions required by an exported project.
   - Source numeric IDs may appear only as file-local reference keys. They are never target identities and are always replaced by newly allocated target IDs.
   - CBS parent links use those file-local keys; entry codes remain present and are validated for uniqueness within the template.
   - Raw `Storage.snapshot()` dictionaries were rejected because they expose ORM schema details and a filtered restore could delete unrelated local data. Direct SQLite export was rejected for the same schema-coupling reason; CSV cannot represent the object graph.
2. **Put an exact Pinke header before the ZIP payload.** `src/pinke/portability.py` defines the container constants and a standard-library `struct` codec for the fixed 18-byte header: bytes 0–7 are magic `50 49 4e 4b 45 0d 0a 1a` (`PINKE\r\n\x1a`), byte 8 is container version `1`, byte 9 is header length `18`, and bytes 10–17 are the unsigned big-endian 64-bit ZIP payload length. The payload starts at byte 18 with ZIP signature `50 4b 03 04`; the manifest is the first ZIP entry.
   - Export writes the header with the actual payload length followed immediately by the ZIP payload. Container version `1` and manifest format version `1` are separate fields and are validated independently.
   - Import reads and validates the complete header before opening the ZIP payload: exact magic, supported container version, header length `18`, a payload length within configured limits, and total file size exactly equal to `18 + payload length`. Truncated payloads and trailing bytes are rejected. Only the declared payload is passed to the ZIP reader; the reader never searches the file for an embedded ZIP signature.
   - A plain ZIP without the Pinke magic is rejected as an unsupported container before payload or database processing. The header identifies Pinke files for users and desktop MIME matching; it is not a signature, encryption, or authenticity mechanism. A plain ZIP or a signature stored only inside `manifest.json` was rejected because neither provides the required outer-file identification.
3. **Keep format code independent from Qt and Storage.** The new `src/pinke/portability.py` owns neutral data classes, header encoding/decoding, JSON encoding/decoding, manifest validation, ZIP reading/writing, and `PortabilityError` values carrying stable message keys and fields. It does not import `Storage` or Qt.
   - `Storage` reads and writes aggregates using those neutral data classes and adds UUID lookups plus import inspection/apply methods.
   - `MainWindow` coordinates selection, dialogs, confirmation, portability calls, and view refreshes. Format logic in the view or raw SQL in the codec was rejected to preserve MVC boundaries.
4. **Serialize values deterministically and write containers atomically.** JSON is UTF-8 with `ensure_ascii=False`, indented and key-sorted for readable, repeatable output. Floating-point fields are encoded as finite decimal strings using `Decimal(str(value))` and parsed back without allowing NaN or infinity; booleans and null remain native JSON values.
   - ZIP entries are written in a fixed order with `manifest.json` first. The payload is built in a bounded buffer or temporary sibling file so its exact length is known before the header is emitted. The complete header and payload are written to a temporary sibling of the destination, flushed, and installed with `os.replace`; temporary files are cleaned up on every failure. A failed export therefore leaves no partial destination container.
   - Import reads only expected entries directly from the declared ZIP payload and never extracts paths to the filesystem. Duplicate ZIP names, duplicate JSON object keys, unexpected entries, excessive entry counts, and per-file/total size limits are rejected. This avoids ZIP-slip and unbounded-input issues without another dependency.
5. **Validate in two phases before any write.** The codec first validates the container header, manifest, exact package kind, required files, JSON types, canonical UUIDv4 values, finite decimals, unique identities/codes, and every internal reference. Storage then inspects local UUIDs, template names, assigned-template availability, currency/unit definitions, and built-in conflicts without writing, returning a create/update inspection and a user-readable summary.
   - The app requests confirmation only when the inspection replaces an existing object or adds built-in user entries. The apply method repeats conflict checks inside one database transaction and rolls back everything on any exception.
   - Header and payload validation always precede database inspection and writes. This prevents malformed-package writes and confirmation based on stale or incomplete conflict information.
6. **Write aggregates in dependency order with explicit ID maps.** Template data is applied before project data; required currency/unit definitions are applied before the rows that reference them. New projects and user templates are inserted with their recorded UUID. Existing matches keep their local row ID and UUID while their exportable metadata and owned children are replaced.
   - Owned children are deleted and reinserted in foreign-key order with fresh target IDs; old-to-new maps connect allocations, parents, phases, subprojects, line items, and rates. Existing projects keep folder and position; new projects append to the selected target folder or top level.
   - Currencies and units match by code: identical definitions are no-ops, missing definitions are created, and different definitions conflict. No unrelated global row is deleted.
   - If a project excludes its assigned template and that UUID is unavailable locally, inspection fails with guidance to import the template first or export it with the project.
   - Individual public create/update methods are not reused for the write because their independent commits would break atomicity. All ORM writes still pass through SQLAlchemy history.
7. **Treat the built-in template as protected seed plus unambiguous user additions.** The fixed UUID and built-in flag must agree. Every `BKP_SEED_ENTRIES` code, official title, and parent link must match the archive; missing or changed seed content is a conflict. Non-seed entries are added only when their codes and parents are valid and either identical locally or previously absent. Ambiguous user-entry conflicts abort the whole import. No seed row is replaced or deleted and no second built-in row can be created.
8. **Register imports as single undoable operations.** Add the storage import/apply method names to `UndoableStorage.MUTATING_METHODS`. The existing facade compares complete before/after snapshots and records one step only after success; failures propagate without recording. Open views refresh through the existing main-window restoration/refresh pattern, and stale tabs close normally.
9. **Follow the existing native menu and selection patterns.** File receives Export project… / Import project…; CBS receives Export CBS template… / Import CBS template…. Actions are created without text and localized in `retranslate()`, with catalog extraction, German translations, and compiled catalogs updated.
   - Public selection providers expose the open detail object's ID or the corresponding overview's selected ID; the main window does not read private widget fields. A folder selection is not a project selection. Missing selection produces a localized error and no file dialog.
   - Export uses a native save dialog with a `.pinke` filter/default suffix and protection against duplicate suffixes. After a destination is accepted, project export asks Yes/No/Cancel for template inclusion; Cancel writes nothing.
   - Import uses a native `.pinke` open dialog, validates and inspects before confirmation, then shows localized success or error feedback.
10. **Route command-line and desktop imports through the same coordinator.** A small standard-library argument parser in the application entry point extracts `--import PATH` while preserving normal Qt invocation. After application and main-window initialization, the supplied path enters the same header/payload validation, inspection, confirmation, apply, refresh, and localized error flow as menu import; no second import implementation is added. The validated manifest `kind` selects the project or template flow for CLI opening, while menu commands continue to enforce their requested kind. Parsing is kept in a testable helper so `tests/test_cli.py` can cover valid paths, missing values, and invalid containers without starting a desktop session.
    - `packaging/linux/pinke-mime.xml` registers only `application/vnd.pinke.export`, with the eight Pinke magic bytes at offset `0` and a `*.pinke` glob. It does not redefine `application/zip` or any other existing MIME type.
    - `packaging/linux/pinke.desktop` declares `MimeType=application/vnd.pinke.export;` and uses `Exec=pinke --import %f`, where `%f` supplies one exact local path without shell interpolation. The entry allows the user to choose Pinke as the default handler for this MIME type only.
    - Tests install or copy these files only into temporary XDG/data directories and run any MIME/desktop database tools exclusively against those isolated directories. They verify magic/glob resolution, the desktop `Exec` and `MimeType` values, CLI dispatch, and preservation of ordinary ZIP associations; no test writes the user's real `mimeapps.list`, default handler, or system MIME database.
11. **Apply the Qt desktop checklist without adding a parallel design system.** The target is the existing cross-platform, resizable Qt Widgets desktop app (default 1280×800), using native menus/dialogs and `uistyle`, with mouse and full keyboard input and English/German locales; no RTL requirement is currently stated. Primary content is the selected object and the consequences of replacement, so confirmation text names the object and update scope.
    - Native menu keyboard navigation and focus indicators are retained, labels use `tr()`/`trf()`, and dialogs tolerate 30–40% text expansion. Existing semantic colors and the specified minimum 24×24 px interaction targets remain unchanged.
    - No new screen geometry, typography, color tokens, animation, or AI interaction is introduced. Embedded/MCU, motion, and AI-specific sections are not applicable to this menu/dialog change.

## Risks / Trade-offs

- [Reimport replaces existing owned data] → Inspect first, name the update scope in a confirmation, apply atomically, and provide one undo step.
- [Child rows have no persistent UUIDs] → Reimport replaces the owned set rather than attempting fine-grained child merges; source IDs are used only as file-local references. Fine-grained merging would require separate child identities later.
- [Template names and currency/unit codes can conflict across installations] → Reject conflicts before writing; never silently rename or overwrite a different logical object.
- [Built-in customizations can make imports ambiguous] → Protect every seed field and allow only identical or previously absent non-seed entries.
- [External ZIP tools may not accept a prefixed container] → Keep the payload a standard ZIP, test the exact Pinke reader/writer contract and golden fixtures, and retain explicit Pinke import dialogs and CLI handling as the supported path. Tools with prefixed-archive support may still inspect the payload, but compatibility with every external ZIP tool is not guaranteed.
- [The header could be mistaken for a security signature] → Document it as identification only and continue full structural, reference, conflict, and resource-limit validation; no authenticity or safety claim is based on the magic bytes.
- [Desktop integration could change unrelated associations] → Register only the Pinke MIME type, leave `application/zip` untouched, and test in isolated XDG directories rather than modifying real user defaults.
- [Decimal strings still enter an existing float-based domain] → Validate finite values and test exact archive round trips; changing the application's numeric model is outside this change.
- [Large or malicious containers can consume excessive resources] → Enforce header, payload, entry/count/byte limits and read only expected files without filesystem extraction.

## Migration Plan

No database schema migration or new dependency is required. Container version `1` and manifest format version `1` are introduced together, and no released legacy `.pinke` containers need migration. Any experimental plain-ZIP `.pinke` files are intentionally unsupported and must be re-exported with the identified container; they are not silently accepted. Future incompatible changes require explicit container and/or manifest version support rather than silently accepting an unknown version.

Users should back up their database before importing; failed imports roll back automatically, and successful imports can be undone once through the existing undo stack. The Linux integration is additive and optional for menu/CLI use. Rolling back the integration removes only Pinke's own MIME/desktop files and does not change handlers for other file types.
