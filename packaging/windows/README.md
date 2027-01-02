# Windows packaging

## Prerequisites

- Windows 10 or Windows 11, x64
- Python 3.12 x64 available as `python`, or an explicit `-PythonExecutable` path
- Inno Setup 6 or 7 with `ISCC.exe`; pass `-InnoCompiler` when it is not on `PATH`

The build uses the exact PyInstaller version in `packaging/shared/requirements.txt`. Generic manifest, notice, requirement, and license inputs are shared with Linux from `packaging/shared`. The build creates an isolated environment under `build/packaging-venv` and leaves the normal development environment unchanged.

## Build locally

```powershell
cd C:\path\to\pinke
.\packaging\windows\build.ps1
```

If Python or Inno Setup is not on `PATH`:

```powershell
.\packaging\windows\build.ps1 `
  -PythonExecutable "C:\Tools\Python312\python.exe" `
  -InnoCompiler "C:\Program Files (x86)\Inno Setup 6\ISCC.exe"
```

The script generates the resource manifest and third-party notices, builds the onedir application, and compiles the installer. The resulting file is:

```text
dist\installer\PinkeSetup-<version>-x64.exe
```

## Versioning

`pyproject.toml` is the only version file to edit. `pinke.__version__` reads the installed distribution metadata; `src/pinke/__init__.py` contains no second version constant. After changing the version in a development checkout, reinstall the editable package so its metadata is refreshed:

```powershell
python -m pip install --editable .
```

The Windows build performs this reinstall automatically. The packaged self-test reports the running version, and `smoke.ps1` compares it with the version in the installer filename.

## Official GitHub releases

The development workflow in `.github/workflows/windows-installer.yml` creates an unsigned test artifact for 14 days. It does not create a tag or GitHub Release. Official packages are published by `.github/workflows/release.yml` for every `v*` tag. Windows and Linux build and test in parallel with read-only permissions; only the central `publish-release` job receives `contents: write` and runs after both platforms succeed. A manual dispatch on `main` builds and tests both packages but skips publication.

The tag must be exactly `v` followed by the project version in `pyproject.toml`. For example, after committing version `0.2.0`:

```bash
git tag v0.2.0
git push origin v0.2.0
```

Use protected tags and review the tag before pushing it. Both platform jobs stop before building when the tag and project version differ. After both platform builds and packaged smoke tests succeed, the central job downloads the exact tested artifacts, generates their checksums, and creates the matching GitHub Release or updates its managed assets. A failed build or smoke test publishes nothing.

Download official packages from the GitHub Release, not from a development run. Each release manages exactly four assets: `PinkeSetup-<version>-x64.exe`, `PinkeSetup-<version>-x64.exe.sha256`, `Pinke-<version>-x86_64.AppImage`, and `Pinke-<version>-x86_64.AppImage.sha256`. See `packaging/linux/README.md` for AppImage execution and validation. Verify the downloaded Windows files in Git Bash:

```bash
sha256sum -c PinkeSetup-<version>-x64.exe.sha256
```

## Install and remove

Run the generated setup and follow the instructions. Installation is per user and does not require administrator rights. pinke is added to the Start menu; a desktop shortcut is optional. The uninstaller removes program files and shortcuts but preserves the per-user SQLite database and settings.

For a silent per-user installation:

```powershell
& ".\dist\installer\PinkeSetup-<version>-x64.exe" /VERYSILENT /SUPPRESSMSGBOXES /NORESTART
```

The default installation directory is `%LOCALAPPDATA%\Programs\pinke`. Its `unins000.exe` accepts the same silent flags for removal.

## Packaged self-test

The installed executable can validate resources, languages, example imports, project totals, and restart persistence without desktop automation:

```powershell
& "$env:LOCALAPPDATA\Programs\pinke\pinke.exe" `
  --self-test "$env:TEMP\pinke-smoke.json" `
  --profile "$env:TEMP\pinke-smoke-profile"
Get-Content "$env:TEMP\pinke-smoke.json"
```

The command exits nonzero on failure. Reusing the same profile is intentional and idempotent; omitting `--profile` creates and removes a temporary profile.

## Unsigned artifact warning

Installers from both workflows are currently **not code-signed**. Windows SmartScreen can therefore show a warning, including for an official release. Verify that the installer came from the expected GitHub Release and compare its SHA-256 checksum before installation. Do not bypass SmartScreen for files from untrusted sources. Code signing requires a separate provider integration.

## Clean-Windows release checklist

CI builds and tests the installed executable, but the build runner already contains Python. Before a release is announced, also test the exact release asset on a clean Windows 10 or Windows 11 x64 virtual machine with no Python and no source checkout:

1. Create a snapshot and install the generated setup from the Start menu shortcut.
2. Confirm the project list, built-in template, and example projects appear.
3. Switch between German and English and verify the visible interface changes.
4. Create a project with a line item, verify its total, and restart pinke.
5. Uninstall and reinstall; confirm program files and shortcuts are removed or recreated while the project and settings remain.
6. Record the installer version, SHA-256 hash, Windows build, and test result with the release.
