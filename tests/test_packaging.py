"""Static and functional checks for Windows packaging inputs."""
import importlib.util
import json
from pathlib import Path
import shutil

import pytest

from pinke import resources

ROOT = Path(__file__).resolve().parents[1]


def _load_packaging_script(filename: str):
    """Load a packaging-side Python script without adding it to the application."""
    path = ROOT / "packaging" / "windows" / filename
    spec = importlib.util.spec_from_file_location(f"pinke_{path.stem}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _write_pyproject(tmp_path: Path, version: str = "0.1.0") -> Path:
    """Create a minimal project file for release-tag validation tests."""
    path = tmp_path / "pyproject.toml"
    path.write_text(f'[project]\nversion = "{version}"\n', encoding="utf-8")
    return path


def test_release_tag_accepts_the_exact_project_version(tmp_path):
    """A matching tag returns the version and succeeds through the CLI."""
    helper = _load_packaging_script("check_release_tag.py")
    pyproject = _write_pyproject(tmp_path)
    assert helper.validate_release_tag("v0.1.0", pyproject) == "0.1.0"
    assert helper.main(["v0.1.0", "--pyproject", str(pyproject)]) == 0


def test_release_tag_rejects_a_different_project_version(tmp_path):
    """A tag for another version cannot produce an official release."""
    helper = _load_packaging_script("check_release_tag.py")
    pyproject = _write_pyproject(tmp_path)
    with pytest.raises(helper.ReleaseTagError, match="does not match expected"):
        helper.validate_release_tag("v0.2.0", pyproject)
    assert helper.main(["v0.2.0", "--pyproject", str(pyproject)]) == 1


@pytest.mark.parametrize("tag", ["0.1.0", "v1.0", "vv0.1.0", "v0.1.0 ", ""])
def test_release_tag_rejects_malformed_tags(tmp_path, tag):
    """Missing prefixes, partial versions, and extra characters are invalid."""
    helper = _load_packaging_script("check_release_tag.py")
    pyproject = _write_pyproject(tmp_path)
    with pytest.raises(helper.ReleaseTagError, match="does not match expected"):
        helper.validate_release_tag(tag, pyproject)


def test_manifest_contains_every_compiled_catalog_and_example(tmp_path):
    """The generated manifest exactly covers all current runtime resource files."""
    generator = _load_packaging_script("generate_manifest.py")
    output = tmp_path / "resources.manifest"
    entries = generator.write_manifest(ROOT, output)
    expected = sorted(
        [
            (Path("pinke") / path.relative_to(ROOT / "src" / "pinke")).as_posix()
            for path in (ROOT / "src" / "pinke" / "locale").rglob("*.mo")
        ]
        + [
            path.relative_to(ROOT).as_posix()
            for path in (ROOT / "examples").rglob("*.pinke")
        ]
    )
    assert entries == expected
    assert json.loads(output.read_text(encoding="utf-8")) == {"resources": expected}


def test_generated_manifest_validates_the_copied_frozen_layout(tmp_path):
    """The generated entries resolve and validate in their frozen destinations."""
    generator = _load_packaging_script("generate_manifest.py")
    entries = generator.write_manifest(ROOT, tmp_path / resources.MANIFEST_FILENAME)
    for entry in entries:
        if entry.startswith("pinke/"):
            source = ROOT / "src" / "pinke" / Path(entry).relative_to("pinke")
        else:
            source = ROOT / entry
        destination = tmp_path / entry
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, destination)
    resources.validate_resource_manifest(tmp_path)


def test_manifest_rejects_missing_project_examples(tmp_path):
    """A template-only resource tree cannot produce a distribution manifest."""
    generator = _load_packaging_script("generate_manifest.py")
    required = [
        "src/pinke/locale/de/LC_MESSAGES/pinke.mo",
        "src/pinke/locale/en/LC_MESSAGES/pinke-bkp.mo",
        "examples/cbs templates/SIA-BKP.pinke",
    ]
    for relative in required:
        path = tmp_path / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"resource")
    with pytest.raises(generator.ManifestError, match="project examples"):
        generator.resource_entries(tmp_path)


def test_inno_setup_is_per_user_x64_and_versioned():
    """The installer script preserves per-user data and produces x64 artifacts."""
    script = (ROOT / "packaging" / "windows" / "pinke.iss").read_text(encoding="utf-8")
    required = [
        "AppId={{d1d51698-f8e4-547b-b7c6-e672692bb0c2}",
        "DefaultDirName={localappdata}\\Programs\\pinke",
        "PrivilegesRequired=lowest",
        "OutputBaseFilename=PinkeSetup-{#AppVersion}-x64",
        "ArchitecturesAllowed=x64",
        "ArchitecturesInstallIn64BitMode=x64",
        "LicenseFile=..\\..\\LICENSE",
        'Name: "{autoprograms}\\pinke\\pinke"',
        'Name: "{autoprograms}\\pinke\\Uninstall pinke"',
        'Source: "..\\..\\dist\\pinke\\*"',
    ]
    for directive in required:
        assert directive in script


