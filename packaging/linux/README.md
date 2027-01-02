# Linux AppImage packaging

## Prerequisites

- Ubuntu 22.04 x86_64 for the official build; later compatible Linux x86_64 systems are the runtime target
- Python 3.12 and curl
- The native GLib, GL/EGL, D-Bus, fontconfig, and XKB runtime libraries
- FUSE for normal AppImage execution, or permission to use the extract-and-run fallback

Install the build dependencies on Ubuntu 22.04 with:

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

## Build locally

```bash
cd /path/to/pinke
./packaging/linux/build.sh
```

The script creates an isolated environment under `build/linux/venv`, reinstalls pinke so its package metadata is current, and uses the shared pinned requirements, manifest generator, license texts, and notice generator from `packaging/shared`. PyInstaller creates the complete onedir application, and `stage_appdir.sh` stages it under `usr/lib/pinke` together with `AppRun`, the desktop entry, MIME definition, and application icon.

The script downloads only official `appimagetool` **1.9.1** and verifies its pinned SHA-256 before execution. A missing or different checksum stops the build. It does not use a `latest` or `continuous` download, and it does not execute a downloaded shell script.

The resulting file is:

```text
dist/Pinke-<version>-x86_64.AppImage
```

`pyproject.toml` is the only version file to edit. The build reads the installed package metadata and uses the same version in the AppImage filename.

## Run and import

Make the downloaded file executable and start it directly when FUSE is available:

```bash
chmod +x Pinke-<version>-x86_64.AppImage
./Pinke-<version>-x86_64.AppImage
```

On systems without FUSE, use the runtime's extract-and-run option:

```bash
./Pinke-<version>-x86_64.AppImage --appimage-extract-and-run
```

Pass an import path as one quoted argument; spaces do not require any additional escaping:

```bash
./Pinke-<version>-x86_64.AppImage --appimage-extract-and-run \
  --import "/path/with spaces/project export.pinke"
```

Projects, computed data, and settings remain in the existing per-user QStandardPaths and QSettings locations, normally under `~/.local/share` and `~/.config`. Restarting or replacing the AppImage does not move or remove that data. The AppImage does not install automatic updates or AppImageUpdate.

## Packaged smoke test

Python 3 is required for the smoke driver's JSON validation, but not by the packaged application itself:

```bash
./packaging/linux/smoke.sh dist/Pinke-<version>-x86_64.AppImage
```

The driver removes and recreates `build/linux/smoke`, isolates `HOME`, XDG config/data/cache/runtime directories, and the explicit test profile, then runs the AppImage twice with `--appimage-extract-and-run`. Both runs must report `status: passed`; the running version must exactly match the filename. The packaged self-test verifies bundled resources, German and English, project totals, restart persistence, and a real `.pinke` export/import round-trip whose path contains spaces. Any failed process, missing check, invalid JSON, or version mismatch stops the driver with a nonzero exit code.

## Official GitHub releases

`.github/workflows/release.yml` runs for every `v*` tag and supports manual dispatch. The tag must be exactly `v` followed by the project version in `pyproject.toml`. Windows and Linux build and test jobs run in parallel with read-only permissions and upload short-lived raw artifacts. Only the central `publish-release` job, which needs both jobs, receives `contents: write`; it downloads the exact tested bytes, generates both SHA-256 files, and creates or updates one GitHub Release.

A manual dispatch on `main` builds and tests both packages but skips `publish-release`. A failed platform build or smoke test also prevents publication. Each official release manages exactly four assets:

```text
PinkeSetup-<version>-x64.exe
PinkeSetup-<version>-x64.exe.sha256
Pinke-<version>-x86_64.AppImage
Pinke-<version>-x86_64.AppImage.sha256
```

Download all files from the expected GitHub Release and verify the AppImage before execution:

```bash
sha256sum -c Pinke-<version>-x86_64.AppImage.sha256
```

The AppImage is not GPG-signed. The checksum detects accidental corruption but does not replace verifying the release source.

## Optional desktop integration

The AppDir contains `pinke.desktop`, `pinke-mime.xml`, and `pinke.svg` at standard paths for optional user-managed integration. Merely running the AppImage does **not** install desktop entries, MIME associations, icons, or system-wide files. Registering those files, refreshing the user's desktop/MIME caches, and exposing `pinke` on `PATH` for the desktop entry's `Exec=pinke --import %f` command are separate manual steps. No automatic system-wide integration is performed.

## Clean-Linux release checklist

CI builds on Ubuntu 22.04 and tests the packaged executable, but the build runner already contains Python and development tools. Before a release is announced, test the exact release asset on clean Ubuntu 22.04 and 24.04 x86_64 virtual machines with no Python and no source checkout:

1. Verify the SHA-256 and start the AppImage once with FUSE and once with `--appimage-extract-and-run`.
2. Confirm the project list, built-in template, example projects, and license notices are available.
3. Switch between German and English and verify the visible interface changes.
4. Create a project with a line item, verify its total, and restart pinke.
5. Import a real `.pinke` file whose path contains spaces and verify the imported project and total.
6. Replace the AppImage with a newer candidate and confirm that the same per-user projects and settings remain available.
7. Record the AppImage version, SHA-256 hash, Ubuntu release, FUSE result, and test result with the release.
