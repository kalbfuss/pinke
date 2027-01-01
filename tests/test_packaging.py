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
        "unins000.exe",
    ]
    for fragment in required:
        assert fragment in guide


def test_windows_workflow_builds_and_uploads_the_installer():
    """The CI workflow contains every approved trigger and packaging stage."""
    workflow = (ROOT / ".github" / "workflows" / "windows-installer.yml").read_text(encoding="utf-8")
    required = [
        "pull_request:",
        "push:",
        "branches: [main]",
        "workflow_dispatch:",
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
        "retention-days: 14",
        "if-no-files-found: error",
    ]
    for fragment in required:
        assert fragment in workflow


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


def test_pyinstaller_spec_resolves_the_repository_from_its_directory():
    """SPECPATH points to packaging/windows, so one parent reaches the repository."""
    spec = (ROOT / "packaging" / "windows" / "pinke.spec").read_text(encoding="utf-8")
    assert "ROOT = Path(SPECPATH).resolve().parents[1]" in spec
    assert "ROOT = Path(SPECPATH).resolve().parents[2]" not in spec