def test_build_script_wires_notices_pyinstaller_and_versioned_output():
    """The local build entry point connects every required packaging stage."""
    script = (ROOT / "packaging" / "windows" / "build.ps1").read_text(encoding="utf-8")
    required = [
        "generate_notices.py",
        "requirements.txt",
        '"-m", "PyInstaller"',
        '"/DAppVersion=$Version"',
        '"PinkeSetup-$Version-x64.exe"',
        '"--editable", $Root',
        'Join-Path $PSScriptRoot "pinke.spec"',
        'Join-Path $PSScriptRoot "pinke.iss"',
    ]
    for fragment in required:
        assert fragment in script


def test_notice_generator_includes_installed_license_information():
    """Notices contain identifiable license information for installed packages."""
    generator = _load_packaging_script("generate_notices.py")
    content = generator.generate_notices(["PySide6", "SQLAlchemy"])
    assert "PySide6" in content
    assert "SQLAlchemy" in content
    assert "License metadata:" in content
    assert len(content) > 500


def test_notice_generator_includes_official_spdx_texts():
    """Expression-only Qt wheels still contribute their full license texts."""
    generator = _load_packaging_script("generate_notices.py")
    content = generator.generate_notices(["PySide6"])
    assert "LGPL-3.0-only" in content
    assert "GNU LESSER GENERAL PUBLIC LICENSE" in content
    assert "GNU GENERAL PUBLIC LICENSE" in content


def test_notice_generator_rejects_missing_distributions():
    """A required package cannot silently disappear from the notices."""
    generator = _load_packaging_script("generate_notices.py")
    with pytest.raises(generator.NoticeError, match="not installed"):
        generator.generate_notices(["pinke-dependency-that-does-not-exist"])


def test_packaging_readme_matches_build_and_smoke_commands():
    """The Windows guide documents the actual build, self-test, and warning paths."""
    guide = (ROOT / "packaging" / "windows" / "README.md").read_text(encoding="utf-8")
    required = [
        "build.ps1",
        "-PythonExecutable",
        "-InnoCompiler",
        "PinkeSetup-<version>-x64.exe",
        "--self-test",
        "--profile",
        "SmartScreen",
        "Clean-Windows release checklist",
        "Official GitHub releases",
        "## Versioning",
        "python -m pip install --editable .",
        "src/pinke/__init__.py",
        "smoke.ps1",
        "windows-release.yml",
        "git push origin v0.2.0",
        "sha256sum -c PinkeSetup-<version>-x64.exe.sha256",
        "Before a release is announced",
        "14 days",
        "unins000.exe",
    ]
    for fragment in required:
        assert fragment in guide


def test_windows_workflow_builds_and_uploads_the_installer():
    """The read-only CI workflow uploads only a short-lived test artifact."""
    workflow = (ROOT / ".github" / "workflows" / "windows-installer.yml").read_text(encoding="utf-8")
    required = [
        "pull_request:",
        "push:",
        "branches: [main]",
        "workflow_dispatch:",
        "contents: read",
        "runs-on: windows-latest",
        "INNO_SETUP_VERSION: 6.4.0",
        "GIT_CONFIG_KEY_0: init.defaultObjectFormat",
        "GIT_CONFIG_VALUE_0: sha256",
        "repository: ${{ github.event.pull_request.head.repo.full_name || github.repository }}",
        "ref: ${{ github.event.pull_request.head.ref || github.ref_name }}",
        "fetch-depth: 0",
        'run: git checkout --detach "${{ github.event.pull_request.head.sha || github.sha }}"',
        "actions/setup-python@v5",
        'architecture: "x64"',
        "choco install innosetup",
        "--allow-downgrade",
        ".\\packaging\\windows\\build.ps1",
        ".\\packaging\\windows\\smoke.ps1",
        "actions/upload-artifact@v4",
        "name: pinke-windows-installer-unsigned",
        "retention-days: 14",
        "if-no-files-found: error",
    ]
    for fragment in required:
        assert fragment in workflow
    assert "contents: write" not in workflow
    assert "gh release" not in workflow


