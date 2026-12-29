# Proposal: Help menu gains license and GitHub link; About names the author

## Problem

The Help menu only offers About, and the About dialog shows just the version
and a one-line description. The project's author (Bernd Kalbfuss, aka
Langweiler, kalbfuss@gmx.net) is not recorded anywhere in the app or the
package metadata, and there is no in-app pointer to the license (GPL-3.0-only)
or the project page on GitHub (https://github.com/kalbfuss/pinke).

## Change

- `pyproject.toml` records the author: `authors = [{name = "Bernd Kalbfuss",
  email = "kalbfuss@gmx.net"}]`.
- The About dialog (`MainWindow._about`) uses the package `__version__` and
  adds the author line "Author: Bernd Kalbfuss (Langweiler)
  <kalbfuss@gmx.net>".
- The Help menu gains two entries after About: "License…" shows a message
  box with the GPL-3.0-only notice and the URL of the full license text;
  "Project on GitHub" opens https://github.com/kalbfuss/pinke in the system
  browser via `QDesktopServices.openUrl`.

## Scope

- In scope: `app.py` Help menu/About, `pyproject.toml` authors, i18n catalogs
  for the new strings, tests, app-shell spec wording.
- Out of scope: README changes, license file content, packaging/release
  automation.
