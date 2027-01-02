# Design

## Context

Generic manifest, notice, license, and requirement files currently live under `packaging/windows`, although most are platform-neutral. Linux already has desktop and MIME definitions but no icon, build script, PyInstaller spec, or AppImage workflow. The current tag workflow builds and publishes only Windows assets directly. See `proposal.md` for scope and the new capability spec for required behavior.

## Goals / Non-Goals

**Goals:**
- Share generic packaging inputs without duplicating them.
- Produce and functionally test an Ubuntu 22.04 x86_64 AppImage on every version tag.
- Publish Windows and Linux assets together only after both platforms pass.
- Preserve the existing Windows build and per-user data behavior.

**Non-Goals:**
- No ARM build, automatic user-side updates, AppImageUpdate, GPG signing, or automatic system-wide desktop integration.
- No application runtime dependency or database schema change.
- No release tag or publication during implementation.

## Decisions

### Create a shared packaging directory
Move the generic manifest generator, notice generator, license texts, and PyInstaller requirements into `packaging/shared`. Update the Windows build, spec, documentation, and test loader to use them. Linux will use the same files. Importing Linux build logic from a directory named `windows` was rejected because it would create confusing ownership and encourage divergence.

### Use an explicit Linux AppDir build
`packaging/linux/build.sh` will create an isolated build venv, reinstall pinke, install the shared pinned PyInstaller requirement, generate notices, and invoke a Linux spec. The spec will include resources, notices, and `copy_metadata("pinke")`.

The staged AppDir will contain the complete onedir under `usr/lib/pinke`, a small `AppRun` shell entry point, the existing desktop/MIME files, and a new application icon at standard paths. `AppRun` will resolve its own directory and use `exec ... "$@"` so import paths remain single unchanged arguments. A generated-file ignore exception will be added for the Linux spec.

### Pin and verify appimagetool
The build will download one official appimagetool release, require an exact version and SHA-256 match, and only then execute it. It will support `--appimage-extract-and-run` when FUSE is unavailable. Direct `curl | bash` installation and unpinned latest downloads are rejected. A separate `linuxdeploy` stage is deferred unless the native dependency audit shows it is necessary; PyInstaller already supplies the application runtime.

### Test arguments and the installed artifact separately
A functional AppRun test will use a stub executable to prove that a path containing spaces arrives as one argument. The packaged self-test will exercise real import behavior with a real `.pinke` file whose name contains spaces, alongside resources, languages, totals, restart persistence, and version reporting. `smoke.sh` will compare the JSON version with the exact AppImage filename and use isolated XDG/profile directories.

### Centralize release publication
Rename the tag workflow to `release.yml`. Parallel Windows and Linux jobs will each validate, build, test, and upload short-lived platform artifacts. A central `publish-release` job with `needs` on both will download them, generate checksums for the exact uploaded bytes, and create or update one GitHub Release with four managed assets. Build jobs receive read permission; only the publish job receives `contents: write`.

Manual dispatch is also allowed for pre-release validation. The publish job runs only when the ref is a version tag, so a manual main-branch run tests both packages without creating or updating a release.

Independent publishing workflows were rejected because they can race to create the same release and can leave a partial release when the other platform fails.

## Risks / Trade-offs

- [A newer build host raises the glibc requirement] → Build on Ubuntu 22.04 and test clean Ubuntu 22.04 and 24.04 machines before announcing a release.
- [Native Qt/X11/GL dependencies are incomplete] → Audit with `ldd`, make required build packages explicit, and require clean-machine smoke tests rather than relying only on offscreen source tests.
- [FUSE is unavailable] → Use and document `--appimage-extract-and-run` in CI and user documentation.
- [The AppImage tool download is altered] → Pin its version and verify SHA-256 before execution.
- [Shared-file moves regress Windows] → Require the existing Windows installer workflow to pass before merging and again after the release refactor.
- [One platform fails during a tag release] → The central publish job has `needs` on both and cannot create or update assets unless both succeed.

## Migration Plan

Land shared-file moves together with their Windows reference updates and tests. Keep the current version unchanged. Do not push a tag during implementation; the next valid tag uses the central release workflow. Rollback is a revert of the change while leaving existing releases and tags intact.
