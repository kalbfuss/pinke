"""Functional tests for the isolated packaging self-test."""
import json
from pathlib import Path

from pinke import __version__, packaging_smoke
from pinke.packaging_smoke import MARKER_PROJECT_NAME, MARKER_TOTAL, run_self_test
from pinke.resources import ResourceError
from pinke.storage import Storage


def _read_result(path):
    """Read a JSON self-test result from disk."""
    return json.loads(path.read_text(encoding="utf-8"))


def test_self_test_passes_and_reuses_the_same_profile(tmp_path, qapp):
    """A fresh profile passes all checks and a repeated run stays idempotent."""
    profile = tmp_path / "profile"
    first_result = tmp_path / "first.json"
    assert run_self_test(first_result, profile, ["-platform", "offscreen"]) == 0
    first = _read_result(first_result)
    assert first["status"] == "passed"
    assert first["version"] == __version__
    assert first["checks"]["languages"] == {"german": "Projekte", "english": "Projects"}
    assert first["checks"]["bundled_resources"]["example_projects"] >= 1
    assert first["checks"]["persistence"]["restart_verified"] is True
    assert first["checks"]["persistence"]["total"] == MARKER_TOTAL
    imported = first["checks"]["import_with_spaces"]
    assert Path(imported["path"]).name == "marker project.pinke"
    assert " " in imported["path"]
    assert Path(imported["path"]).is_file()
    assert imported["action"] in {"create", "update"}
    assert imported["total"] == MARKER_TOTAL

    second_result = tmp_path / "second.json"
    assert run_self_test(second_result, profile, ["-platform", "offscreen"]) == 0
    assert _read_result(second_result)["status"] == "passed"
    storage = Storage(profile / "pinke.db")
    try:
        markers = [project for project in storage.list_projects() if project.name == MARKER_PROJECT_NAME]
        assert len(markers) == 1
        assert storage.project_total(markers[0].id) == MARKER_TOTAL
    finally:
        storage.close()


def test_self_test_uses_a_temporary_profile_by_default(tmp_path, qapp):
    """The default profile is removed after a successful self-test."""
    result_path = tmp_path / "result.json"
    assert run_self_test(result_path, qt_argv=["-platform", "offscreen"]) == 0
    result = _read_result(result_path)
    assert result["status"] == "passed"
    assert not Path(result["profile"]).exists()


def test_self_test_reports_frozen_resource_failures(tmp_path, qapp, monkeypatch):
    """Frozen validation errors produce a failed JSON result and nonzero exit."""
    def fail_validation():
        """Simulate an incomplete frozen resource manifest."""
        raise ResourceError("missing example")

    monkeypatch.setattr(packaging_smoke, "is_frozen", lambda: True)
    monkeypatch.setattr(packaging_smoke, "validate_resource_manifest", fail_validation)
    result_path = tmp_path / "failure.json"
    assert run_self_test(result_path, tmp_path / "profile") == 1
    result = _read_result(result_path)
    assert result["status"] == "failed"
    assert "missing example" in result["error"]


def test_self_test_refuses_an_unmarked_existing_profile(tmp_path, qapp):
    """An unrelated existing profile is never modified by the diagnostic mode."""
    profile = tmp_path / "profile"
    profile.mkdir()
    important = profile / "important.db"
    important.write_bytes(b"user data")
    result_path = tmp_path / "refused.json"
    assert run_self_test(result_path, profile) == 1
    assert important.read_bytes() == b"user data"
    result = _read_result(result_path)
    assert result["status"] == "failed"
    assert "Refusing to reuse an unmarked profile" in result["error"]
