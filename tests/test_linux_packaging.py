"""Functional and static checks for Linux AppImage packaging."""
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
LINUX = ROOT / "packaging" / "linux"


def _run_script(script: Path, *arguments: object, env: dict[str, str] | None = None):
    """Run a packaging script and return its completed process."""
    return subprocess.run(
        [str(script), *(str(argument) for argument in arguments)],
        check=True,
        capture_output=True,
        text=True,
        env=env,
    )


def test_appdir_staging_preserves_onedir_and_standard_resources(tmp_path):
    """Staging creates a complete AppDir with desktop and MIME resources."""
    source = tmp_path / "onedir"
    source.mkdir()
    executable = source / "pinke"
    executable.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    executable.chmod(0o755)
    (source / "resources.manifest").write_text("{}\n", encoding="utf-8")
    appdir = tmp_path / "Pinke AppDir"

    _run_script(LINUX / "stage_appdir.sh", source, appdir)

    assert (appdir / "usr/lib/pinke/pinke").is_file()
    assert (appdir / "usr/lib/pinke/resources.manifest").is_file()
    assert (appdir / "AppRun").stat().st_mode & 0o111
    assert (appdir / "pinke.desktop").is_file()
    assert (appdir / "pinke.svg").is_file()
    assert (appdir / "usr/share/applications/pinke.desktop").is_file()
    assert (appdir / "usr/share/mime/packages/pinke-mime.xml").is_file()
    assert (appdir / "usr/share/icons/hicolor/scalable/apps/pinke.svg").is_file()
    assert "Icon=pinke" in (appdir / "pinke.desktop").read_text(encoding="utf-8")


def test_apprun_forwards_an_import_path_with_spaces_as_one_argument(tmp_path):
    """AppRun preserves every argument boundary through the staged entry point."""
    source = tmp_path / "onedir"
    source.mkdir()
    output = tmp_path / "arguments.txt"
    executable = source / "pinke"
    executable.write_text(
        "#!/bin/sh\n"
        "printf '%s\\n' \"$#\" > \"$PINKE_TEST_OUTPUT\"\n"
        "for argument in \"$@\"; do printf '%s\\n' \"$argument\" >> \"$PINKE_TEST_OUTPUT\"; done\n",
        encoding="utf-8",
    )
    executable.chmod(0o755)
    appdir = tmp_path / "App Dir"
    _run_script(LINUX / "stage_appdir.sh", source, appdir)
    import_path = tmp_path / "project exports" / "example project.pinke"
    env = os.environ.copy()
    env["PINKE_TEST_OUTPUT"] = str(output)

    _run_script(appdir / "AppRun", "--import", import_path, "two words", env=env)

    assert output.read_text(encoding="utf-8").splitlines() == [
        "3",
        "--import",
        str(import_path),
        "two words",
    ]


def test_linux_spec_uses_shared_inputs_and_distribution_metadata():
    """The Linux frozen build includes shared resources and package metadata."""
    spec = (LINUX / "pinke.spec").read_text(encoding="utf-8")
    assert "ROOT = Path(SPECPATH).resolve().parents[1]" in spec
    assert 'sys.path.insert(0, str(ROOT / "packaging" / "shared"))' in spec
    assert "from PyInstaller.utils.hooks import copy_metadata" in spec
    assert 'datas += copy_metadata("pinke")' in spec
    assert spec.index('datas += copy_metadata("pinke")') < spec.index("a = Analysis(")
    assert '!packaging/linux/pinke.spec' in (ROOT / ".gitignore").read_text(encoding="utf-8")


def test_linux_build_uses_an_isolated_shared_packaging_toolchain():
    """The build wires the isolated environment, notices, metadata, and AppDir."""
    script = (LINUX / "build.sh").read_text(encoding="utf-8")
    required = [
        '"$PYTHON_EXECUTABLE" -m venv "$VENV_DIR"',
        '"$VENV_PYTHON" -m pip install --editable "$ROOT"',
        '"$VENV_PYTHON" -m pip install -r "$SHARED_DIR/requirements.txt"',
        '"$VENV_PYTHON" "$SHARED_DIR/generate_notices.py"',
        'from importlib.metadata import version; print(version("pinke"))',
        '"$VENV_PYTHON" -m PyInstaller',
        '"$SCRIPT_DIR/stage_appdir.sh" "$ONEDIR_DIR" "$APP_DIR"',
        'OUTPUT="$DIST_DIR/Pinke-${Version}-x86_64.AppImage"',
    ]
    for fragment in required:
        assert fragment in script


