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
- `src/pinke/app.py` — main window, tabs, application object and entry
  point (`MainWindow`, `PinkeApp`, `main`)
- `src/pinke/overview.py` — project overview screen (`ProjectListScreen`:
  project/folder tree, drag'n'drop, clipboard, folder panel)
- `src/pinke/project_detail.py` — project detail screen with the
  hierarchical line-item tree (`ProjectDetailScreen`)
- `src/pinke/cbs_screens.py` — CBS template manager and CBS entries screens
- `src/pinke/panels.py` — detail panels for projects, folders, line items
- `src/pinke/ui_tables.py` — table building blocks: table factory, column
  alignment, row rendering, clickable column sorting
- `src/pinke/ui_trees.py` — tree building blocks: configured tree base,
  overview/items trees, tree sorting, cell rendering, collapse tracking
- `src/pinke/ui_columns.py` — column machinery: column registries, persisted
  column widths, column visibility/order configuration
- `src/pinke/ui_helpers.py` — generic UI helpers: icons, input widgets,
  confirmation dialogs, description field, panel width
- `src/pinke/i18n.py` — gettext-based internationalization (`tr`, `trf`,
  `bkp_tr`, language resolution, locale-aware amount formatting)
- `src/pinke/uistyle.py` — shared UI style helpers: typographic roles
  derived from the system font and semantic, contrast-safe color tokens
  (implements the `qt-ui-design` skill's desktop guidelines)
- `src/pinke/undo.py` — undo/redo: snapshot stack (`UndoStack`) and the
  recording storage facade (`UndoableStorage`); when adding a mutating
  method to `Storage`, register its name in `MUTATING_METHODS`
- `src/pinke/locale/` — gettext catalogs: `pinke.pot` template,
  `de/LC_MESSAGES/pinke.po` (UI, msgid = English source), and
  `en/LC_MESSAGES/pinke-bkp.po` (BKP titles, msgid = German title);
  `.po` files are the maintained source, `.mo` files are compiled and
  committed
- `tests/` — pytest suite mirroring the modules above; the UI tests are
  split into `test_main_window.py`, `test_overview.py`,
  `test_project_detail.py`, and `test_cbs_screens.py`, with shared helpers
  in `tests/ui_helpers.py` (imported as `ui_helpers`) and the `window`
  fixture in `tests/conftest.py`
- `openspec/` — OpenSpec specs and changes (spec-driven workflow)
- `.devcontainer/` — devcontainer definition and X11 auth setup

## Commands

```bash
# Install (editable) incl. test dependencies
.venv/bin/pip install -e .[test]

# Run the app (Qt/xcb on the host display :77)
env -u LD_LIBRARY_PATH .venv/bin/pinke

# Run the tests (Qt runs offscreen; QT_QPA_PLATFORM is set in tests/conftest.py)
# The suite parallelizes across cores via pytest-xdist (addopts in
# pyproject.toml, ~40 s); pass -n 0 when debugging a single test.
env -u LD_LIBRARY_PATH .venv/bin/python -m pytest
```

Always prefix app and test runs with `env -u LD_LIBRARY_PATH`: shells
inheriting the Mistral Vibe extension's environment point `LD_LIBRARY_PATH`
at a bundled `libstdc++` that is too old for Mesa, which breaks Qt's OpenGL
("libGL.so.1"/GLX errors) and aborts pytest at import time.

## Translations (gettext/pybabel)

User-visible texts go through `pinke.i18n.tr()`/`trf()` (msgid = English
source text); built-in BKP titles go through `bkp_tr()` (msgid = official
German title, domain `pinke-bkp`). The `.po` files under `src/pinke/locale/`
are the maintained translation source; the compiled `.mo` files are committed
because the editable install has no build hook — always recompile after
editing a `.po` file and commit both.

```bash
# After adding/changing tr()/trf() calls: refresh the template and catalogs
env -u LD_LIBRARY_PATH .venv/bin/pybabel extract -F babel.cfg \
    -o src/pinke/locale/pinke.pot src/pinke
env -u LD_LIBRARY_PATH .venv/bin/pybabel update -i src/pinke/locale/pinke.pot \
    -d src/pinke/locale -D pinke
# Fill in new msgstrs in de/LC_MESSAGES/pinke.po, then compile both domains
env -u LD_LIBRARY_PATH .venv/bin/pybabel compile -d src/pinke/locale -D pinke
env -u LD_LIBRARY_PATH .venv/bin/pybabel compile -d src/pinke/locale -D pinke-bkp
```

- Msgids looked up through variables (validation field names, table header
  lists, `TOP_LEVEL_LABEL`) are invisible to `pybabel extract`; they are
  declared in the never-called `_declare_variable_msgids()` in `i18n.py`.
  Declare new variable-looked-up msgids there, or `pybabel update` turns
  them obsolete and they silently stop translating (a test catches this).
- The `pinke-bkp` catalog is not extracted from source (its msgids come
  from the BKP seed data); extend `en/LC_MESSAGES/pinke-bkp.po` by hand
  when the BKP example archive (`examples/cbs templates/SIA-BKP.pinke`) gains titles.
- New languages: add a `<lang>/LC_MESSAGES/pinke.po` catalog (and an
  endonym in `i18n.LANGUAGE_ENDONYMS`), then compile.

## Conventions

- Apply the Model-Controller-View pattern: data and business logic in
  models, application behavior and user-action coordination in controllers,
  views limited to presentation and user input.
- Document all code fully with docstrings (modules, classes, functions,
  methods).
- Keep code understandable to humans: clear names, small cohesive units,
  straightforward control flow, no unnecessary complexity.
- Keep modules focused on one screen or responsibility. A file growing well
  beyond ~500 lines (source) or ~800 lines (tests), or mixing several
  responsibilities, is a signal to split it along screen boundaries the next
  time that area is changed — not a reason for standalone refactoring sprints.
- Validate user input in `validation.py` and share it between the UI and
  the storage layer; do not duplicate rules.
- Do not add purely visual tests: a test whose assertions check only
  appearance (widget geometry, layout positions, icons, visibility,
  displayed label/translation texts) and no functional outcome (data,
  computed values, behavior) is out of scope — the suite covers behavior,
  not looks (69 such tests were removed in 495940f). If a visual aspect
  drives behavior (e.g. drop-indicator zones in drag&drop), cover it via
  that behavior, not via geometry assertions alone.
- For every GUI adjustment (design or audit), load and consider the
  project-local `qt-ui-design` skill: apply its desktop guidelines
  (typographic roles and semantic color tokens from `pinke.uistyle`,
  keyboard tab order, WCAG contrast and minimum target sizes, locale-aware
  number formats, text expansion) and record non-applicable sections in the
  change's design doc.
- When a change is fully carried through (implemented, tested, spec-synced,
  archived, committed), say so explicitly at the end of the turn — name the
  change, the test result, and the commit — instead of leaving the
  completion status ambiguous.

## Devcontainer

The app runs on the host's X server via Qt's xcb platform, exposed as display
`:77` (see `.devcontainer/devcontainer.json` and
`.devcontainer/xauth-setup.sh`); the VS Code display relay on `:0` cannot
provide GLX. The host's X cookie rotates on every host login — after
re-logging into the host, re-run `.devcontainer/xauth-setup.sh` (or restart
the container). Tests need no display: they run Qt offscreen
(`QT_QPA_PLATFORM=offscreen` in `tests/conftest.py`).

The devcontainer installs `direnv` (`postCreateCommand`) and appends its bash
hook to `~/.bashrc` plus runs `direnv allow` for the workspace on every start
(`postStartCommand` via `.devcontainer/direnv-setup.sh`). The git-ignored
`.envrc` in the repo root sets `PYTEST_XDIST_AUTO_NUM_WORKERS` machine-locally,
so pytest-xdist's `-n auto` resolves to that value only where the `.envrc`
exists; everywhere else it stays CPU-based.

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
- Test scope follows the change type: documentation-only changes
  (AGENTS.md, specs, OpenSpec artifacts) need no test run at all.
- For code changes, run targeted tests after each coherent implementation
  step, not after every individual file edit. Start with the test modules
  mirroring the touched source modules. When shared code changes
  (`storage.py`, `undo.py`, `i18n.py`, or validation used by several
  layers), also run the directly dependent test modules.
- Use explicit test node IDs and `-n 0` only when debugging a single
  test; targeted runs of whole modules stay parallel via pytest-xdist.
  Do not repeatedly run the full suite while implementing.
- Before committing a code change, run exactly one full suite
  (`env -u LD_LIBRARY_PATH .venv/bin/python -m pytest`). This final run is
  mandatory even when all targeted tests pass, because storage, i18n, and
  the storage facade sit under nearly every test.
- Report targeted-test and full-suite results separately in the completion
  summary.
- This environment does not support background processes (verified: neither
  the process tool nor nohup survive), so spec sync and archive happen
  before or after the suite run, not during it.
- Keep OpenSpec artifacts proportional to the change: short proposals,
  designs, and task lists for small changes, and batch the CLI checks
  (`validate`, `status`, `instructions`) instead of running them one by
  one. `openspec/config.yaml` sets no depth rules, so brevity is fine.
- For deltas with only ADDED requirements, try `openspec archive -y
  <change>` first — one command syncs and archives. Keep the agent-driven
  merge for MODIFIED/REMOVED/RENAMED deltas: the CLI's deterministic spec
  merge is in maintenance mode.
