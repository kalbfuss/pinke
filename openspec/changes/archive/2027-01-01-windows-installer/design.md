# Design

## Context

`i18n.py` currently derives `LOCALE_DIR` from its own source file, while `default_examples_dir()` assumes the repository root is two levels above `storage_portability.py`. Those assumptions work for source/editable installs but not for a frozen application. The project has no Windows packaging files, and `build/` plus `dist/` are already ignored; the global `*.spec` ignore rule needs a narrow exception for the tracked PyInstaller specification.

The application already exposes storage operations suitable for functional smoke tests. `MainWindow` also accepts an INI `QSettings` object, so a self-test can isolate both database and settings without desktop automation.

## Goals / Non-Goals

**Goals:**
- Keep source/editable resource behavior unchanged while supporting frozen Windows execution.
- Produce the same versioned, unsigned installer locally and on `windows-latest`.
- Exercise the actual installed executable, including resources, localization, example imports, and persistence.
- Keep user data outside the installation directory and preserve it during uninstall/reinstall.

**Non-Goals:**
- One-file PyInstaller output, code signing, MSIX/Store distribution, auto-update, and non-Windows installers.
- GUI automation based on screen coordinates or appearance-only assertions.
- Changing database schema, runtime dependencies, or existing application specs.

## Decisions

### Resource resolution

- Add a small Qt-free `pinke.resources` module as the single resource-path authority. In source mode it resolves the repository root from `resources.py`; in frozen mode it uses PyInstaller's runtime bundle root with the executable directory as fallback.
- Map frozen data to `pinke/locale` and `examples` beneath that root. `i18n.py` keeps its `LOCALE_DIR` compatibility alias, and `default_examples_dir()` delegates to the shared resolver at call time.
- Generate a build-time resource manifest listing every compiled catalog and `.pinke` example included in the frozen build. Frozen startup validates every manifest entry before creating the main window; source startup retains its current behavior.
- Report missing frozen resources through the existing language-resolution helpers and a critical dialog, with English fallback if a catalog itself is unavailable. Return a nonzero exit status.

### Qt UI design applicability

The only UI addition is a native critical `QMessageBox` for missing frozen resources on rectangular Windows desktop screens. It reuses the existing native Qt style, system font, semantic colors, and message-box wrap filter; the default window remains 1280×800 with DPI scaling, and desktop keyboard/mouse input and German/English LTR text are supported. Critical text appears first with one keyboard-accessible OK button and Escape/Enter dismissal. Custom colors, animations, new typography roles, embedded/MCU constraints, and AI-specific UX are not applicable. Large-font expansion and contrast remain native Qt responsibilities, while tests verify the functional error path rather than appearance.

### Frozen build and installer

- Use a PyInstaller **onedir** build rather than onefile. Onedir starts faster and makes Qt plugins and data files explicit and inspectable; onefile would add extraction complexity without an installer benefit.
- Track `packaging/windows/pinke.spec` with a narrow `.gitignore` exception. The specification includes compiled catalogs, all example containers, the resource manifest, the GPL license, and generated third-party notices.
- Keep build tooling in `packaging/windows/requirements.txt`, with a verified exact PyInstaller version, instead of changing runtime dependencies. `build.ps1` creates an isolated build environment under ignored `build/`, installs the project plus those requirements, and invokes PyInstaller and Inno Setup.
- Use a per-user Inno Setup installation under the user's local application-data programs directory. This avoids administrator requirements and keeps the SQLite database and settings in their existing per-user locations. The installer creates Start menu shortcuts and an uninstaller; uninstall leaves user data intact.
- Read the application version from the existing package metadata and pass it to Inno Setup so local and CI artifacts have the same `PinkeSetup-<version>-x64.exe` name.
- Generate third-party notices from the installed build dependencies and fail the build if required license information cannot be collected. Include the project GPL license in the installer UI and installation directory.

### Functional self-test

- Add a mutually exclusive `--self-test RESULT_JSON` diagnostic mode to the existing CLI. It is intended for packaging validation and never runs during a normal launch.
- In self-test mode, select Qt's offscreen platform before creating `QApplication`, use a temporary or explicitly supplied profile, and construct `MainWindow` with an isolated database and INI settings.
- Drive existing public storage APIs rather than screen coordinates. Verify bundled template/project imports, German and English translations, project creation with a line item and computed total, and persistence across a close/reopen cycle.
- Make the self-test idempotent with a marker project so the same reusable profile can be checked after uninstall/reinstall without duplicating data. Write machine-readable results to `RESULT_JSON` and return nonzero on every failed check; this works even though the installed executable is windowed.
- Silent-install the actual artifact in CI, run the installed `pinke.exe --self-test ...` outside the checkout, then silently uninstall/reinstall and repeat against the same profile. Verify program-directory and shortcut cleanup/recreation in PowerShell.

### CI and documentation

- Add `.github/workflows/windows-installer.yml` for pull requests, pushes to `main`, and manual dispatch. Limit automatic runs to application, resource, packaging, and workflow changes; manual dispatch always builds.
- Check out the pull request head repository and SHA explicitly, avoiding the ephemeral pull-request merge ref that previously caused checkout failures. Push and manual events use `github.sha`.
- Use Python 3.12 x64, pinned build requirements, and a pinned Inno Setup version. Upload only the unsigned setup artifact with limited retention; the onedir remains an intermediate build output.
- Document local prerequisites, build/install/uninstall commands, artifact location, the unsigned SmartScreen warning, and a clean-Windows release checklist in `packaging/windows/README.md`.

## Risks / Trade-offs

- [PyInstaller hooks can miss Qt or SQLAlchemy dynamic imports] → Inspect build warnings and let the installed self-test drive any narrowly scoped hidden-import additions.
- [Frozen resource layouts differ between PyInstaller versions] → Centralize path resolution and validate the actual frozen executable rather than relying only on unit tests.
- [An unsigned installer triggers SmartScreen] → Label the artifact unsigned and document the warning; do not claim signed distribution.
- [PySide6 makes builds large and slow] → Use path filters, pip caching, onedir intermediates, one uploaded setup artifact, and limited artifact retention.
- [Bundled dependencies have license obligations] → Generate and include notices and fail the build when required notices are unavailable.
- [The CI runner already contains Python] → Do not claim CI alone proves clean-machine independence; retain a manual clean Windows VM release check without Python or a source checkout.
- [A diagnostic mode could touch real user data] → Require an isolated temporary or explicit test profile, keep it mutually exclusive with import mode, and test that normal launches never invoke it.

## Migration Plan

Source and editable installs keep their existing resource paths and require no migration. Rolling back consists of removing the packaging workflow/scripts and reverting the shared resource resolver; no database migration is involved. Installing the new per-user package does not move or rewrite an existing database, and uninstalling it preserves user data.