def test_linux_build_verifies_the_pinned_appimagetool_before_execution():
    """Only the exact official tool with the expected digest can be executed."""
    script = (LINUX / "build.sh").read_text(encoding="utf-8")
    required = [
        'APPIMAGETOOL_VERSION="1.9.1"',
        'APPIMAGETOOL_SHA256="ed4ce84f0d9caff66f50bcca6ff6f35aae54ce8135408b3fa33abfc3cb384eb0"',
        'releases/download/${APPIMAGETOOL_VERSION}/appimagetool-x86_64.AppImage',
        "sha256sum --check --status",
        "refusing to execute the download",
        "--appimage-extract-and-run",
        'run_appimagetool "$APP_DIR" "$OUTPUT"',
    ]
    for fragment in required:
        assert fragment in script
    assert script.index("curl ") < script.index("sha256sum --check --status")
    assert script.index("sha256sum --check --status") < script.index("run_appimagetool()")
    assert "releases/download/continuous" not in script
    assert "releases/latest" not in script
    assert "| bash\n" not in script
    assert "| sh\n" not in script


def _write_appimage_stub(path: Path) -> None:
    """Create an executable AppImage stand-in that writes controlled JSON results."""
    path.write_text(
        "#!/usr/bin/env python3\n"
        '"""Record smoke invocations and emit controlled packaged-test results."""\n'
        "import json\n"
        "import os\n"
        "from pathlib import Path\n"
        "import sys\n"
        "log_entry = {\n"
        "    'argv': sys.argv[1:],\n"
        "    'home': os.environ.get('HOME'),\n"
        "    'config': os.environ.get('XDG_CONFIG_HOME'),\n"
        "    'data': os.environ.get('XDG_DATA_HOME'),\n"
        "    'cache': os.environ.get('XDG_CACHE_HOME'),\n"
        "    'runtime': os.environ.get('XDG_RUNTIME_DIR'),\n"
        "}\n"
        "with Path(os.environ['PINKE_STUB_LOG']).open('a', encoding='utf-8') as stream:\n"
        "    stream.write(json.dumps(log_entry) + '\\n')\n"
        "result_path = Path(sys.argv[sys.argv.index('--self-test') + 1])\n"
        "result = {\n"
        "    'status': os.environ.get('PINKE_STUB_STATUS', 'passed'),\n"
        "    'version': os.environ.get('PINKE_STUB_VERSION', '1.2.3'),\n"
        "    'checks': {\n"
        "        'bundled_resources': {},\n"
        "        'languages': {},\n"
        "        'marker': {},\n"
        "        'import_with_spaces': {'path': '/tmp/import path/marker.project.pinke'},\n"
        "        'persistence': {'restart_verified': True},\n"
        "    },\n"
        "}\n"
        "result_path.write_text(json.dumps(result), encoding='utf-8')\n"
        "raise SystemExit(int(os.environ.get('PINKE_STUB_EXIT', '0')))\n",
        encoding="utf-8",
    )
    path.chmod(0o755)


