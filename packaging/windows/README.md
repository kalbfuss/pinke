# Windows packaging

## Prerequisites

- Windows 10 or Windows 11, x64
- Python 3.12 x64 available as `python`, or an explicit `-PythonExecutable` path
- Inno Setup 6 or 7 with `ISCC.exe`; pass `-InnoCompiler` when it is not on `PATH`

The build uses the exact PyInstaller version in `requirements.txt`. It creates an isolated environment under `build/packaging-venv` and leaves the normal development environment unchanged.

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

The produced installer is **not code-signed**. Windows SmartScreen can therefore show a warning. Verify that the artifact came from the expected build and compare its hash before installation. Do not bypass SmartScreen for files from untrusted sources. Code signing is a separate release step.

## Clean-Windows release checklist

CI builds and tests the installed executable, but the build runner already contains Python. Before a release, also use a clean Windows 10 or Windows 11 x64 virtual machine with no Python and no source checkout:

1. Create a snapshot and install the generated setup from the Start menu shortcut.
2. Confirm the project list, built-in template, and example projects appear.
3. Switch between German and English and verify the visible interface changes.
4. Create a project with a line item, verify its total, and restart pinke.
5. Uninstall and reinstall; confirm program files and shortcuts are removed or recreated while the project and settings remain.
6. Record the installer version, SHA-256 hash, Windows build, and test result with the release.
