"""Static and functional checks for packaging inputs."""
import importlib.util
import json
from pathlib import Path
import shutil

import pytest

from pinke import resources

ROOT = Path(__file__).resolve().parents[1]


def _load_packaging_script(filename: str, directory: str = "windows"):
    """Load a packaging-side Python script without adding it to the application."""
    path = ROOT / "packaging" / directory / filename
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
    generator = _load_packaging_script("generate_manifest.py", "shared")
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
    generator = _load_packaging_script("generate_manifest.py", "shared")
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
    generator = _load_packaging_script("generate_manifest.py", "shared")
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
        'Join-Path $SharedDir "requirements.txt"',
        'Join-Path $SharedDir "generate_notices.py"',
        'Join-Path $PSScriptRoot "pinke.spec"',
        'Join-Path $PSScriptRoot "pinke.iss"',
    ]
    for fragment in required:
        assert fragment in script


def test_notice_generator_includes_installed_license_information():
    """Notices contain identifiable license information for installed packages."""
    generator = _load_packaging_script("generate_notices.py", "shared")
    content = generator.generate_notices(["PySide6", "SQLAlchemy"])
    assert "PySide6" in content
    assert "SQLAlchemy" in content
    assert "License metadata:" in content
    assert len(content) > 500


def test_notice_generator_includes_official_spdx_texts():
    """Expression-only Qt wheels still contribute their full license texts."""
    generator = _load_packaging_script("generate_notices.py", "shared")
    content = generator.generate_notices(["PySide6"])
    assert "LGPL-3.0-only" in content
    assert "GNU LESSER GENERAL PUBLIC LICENSE" in content
    assert "GNU GENERAL PUBLIC LICENSE" in content


def test_notice_generator_rejects_missing_distributions():
    """A required package cannot silently disappear from the notices."""
    generator = _load_packaging_script("generate_notices.py", "shared")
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
        "release.yml",
        "publish-release",
        "Pinke-<version>-x86_64.AppImage",
        "Pinke-<version>-x86_64.AppImage.sha256",
        "manual dispatch on `main`",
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


def test_release_workflow_builds_both_platforms_before_central_publish():
    """Parallel read-only builds feed one tag-only central publication job."""
    workflow_path = ROOT / ".github" / "workflows" / "release.yml"
    workflow = workflow_path.read_text(encoding="utf-8")
    required = [
        "name: Release",
        "workflow_dispatch:",
        "tags:",
        '- "v*"',
        "permissions:\n  contents: read",
        "  windows-release:",
        "  linux-release:",
        "  publish-release:",
        "needs: [windows-release, linux-release]",
        "if: startsWith(github.ref, 'refs/tags/v')",
        "runs-on: windows-latest",
        "runs-on: ubuntu-22.04",
        "RELEASE_TAG: ${{ github.ref_name }}",
        "GIT_CONFIG_KEY_0: init.defaultObjectFormat",
        "GIT_CONFIG_VALUE_0: sha256",
        "ref: ${{ github.ref }}",
        'run: git checkout --detach "${{ github.sha }}"',
        'architecture: "x64"',
        "name: pinke-windows-release",
        "name: pinke-linux-release",
        "retention-days: 1",
    ]
    for fragment in required:
        assert fragment in workflow
    assert not (ROOT / ".github" / "workflows" / "windows-release.yml").exists()
    assert workflow.count("contents: write") == 1
    assert workflow.count("retention-days: 1") == 2
    windows_start = workflow.index("  windows-release:")
    linux_start = workflow.index("  linux-release:")
    publish_start = workflow.index("  publish-release:")
    windows = workflow[windows_start:linux_start]
    linux = workflow[linux_start:publish_start]
    for section in (windows, linux):
        assert "contents: read" in section
        assert "contents: write" not in section
        assert "gh release" not in section
        assert ".sha256" not in section
        assert section.index("Validate the release tag") < section.index("Build ")
        assert section.index("Build ") < section.index("Test ")
        assert section.index("Test ") < section.index("Upload the ")
    assert workflow.index("contents: write") > publish_start


def test_central_release_publishes_exactly_four_validated_assets():
    """Only the publish job downloads both artifacts, checksums them, and uploads four files."""
    workflow = (ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
    publish_start = workflow.index("  publish-release:")
    publish = workflow[publish_start:]
    required = [
        "actions/download-artifact@v4",
        'windows="release/windows/PinkeSetup-${version}-x64.exe"',
        'linux="release/linux/Pinke-${version}-x86_64.AppImage"',
        'assets=("$windows" "${windows}.sha256" "$linux" "${linux}.sha256")',
        "- name: Write both SHA-256 checksums",
        'sha256sum "$(basename "$windows")" > "$(basename "$windows").sha256"',
        'sha256sum "$(basename "$linux")" > "$(basename "$linux").sha256"',
        "- name: Publish unsigned release assets",
        "GH_TOKEN: ${{ github.token }}",
        'gh release view "$RELEASE_TAG"',
        'gh release upload "$RELEASE_TAG" "${assets[@]}"',
        "--clobber",
        'gh release create "$RELEASE_TAG" "${assets[@]}"',
        "--verify-tag",
        "--generate-notes",
    ]
    for fragment in required:
        assert fragment in publish
    assert publish.count("actions/download-artifact@v4") == 2
    assert publish.count("sha256sum ") == 2
    assert publish.index("Download the Windows") < publish.index("Download the Linux")
    assert publish.index("Download the Linux") < publish.index("Validate the exact")
    assert publish.index("Validate the exact") < publish.index("Write both SHA-256")
    assert publish.index("Write both SHA-256") < publish.index("Publish unsigned")
    assert "gh release" not in workflow[:publish_start]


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
    assert 'sys.path.insert(0, str(ROOT / "packaging" / "shared"))' in spec


def test_pyinstaller_spec_includes_pinke_distribution_metadata():
    """Frozen startup can resolve pinke's version from bundled metadata."""
    spec = (ROOT / "packaging" / "windows" / "pinke.spec").read_text(encoding="utf-8")
    assert "from PyInstaller.utils.hooks import copy_metadata" in spec
    assert 'datas += copy_metadata("pinke")' in spec
    assert spec.index('datas += copy_metadata("pinke")') < spec.index("a = Analysis(")