def _run_smoke(
    appimage: Path,
    smoke_dir: Path,
    log: Path,
    extra_env: dict[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    """Run the Linux smoke driver against a controlled AppImage stand-in."""
    env = os.environ.copy()
    env.update(
        {
            "PYTHON_EXECUTABLE": sys.executable,
            "PINKE_SMOKE_DIR": str(smoke_dir),
            "PINKE_STUB_LOG": str(log),
        }
    )
    env.update(extra_env or {})
    return subprocess.run(
        [str(LINUX / "smoke.sh"), str(appimage)],
        capture_output=True,
        text=True,
        env=env,
    )


def test_linux_smoke_script_wires_isolated_profiles_and_result_gates():
    """The smoke driver contains both runs and all publication-blocking gates."""
    script = (LINUX / "smoke.sh").read_text(encoding="utf-8")
    required = [
        "^Pinke-(.+)-x86_64\\.AppImage$",
        "XDG_CONFIG_HOME",
        "XDG_DATA_HOME",
        "XDG_CACHE_HOME",
        "XDG_RUNTIME_DIR",
        "--appimage-extract-and-run",
        'run_self_test "$FIRST_RESULT"',
        'run_self_test "$SECOND_RESULT"',
        'result.get("status") != "passed"',
        'result.get("version") != expected_version',
        'checks["persistence"].get("restart_verified") is not True',
    ]
    for fragment in required:
        assert fragment in script


def test_linux_smoke_runs_twice_with_isolated_xdg_and_a_reused_profile(tmp_path):
    """Two packaged runs share only the intentional profile and isolated XDG tree."""
    appimage = tmp_path / "Pinke-1.2.3-x86_64.AppImage"
    _write_appimage_stub(appimage)
    smoke_dir = tmp_path / "smoke state"
    log = tmp_path / "invocations.jsonl"

    completed = _run_smoke(appimage, smoke_dir, log)

    assert completed.returncode == 0, completed.stderr
    assert "AppImage smoke tests passed for version 1.2.3" in completed.stdout
    invocations = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]
    assert len(invocations) == 2
    first, second = invocations
    assert first["argv"][0] == second["argv"][0] == "--appimage-extract-and-run"
    assert first["argv"][1] == second["argv"][1] == "--self-test"
    assert first["argv"][2] != second["argv"][2]
    assert first["argv"][3] == second["argv"][3] == "--profile"
    assert first["argv"][4] == second["argv"][4] == str(smoke_dir / "profile")
    for invocation in invocations:
        assert Path(invocation["argv"][2]).parent == smoke_dir
        for key in ("home", "config", "data", "cache", "runtime"):
            assert Path(invocation[key]).is_relative_to(smoke_dir)


@pytest.mark.parametrize(
    ("filename", "status", "version", "exit_code", "message"),
    [
        ("Pinke-1.2.3-x86_64.AppImage", "failed", "1.2.3", 0, "status"),
        ("Pinke-1.2.3-x86_64.AppImage", "passed", "9.9.9", 0, "does not match"),
        ("Pinke-1.2.3-x86_64.AppImage", "passed", "1.2.3", 1, "self-test failed"),
        ("Pinke-1.2.3-x86_64.AppImage.extra", "passed", "1.2.3", 0, "filename"),
    ],
)
def test_linux_smoke_rejects_failed_or_mismatched_packages(
    tmp_path, filename, status, version, exit_code, message
):
    """Failed processes, failed JSON, version mismatches, and bad names block release."""
    appimage = tmp_path / filename
    _write_appimage_stub(appimage)
    log = tmp_path / "invocations.jsonl"

    completed = _run_smoke(
        appimage,
        tmp_path / "smoke",
        log,
        {
            "PINKE_STUB_STATUS": status,
            "PINKE_STUB_VERSION": version,
            "PINKE_STUB_EXIT": str(exit_code),
        },
    )

    assert completed.returncode != 0
    assert message in completed.stderr.lower()


def test_linux_readme_matches_build_run_smoke_and_release_behavior():
    """The Linux guide documents the actual commands, assets, and runtime constraints."""
    guide = (LINUX / "README.md").read_text(encoding="utf-8")
    required = [
        "Ubuntu 22.04 x86_64",
        "Ubuntu 22.04 and 24.04",
        "packaging/shared",
        "`appimagetool` **1.9.1**",
        "./packaging/linux/build.sh",
        "dist/Pinke-<version>-x86_64.AppImage",
        "--appimage-extract-and-run",
        '--import "/path/with spaces/project export.pinke"',
        "./packaging/linux/smoke.sh dist/Pinke-<version>-x86_64.AppImage",
        "build/linux/smoke",
        "release.yml",
        "publish-release",
        "contents: write",
        "manual dispatch on `main`",
        "PinkeSetup-<version>-x64.exe",
        "PinkeSetup-<version>-x64.exe.sha256",
        "Pinke-<version>-x86_64.AppImage.sha256",
        "sha256sum -c Pinke-<version>-x86_64.AppImage.sha256",
        "## Optional desktop integration",
        "Exec=pinke --import %f",
        "## Clean-Linux release checklist",
        "does not install automatic updates",
    ]
    for fragment in required:
        assert fragment in guide
