# pinke

**pinke** is a cross-platform desktop application for project cost estimation on Windows and Linux. It is built with Python and Qt (PySide6), stores data locally in SQLite, and does not require a server or cloud account.

Create projects, structure costs with hierarchical CBS templates, enter quantities and prices or direct costs, allocate amounts to phases and subprojects, and analyze the result in a read-only cost summary.

![pinke project overview with bundled example projects](docs/images/overview.png)

## Features

### Projects and folders

- Organize projects in hierarchical folders with drag-and-drop reordering.
- Edit project metadata, descriptions, subprojects, and phases in place.
- Open each project, CBS template, and cost summary in its own tab.
- See computed project totals directly in the overview.

### CBS templates and line items

- Reuse hierarchical cost breakdown structure (CBS) templates across projects.
- Use the bundled SIA BKP template or create custom templates and folders.
- Classify CBS entries as direct costs, indirect costs, reserves, or unassigned.
- Pick CBS codes with a searchable, drill-down hierarchy.
- Enter quantity × unit price with an optional unit of measure, or enter direct costs.
- Use line-item currencies and project-specific exchange rates.
- Allocate line items to project phases and subprojects.
- Review costs as a hierarchical CBS tree with phase, subproject, and grand totals.

### Read-only cost summary

- Pivot allocated costs by cost type and top-level CBS element against phases and subprojects.
- Hide the cost-type or phase level independently and collapse individual phase groups.
- Reconcile group, phase, row, column, and grand totals.
- Optionally round reported base amounts to a configurable multiple.
- Copy the visible pivot as HTML and tab-separated text for spreadsheets.
- Refresh explicitly after data changes; opening or editing other views does not silently recompute the summary.

![pinke project detail with hierarchical CBS costs](docs/images/project-detail.png)

### Portability and everyday workflow

- Export and import validated `.pinke` containers for projects and CBS templates.
- Include the assigned CBS template in a project export when needed.
- Preserve logical UUID identities across installations and remap database-local references atomically.
- Undo and redo data changes, and use familiar cut/copy/paste/duplicate shortcuts.
- Switch between German and English, with localized number and date formats.
- Adjust and persist table column widths, window size, and application settings.
- Start with bundled example projects and templates imported into separate **Examples** folders.

![pinke read-only cost summary by CBS element, phase, and subproject](docs/images/cost-summary.png)

## Installation

