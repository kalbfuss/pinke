"""Functional packaging smoke tests for source and frozen pinke executables."""
from __future__ import annotations

import json
import os
import tempfile
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication

from pinke import __version__
from pinke.app import MainWindow
from pinke.cbs import leaf_entry_codes
from pinke.i18n import ENGLISH, GERMAN, available_languages, set_language
from pinke.portability import read_container, write_container
from pinke.resources import is_frozen, validate_resource_manifest
from pinke.storage import Storage
from pinke.storage_portability import EXAMPLES_FOLDER_NAME

MARKER_PROJECT_NAME = "__pinke_packaging_smoke__"
"""Isolated marker project used to make repeated self-tests idempotent."""
MARKER_TOTAL = 100.0
"""Expected total of two items at 50 currency units in the marker project."""
PROFILE_MARKER = ".pinke-self-test"
"""Marker that prevents the self-test from reusing an unrelated user profile."""


@contextmanager
def _profile(profile_path: str | Path | None) -> Iterator[Path]:
    """Yield an explicit persistent profile or a cleaned temporary profile."""
    if profile_path is not None:
        root = Path(profile_path)
        marker = root / PROFILE_MARKER
        if root.is_dir() and any(root.iterdir()) and not marker.is_file():
            raise RuntimeError(f"Refusing to reuse an unmarked profile: {root}")
        root.mkdir(parents=True, exist_ok=True)
        marker.touch()
        yield root
        return
    with tempfile.TemporaryDirectory(prefix="pinke-self-test-") as directory:
        yield Path(directory)


def _create_window(profile: Path) -> MainWindow:
    """Create a main window with isolated database and INI settings."""
    settings = QSettings(str(profile / "settings.ini"), QSettings.IniFormat)
    window = MainWindow(str(profile / "pinke.db"), settings=settings)
    window.show()
    return window


def _verify_bundled_data(storage: Storage) -> dict[str, int]:
    """Verify built-in data and example imports through the public storage API."""
    builtins = [template for template in storage.list_templates() if template.is_builtin]
    if len(builtins) != 1:
        raise RuntimeError(f"Expected one built-in template, found {len(builtins)}")
    if not storage.entries_for_template(builtins[0].id):
        raise RuntimeError("The built-in template has no entries")
    example_projects = [
        project for project in storage.list_projects() if project.name != MARKER_PROJECT_NAME
    ]
    if not example_projects:
        raise RuntimeError("No bundled example projects were imported")
    project_folders = {folder.name for folder in storage.list_folders("project")}
    template_folders = {folder.name for folder in storage.list_folders("template")}
    if EXAMPLES_FOLDER_NAME not in project_folders or EXAMPLES_FOLDER_NAME not in template_folders:
        raise RuntimeError("The Examples folders were not imported")
    return {
        "builtin_templates": len(builtins),
        "example_projects": len(example_projects),
        "example_project_folders": len(project_folders),
        "example_template_folders": len(template_folders),
    }


def _verify_languages(window: MainWindow) -> dict[str, str]:
    """Verify compiled catalogs by retranslating the actual main window."""
    languages = available_languages()
    if ENGLISH not in languages or GERMAN not in languages:
        raise RuntimeError(f"Missing packaged languages: {languages}")
    set_language(GERMAN)
    window.retranslate()
    german = window.tabs.tabText(0)
    if german != "Projekte":
        raise RuntimeError(f"German catalog was not loaded: {german!r}")
    set_language(ENGLISH)
    window.retranslate()
    english = window.tabs.tabText(0)
    if english != "Projects":
        raise RuntimeError(f"English source fallback failed: {english!r}")
    return {"german": german, "english": english}


def _verify_marker_project(storage: Storage) -> dict[str, float | int | str]:
    """Create or reuse the marker project and verify its computed total."""
    markers = [project for project in storage.list_projects() if project.name == MARKER_PROJECT_NAME]
    if len(markers) > 1:
        raise RuntimeError("The marker project is duplicated")
    if markers:
        project = markers[0]
    else:
        project = storage.create_project(MARKER_PROJECT_NAME)
    items = storage.line_items_for_project(project.id)
    if not items:
        builtin = next(template for template in storage.list_templates() if template.is_builtin)
        codes = sorted(leaf_entry_codes(storage.entries_for_template(builtin.id)))
        if not codes:
            raise RuntimeError("The built-in template has no leaf CBS code")
        storage.add_line_item(project.id, "Packaging smoke item", 2.0, 50.0, codes[0])
    total = storage.project_total(project.id)
    if abs(total - MARKER_TOTAL) > 0.000001:
        raise RuntimeError(f"Unexpected marker total: {total}")
    return {"project_id": project.id, "project": project.name, "total": total}


def _verify_import_with_spaces(
    storage: Storage, profile: Path, project_id: int
) -> dict[str, float | int | str]:
    """Round-trip a real project container through a path containing spaces."""
    project = storage.get_project(project_id)
    if project is None:
        raise RuntimeError("The marker project disappeared before the import check")
    package = storage.build_project_export(project_id, include_template=True)
    path = profile / "import paths" / "marker project.pinke"
    path.parent.mkdir(parents=True, exist_ok=True)
    write_container(path, package)
    imported = read_container(path, expected_kind="project")
    storage.inspect_portability_import(
        imported,
        expected_kind="project",
        target_folder_id=project.folder_id,
    )
    applied = storage.apply_portability_import(
        imported,
        expected_kind="project",
        target_folder_id=project.folder_id,
    )
    total = storage.project_total(project_id)
    if applied.object_uuid != project.uuid or abs(total - MARKER_TOTAL) > 0.000001:
        raise RuntimeError("The spaced-path import changed the marker project unexpectedly")
    return {"path": str(path), "action": applied.action, "total": total}


def _run_checks(profile: Path, checks: dict) -> None:
    """Run fresh-profile checks and verify the same data after a restart."""
    window = _create_window(profile)
    checks["bundled_resources"] = _verify_bundled_data(window.storage)
    checks["languages"] = _verify_languages(window)
    checks["marker"] = _verify_marker_project(window.storage)
    checks["import_with_spaces"] = _verify_import_with_spaces(
        window.storage, profile, checks["marker"]["project_id"]
    )
    window.close()

    window = _create_window(profile)
    checks["bundled_resources_after_restart"] = _verify_bundled_data(window.storage)
    marker = _verify_marker_project(window.storage)
    marker["restart_verified"] = True
    checks["persistence"] = marker
    window.close()


def _write_result(result_path: str | Path, result: dict) -> None:
    """Write a machine-readable self-test result, creating parent directories."""
    path = Path(result_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def run_self_test(
    result_path: str | Path,
    profile_path: str | Path | None = None,
    qt_argv: list[str] | None = None,
) -> int:
    """Run packaging checks and return zero only when every check passes."""
    result: dict = {"status": "running", "version": __version__, "checks": {}}
    exit_code = 1
    try:
        os.environ["QT_QPA_PLATFORM"] = "offscreen"
        application = QApplication.instance() or QApplication(
            ["pinke", *(qt_argv or []), "-platform", "offscreen"]
        )
        application.setApplicationName("pinke")
        if is_frozen():
            validate_resource_manifest()
        with _profile(profile_path) as profile:
            result["profile"] = str(profile)
            _run_checks(profile, result["checks"])
        result["status"] = "passed"
        exit_code = 0
    except Exception as error:
        result["status"] = "failed"
        result["error"] = f"{type(error).__name__}: {error}"
    _write_result(result_path, result)
    return exit_code
