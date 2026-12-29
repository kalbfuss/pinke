# Tasks

## 1. Portable format and defensive codec

- [x] 1.1 Create `src/pinke/portability.py` with neutral project/template/supporting-definition data classes, the exact 18-byte container header codec and constants, manifest version `1`, deterministic UTF-8 JSON encoding, finite decimal strings, and file-local reference keys; verify the magic, container version, header length, big-endian payload length, and JSON encoding in `tests/test_portability.py` and run `env -u LD_LIBRARY_PATH .venv/bin/python -m pytest tests/test_portability.py`.
- [x] 1.2 Implement fixed-order ZIP payload and `.pinke` container writing for `manifest.json`, project/template documents, and required currency/unit documents, prefixing the exact header with the actual payload length and using a temporary sibling with atomic replacement; verify archive names, manifest content, ZIP signature, header fields, and temporary-file cleanup on failure in `tests/test_portability.py`.
- [x] 1.3 Implement defensive container and archive reading that validates the complete header before opening the ZIP payload and rejects invalid magic/version/header length/payload length, truncation, trailing bytes, and plain ZIP files, then validates package kind/version, required documents, JSON types, canonical UUIDv4 values, decimals, unique identities/codes, internal references, duplicate ZIP/JSON keys, unexpected entries, and count/byte limits without filesystem extraction; verify every rejection path in `tests/test_portability.py`.
- [x] 1.4 Add binary golden `.pinke` fixtures under `tests/fixtures/portability/` for a complete project with optional template and custom supporting definitions and for a hierarchical template; verify exact header/payload framing, lossless encode/decode round trips, and decimal values with `env -u LD_LIBRARY_PATH .venv/bin/python -m pytest tests/test_portability.py`.

## 2. Storage export aggregates

- [x] 2.1 Add project/template UUID lookups and aggregate readers that build neutral export data from current rows, including every project-owned child and template entry while excluding unrelated rows and independent folders; add coverage in `tests/test_storage_portability.py` and run `env -u LD_LIBRARY_PATH .venv/bin/python -m pytest tests/test_storage_portability.py -k export`.
- [x] 2.2 Include exactly the currency and unit definitions required by an exported project and preserve all portable metadata, positions, parent links, allocations, and rates; verify complete content and exclusion of unrelated data with `env -u LD_LIBRARY_PATH .venv/bin/python -m pytest tests/test_storage_portability.py -k export`.

## 3. Transactional storage import

- [x] 3.1 Implement read-only import inspection for create versus update, UUID and template-name conflicts, unavailable assigned templates, supporting-definition conflicts, and built-in conflicts; verify that inspection returns the correct action/summary and performs no writes in `tests/test_storage_portability.py`.
- [x] 3.2 Implement atomic user-template apply for unknown and existing UUIDs, preserving recorded identity, replacing exportable entries, remapping parent IDs, and rolling back name or constraint failures; verify create, rename/update, and rollback behavior with `env -u LD_LIBRARY_PATH .venv/bin/python -m pytest tests/test_storage_portability.py -k "template and import"`.
- [x] 3.3 Implement atomic project apply in dependency order for optional template data, supporting currencies/units, project metadata, line items, allocations, subprojects, phases, and rates, including old-to-new ID maps and target-folder rules; verify unknown import, confirmed replacement of a renamed project, folder preservation/append behavior, and full rollback on injected failure with `env -u LD_LIBRARY_PATH .venv/bin/python -m pytest tests/test_storage_portability.py -k "project and import"`.
- [x] 3.4 Implement built-in SIA BKP validation against `BKP_SEED_ENTRIES`, identical no-op imports, unambiguous non-seed additions, and conflict rejection without seed changes or a second built-in row; verify all cases with `env -u LD_LIBRARY_PATH .venv/bin/python -m pytest tests/test_storage_portability.py -k "builtin and import"`.

## 4. Selection and export UI

- [x] 4.1 Add public selected-object ID providers to the project overview/detail and CBS overview/editor and main-window resolvers that prefer the open detail object before the overview selection; verify project, template, folder-only, and no-selection cases in `tests/test_overview.py`, `tests/test_cbs_screens.py`, and `tests/test_main_window.py`.
- [x] 4.2 Add the four localized menu actions and native export save dialogs with `.pinke` filtering, default-suffix handling, and duplicate-suffix prevention; verify menu wiring and functional identified-container creation with mocked dialogs in `tests/test_main_window.py`, without appearance-only assertions.
- [x] 4.3 Implement the project-export Yes/No/Cancel template-inclusion question and localized export success/error feedback; verify included, excluded, and cancelled container outcomes with `env -u LD_LIBRARY_PATH .venv/bin/python -m pytest tests/test_main_window.py -k export`.

## 5. Import UI, undo, CLI, and localization

- [x] 5.1 Implement native import dialogs, read-only inspection, update confirmation, atomic apply, localized success/error feedback, and open-view refresh for projects and templates; verify confirm, cancel, wrong package kind, invalid header or archive, and missing-selection flows in `tests/test_main_window.py`.
- [x] 5.2 Register the import/apply methods in `UndoableStorage.MUTATING_METHODS` and verify one undo/redo per successful import, exact UUID/data restoration, and no recorded step on failure with `env -u LD_LIBRARY_PATH .venv/bin/python -m pytest tests/test_undo.py`.
- [x] 5.3 Extract all new menu/dialog/CLI/error message IDs, add German translations, recompile both affected gettext catalogs, and verify English/German behavior plus catalog consistency with `env -u LD_LIBRARY_PATH .venv/bin/python -m pytest tests/test_i18n.py tests/test_main_window.py -k "language or export or import"`.
- [x] 5.4 Add `pinke --import PATH` entry-point parsing and dispatch through the shared validated import coordinator, plus `packaging/linux/pinke.desktop` and `packaging/linux/pinke-mime.xml` registering only `application/vnd.pinke.export` with the Pinke magic, `*.pinke`, and `Exec=pinke --import %f`; verify CLI dispatch and isolated XDG MIME/desktop behavior, including unchanged ordinary ZIP associations, in `tests/test_cli.py` with `env -u LD_LIBRARY_PATH .venv/bin/python -m pytest tests/test_cli.py`.

## 6. Integration verification

- [x] 6.1 Run `openspec validate "export-import-projects-templates" --strict` and the focused integration suite `env -u LD_LIBRARY_PATH .venv/bin/python -m pytest tests/test_portability.py tests/test_storage_portability.py tests/test_cli.py tests/test_main_window.py tests/test_overview.py tests/test_cbs_screens.py tests/test_undo.py tests/test_i18n.py`; confirm every check passes.
- [x] 6.2 Before committing, run exactly one full suite with `env -u LD_LIBRARY_PATH .venv/bin/python -m pytest` and confirm all tests pass.

## Workflow follow-up

- Sync the new `data-portability` main spec, including its authored Purpose, and the additive `app-shell` requirements; archive this change after implementation and verification.
- Commit implementation, spec sync, and archive together in exactly one commit referencing `export-import-projects-templates`.
