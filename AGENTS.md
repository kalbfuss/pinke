# AGENTS.md

Instructions for coding agents working in this workspace.

## Project

`pinke` is a cross-platform cost estimation desktop app written in Python
with PySide6 (Qt), giving a native look and feel on Windows, macOS, and Linux.
Users create projects, enter line items (quantity x unit price), and see the
computed project total. Data lives in a local SQLite database. Project
language is English: write code, docstrings, tests, commit messages, and
OpenSpec artifacts in English.

## Layout

- `src/pinke/models.py` — domain models (Project, LineItem) and pure
  calculations (line_total, project_total, format_amount)
- `src/pinke/validation.py` — input validation shared by UI and storage
- `src/pinke/storage.py` — SQLite persistence (Storage class)
- `src/pinke/app.py` — PySide6 (Qt) UI and entry point (`main`)
- `tests/` — pytest suite mirroring the modules above
- `openspec/` — OpenSpec specs and changes (spec-driven workflow)
- `.devcontainer/` — devcontainer definition and X11 auth setup

## Commands

```bash
# Install (editable) incl. test dependencies
.venv/bin/pip install -e .[test]

# Run the app (Qt/xcb on the host display :77)
env -u LD_LIBRARY_PATH .venv/bin/pinke

# Run the tests (Qt runs offscreen; QT_QPA_PLATFORM is set in tests/conftest.py)
env -u LD_LIBRARY_PATH .venv/bin/python -m pytest
```

Always prefix app and test runs with `env -u LD_LIBRARY_PATH`: shells
inheriting the Mistral Vibe extension's environment point `LD_LIBRARY_PATH`
at a bundled `libstdc++` that is too old for Mesa, which breaks Qt's OpenGL
("libGL.so.1"/GLX errors) and aborts pytest at import time.

## Conventions

- Apply the Model-Controller-View pattern: data and business logic in
  models, application behavior and user-action coordination in controllers,
  views limited to presentation and user input.
- Document all code fully with docstrings (modules, classes, functions,
  methods).
- Keep code understandable to humans: clear names, small cohesive units,
  straightforward control flow, no unnecessary complexity.
- Validate user input in `validation.py` and share it between the UI and
  the storage layer; do not duplicate rules.

## Devcontainer

The app runs on the host's X server via Qt's xcb platform, exposed as display
`:77` (see `.devcontainer/devcontainer.json` and
`.devcontainer/xauth-setup.sh`); the VS Code display relay on `:0` cannot
provide GLX. The host's X cookie rotates on every host login — after
re-logging into the host, re-run `.devcontainer/xauth-setup.sh` (or restart
the container). Tests need no display: they run Qt offscreen
(`QT_QPA_PLATFORM=offscreen` in `tests/conftest.py`).

## OpenSpec workflow

This project uses OpenSpec (spec-driven). Skills are available project-local
(`.agents/skills/`, symlinked into `.vibe/skills/`):

- Propose new work with `openspec-propose`, revise plans with
  `openspec-update-change`, implement with `openspec-apply-change`.
- Implement changes immediately after planning: do not stop for a plan
  review or ask for confirmation before applying — carry each change
  through implementation, spec sync, and archive in one go.
- Make exactly one git commit per change, at the very end, covering
  implementation, spec sync, and archive together; its message references
  the change name (e.g. `feat: hierarchical-bkp-cbs ...`).
- Project context and artifact rules live in `openspec/config.yaml` — read
  them before writing or changing OpenSpec artifacts.
- After implementing a change, sync specs with `openspec-sync-specs` and
  archive with `openspec-archive-change`.