def test_windows_release_workflow_validates_the_tag_before_building():
    """The release workflow uses write permissions and validates before packaging."""
    workflow = (ROOT / ".github" / "workflows" / "windows-release.yml").read_text(encoding="utf-8")
    required = [
        "name: Windows release",
        "tags:",
        '- "v*"',
        "contents: write",
        "runs-on: windows-latest",
        "RELEASE_TAG: ${{ github.ref_name }}",
        "GIT_CONFIG_KEY_0: init.defaultObjectFormat",
        "GIT_CONFIG_VALUE_0: sha256",
        "ref: ${{ github.ref }}",
        'run: git checkout --detach "${{ github.sha }}"',
        'architecture: "x64"',
        'python .\\packaging\\windows\\check_release_tag.py "$env:RELEASE_TAG"',
        "choco install innosetup",
        ".\\packaging\\windows\\build.ps1",
        ".\\packaging\\windows\\smoke.ps1",
    ]
    for fragment in required:
        assert fragment in workflow
    assert "contents: read" not in workflow
    assert workflow.index("Validate the release tag") < workflow.index("Build installer")
    assert workflow.index("Build installer") < workflow.index("Test installed artifact")


def test_windows_release_publishes_checksum_only_after_smoke_tests():
    """Release assets are limited to the installer and checksum after validation."""
    workflow = (ROOT / ".github" / "workflows" / "windows-release.yml").read_text(encoding="utf-8")
    required = [
        "- name: Validate the installer version",
        'expected="dist/installer/PinkeSetup-${RELEASE_TAG#v}-x64.exe"',
        'echo "path=$expected" >> "$GITHUB_OUTPUT"',
        "INSTALLER_PATH: ${{ steps.installer.outputs.path }}",
        "- name: Write the SHA-256 checksum",
        'sha256sum "$(basename "$installer")" > "$(basename "$installer").sha256"',
        "- name: Publish unsigned release assets",
        "GH_TOKEN: ${{ github.token }}",
        'checksum="${installer}.sha256"',
        'gh release view "$RELEASE_TAG"',
        'gh release upload "$RELEASE_TAG" "$installer" "$checksum"',
        "--clobber",
        'gh release create "$RELEASE_TAG" "$installer" "$checksum"',
        "--verify-tag",
        "--generate-notes",
    ]
    for fragment in required:
        assert fragment in workflow
    build = workflow.index("- name: Build installer")
    asset = workflow.index("- name: Validate the installer version")
    smoke = workflow.index("- name: Test installed artifact")
    checksum = workflow.index("- name: Write the SHA-256 checksum")
    publish = workflow.index("- name: Publish unsigned release assets")
    tag = workflow.index("- name: Validate the release tag")
    assert tag < build < asset < smoke < checksum < publish


def test_smoke_driver_reinstalls_and_reuses_the_profile():
    """The smoke driver exercises the installed EXE across uninstall and reinstall."""
    script = (ROOT / "packaging" / "windows" / "smoke.ps1").read_text(encoding="utf-8")
    required = [
        "Start-Process",
        "-Wait",
        '"/VERYSILENT"',
        '"--self-test"',
        '"--profile"',
        '"unins000.exe"',
        "if ((Test-Path $ShortcutPath) -or (Test-Path $UninstallShortcutPath))",
        '"pinke.db"',
        "ConvertFrom-Json",
        "Install-Pinke",
        "Invoke-SelfTest",
        "$ProfileDir",
        "$ShortcutPath",
    ]
    for fragment in required:
        assert fragment in script


def test_smoke_driver_rejects_an_installed_version_mismatch():
    """The installed EXE must report the version named by its installer."""
    script = (ROOT / "packaging" / "windows" / "smoke.ps1").read_text(encoding="utf-8")
    required = [
        "$InstallerName = [System.IO.Path]::GetFileName($InstallerPath)",
        "$VersionMatch = [regex]::Match($InstallerName, '^PinkeSetup-(?<version>.+)-x64\\.exe$')",
        "if (-not $VersionMatch.Success)",
        '$ExpectedVersion = $VersionMatch.Groups["version"].Value',
        "if ($Result.version -ne $ExpectedVersion)",
        "does not match installer version",
    ]
    for fragment in required:
        assert fragment in script
    assert script.index("$ExpectedVersion =") < script.index("Push-Location")
    assert script.index("if ($ExitCode -ne 0") < script.index("if ($Result.version -ne $ExpectedVersion)")


def test_pyinstaller_spec_resolves_the_repository_from_its_directory():
    """SPECPATH points to packaging/windows, so one parent reaches the repository."""
    spec = (ROOT / "packaging" / "windows" / "pinke.spec").read_text(encoding="utf-8")
    assert "ROOT = Path(SPECPATH).resolve().parents[1]" in spec
    assert "ROOT = Path(SPECPATH).resolve().parents[2]" not in spec


def test_pyinstaller_spec_includes_pinke_distribution_metadata():
    """Frozen startup can resolve pinke's version from bundled metadata."""
    spec = (ROOT / "packaging" / "windows" / "pinke.spec").read_text(encoding="utf-8")
    assert "from PyInstaller.utils.hooks import copy_metadata" in spec
    assert 'datas += copy_metadata("pinke")' in spec
    assert spec.index('datas += copy_metadata("pinke")') < spec.index("a = Analysis(")
