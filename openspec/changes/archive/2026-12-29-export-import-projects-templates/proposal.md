# Proposal

## Why

Users need a portable backup and exchange format for projects and CBS templates across computers. The new persistent UUID identities provide a reliable basis for reimporting and updating the same logical objects even after they have been renamed. Users also need exported containers to be unambiguously associated with Pinke instead of generic ZIP applications.

## What Changes

- Export the selected project, including all project-owned data, or the selected CBS template with its complete entry hierarchy as UTF-8 JSON documents in the ZIP payload of a `.pinke` container with its own identified, versioned 18-byte header.
- Ask during every project export whether the assigned CBS template shall be included; template export always includes the complete template.
- Import validated containers by matching project and user-template UUIDs. Update an existing logical object after confirmation, import an unknown UUID with its recorded identity, remap database-local IDs, and reject invalid or conflicting packages without partial writes.
- Recognize the built-in SIA BKP template by its fixed UUID without duplicating it or replacing the application-controlled seed identity.
- Add localized project export/import commands to the File menu and CBS-template export/import commands to the CBS menu, using native file dialogs and clear selection, confirmation, success, and error feedback.
- Register `application/vnd.pinke.export` and a Linux desktop entry so the installed integration can open `.pinke` containers through `pinke --import PATH`, without changing associations for other ZIP files.

## Capabilities

### New Capabilities

- `data-portability`: identified and versioned Pinke containers with a ZIP/JSON payload, validated UUID-based import for selected projects and CBS templates, and optional template inclusion during project export.

### Modified Capabilities

- `app-shell`: extend the existing File and CBS menus with the four export/import commands and add Linux desktop and command-line import integration.

## Impact

- Add a focused portability module for container-header handling, JSON serialization, archive validation, and import/export coordination using only Python's standard library; extend `src/pinke/storage.py` with UUID lookup and transactional import support.
- Update `src/pinke/app.py`, the project/CBS selection providers, `src/pinke/undo.py`, and the gettext catalogs for menu actions, command-line import, and user-visible messages.
- Add Linux desktop and MIME integration under `packaging/linux/` and focused portability, storage, menu, CLI, selection, confirmation, and failure-path tests, including isolated desktop-database tests. No new third-party dependency is required.