> **Release status:** No official binary releases are currently published on the [GitHub Releases page](https://github.com/kalbfuss/pinke/releases). The following instructions therefore use a source checkout. You can either run pinke directly from Python or build a self-contained installer/AppImage locally.

Python **3.10 or newer** is supported; Python **3.12** is recommended. The packaged Windows installer and Linux AppImage include the Python/Qt runtime, so the target machine does not need Python or a source checkout.

### Windows 10/11 x64

#### Option A: Build and run the installer

Prerequisites:

- Windows 10 or Windows 11, x64
- Python 3.12 x64 available as `py` or `python`
- [Inno Setup](https://jrsoftware.org/isinfo.php) 6 or 7 with `ISCC.exe`
- Git

Clone and build:

```powershell
git clone https://github.com/kalbfuss/pinke.git
cd pinke
.\packaging\windows\build.ps1
```

The script creates an isolated build environment and writes:

```text
dist\installer\PinkeSetup-<version>-x64.exe
```

Replace `<version>` with the version from `pyproject.toml`, then start the installer. Installation is per user and does not require administrator rights. pinke is added to the Start menu; a desktop shortcut is optional.

If `ISCC.exe` is not on `PATH`, pass its location explicitly:

```powershell
.\packaging\windows\build.ps1 -InnoCompiler "C:\Program Files (x86)\Inno Setup 6\ISCC.exe"
```

The installer is currently **not code-signed**, so Windows SmartScreen can display a warning. Only run installers from a trusted source. When official release assets become available, verify their published SHA-256 checksum before installation.

The uninstaller removes program files and shortcuts but preserves the per-user database and settings.

#### Option B: Run directly from source

```powershell
git clone https://github.com/kalbfuss/pinke.git
cd pinke
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -e .
.venv\Scripts\pinke.exe
```

### Linux — Ubuntu 22.04 x86_64 and compatible systems

#### Option A: Build and run an AppImage

Prerequisites:

- Ubuntu 22.04 x86_64 for the official build target; later compatible x86_64 Linux systems are supported as runtime targets
- Python 3.12, Git, and curl
- The native libraries listed below

Install the build dependencies on Ubuntu:

```bash
sudo apt-get update
sudo apt-get install --yes --no-install-recommends \
  curl \
  libdbus-1-3 \
  libegl1 \
  libfontconfig1 \
  libgl1 \
  libglib2.0-0 \
  libxkbcommon0
```

Clone and build:

```bash
git clone https://github.com/kalbfuss/pinke.git
cd pinke
./packaging/linux/build.sh
```

The build uses an isolated environment, the shared pinned PyInstaller requirements, and a checksum-verified `appimagetool` 1.9.1. It writes:

```text
dist/Pinke-<version>-x86_64.AppImage
```

Run the resulting AppImage:

```bash
chmod +x dist/Pinke-*-x86_64.AppImage
./dist/Pinke-*-x86_64.AppImage
```

If FUSE is unavailable, use the extract-and-run fallback:

```bash
./dist/Pinke-*-x86_64.AppImage --appimage-extract-and-run
```

Open a `.pinke` container from the command line with its path preserved as one argument:

```bash
./dist/Pinke-*-x86_64.AppImage --import "/path/with spaces/project export.pinke"
```

The AppImage does not install automatic updates or system-wide desktop/MIME integration. Removing the file removes the application but leaves per-user data intact. See the [Linux packaging guide](packaging/linux/README.md) for optional desktop integration and packaged smoke tests.

#### Option B: Run directly from source

```bash
git clone https://github.com/kalbfuss/pinke.git
cd pinke
python3 -m venv .venv
.venv/bin/python -m pip install -e .
.venv/bin/pinke
```

On a minimal Ubuntu installation, install `python3-venv` and the native libraries listed above first.

## First steps

1. Start pinke. On an empty database, the bundled SIA BKP template and example projects are imported automatically.
2. Select an example project or create a new project and assign a CBS template.
3. Add line items, choose CBS codes, and enter quantities/prices or direct costs.
4. Define phases and subprojects, then allocate the line items.
5. Open **Cost summary** from the project overview or detail toolbar to analyze the allocated amounts.
6. Use **Export project…** or **Export CBS template…** to create a portable `.pinke` container.

## Data storage and backups

pinke stores its SQLite database as `pinke.db` in the platform-specific per-user application-data directory provided by Qt. Settings are stored separately through `QSettings`. On Linux these locations are normally under `~/.local/share` and `~/.config`.

- Restarting or reinstalling the application preserves this per-user data.
- Use `.pinke` exports to exchange individual projects or templates between installations.
- For a complete database backup, close pinke and copy `pinke.db` from the per-user application-data directory. Restoring a database replaces the local data, so keep a separate backup before doing so.

## Development

### Setup and run

```bash
git clone https://github.com/kalbfuss/pinke.git
cd pinke
python3 -m venv .venv
.venv/bin/python -m pip install -e ".[test]"
.venv/bin/pinke
```

On Windows, use `py -3.12 -m venv .venv` and `.venv\Scripts\python` / `.venv\Scripts\pinke.exe` instead.

You can also run the module directly:

```bash
.venv/bin/python -m pinke
```

### Tests

```bash
.venv/bin/python -m pytest
```

The Qt tests run offscreen. In shells that inherit the Mistral Vibe extension's incompatible `LD_LIBRARY_PATH`, prefix Python/Qt commands with `env -u LD_LIBRARY_PATH`.

### Project layout

- `src/pinke/` — application, domain models, storage, UI screens, and localization
- `tests/` — functional model, storage, CLI, packaging, and offscreen Qt tests
- `examples/` — bundled CBS template and project containers
- `packaging/shared/` — shared manifest, notice, license, and PyInstaller inputs
- `packaging/windows/` — Windows installer build and smoke-test files
- `packaging/linux/` — AppDir, AppImage build, and smoke-test files
- `openspec/` — product specifications and completed change archives
- `docs/images/` — README screenshots captured from the application

See [AGENTS.md](AGENTS.md) for contributor conventions, translation commands, and the OpenSpec workflow. More detailed packaging instructions are available for [Windows](packaging/windows/README.md) and [Linux](packaging/linux/README.md).

## License

pinke is licensed under **GPL-3.0-only**. See [LICENSE](LICENSE) for the full license text. Packaged distributions include third-party license notices for Python, Qt, and the other bundled dependencies.
