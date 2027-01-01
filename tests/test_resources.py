"""Tests for source and frozen resource resolution."""
import json
from pathlib import Path

import pytest

from pinke import resources


def _write_manifest(root: Path, entries: list[str]) -> None:
    """Write a resource manifest containing the supplied relative names."""
    (root / resources.MANIFEST_FILENAME).write_text(
        json.dumps({"resources": entries}), encoding="utf-8"
    )


def test_source_paths_match_the_existing_repository_layout():
    """Source mode retains the established locale and example locations."""
    root = resources.distribution_root()
    assert root == Path(__file__).resolve().parents[1]
    assert resources.locale_dir() == root / "src" / "pinke" / "locale"
    assert resources.examples_dir() == root / "examples"
    assert resources.locale_dir().is_dir()
    assert resources.examples_dir().is_dir()


def test_frozen_paths_use_the_bundle_root(tmp_path, monkeypatch):
    """Frozen catalogs and examples resolve below the runtime bundle root."""
    monkeypatch.setattr(resources, "distribution_root", lambda: tmp_path)
    monkeypatch.setattr(resources, "is_frozen", lambda: True)
    assert resources.locale_dir() == tmp_path / "pinke" / "locale"
    assert resources.examples_dir() == tmp_path / "examples"


def test_frozen_root_prefers_the_runtime_bundle_directory(tmp_path, monkeypatch):
    """PyInstaller's runtime bundle directory wins over the executable directory."""
    bundle = tmp_path / "bundle"
    monkeypatch.setattr(resources.sys, "frozen", True, raising=False)
    monkeypatch.setattr(resources.sys, "_MEIPASS", str(bundle), raising=False)
    monkeypatch.setattr(resources.sys, "executable", str(tmp_path / "pinke.exe"))
    assert resources.distribution_root() == bundle.resolve()


def test_frozen_root_falls_back_to_the_executable_directory(tmp_path, monkeypatch):
    """The executable directory is the fallback when no bundle variable exists."""
    executable = tmp_path / "installed" / "pinke.exe"
    monkeypatch.setattr(resources.sys, "frozen", True, raising=False)
    monkeypatch.setattr(resources.sys, "_MEIPASS", None, raising=False)
    monkeypatch.setattr(resources.sys, "executable", str(executable))
    assert resources.distribution_root() == executable.parent.resolve()


def test_manifest_validation_accepts_readable_resources(tmp_path):
    """A manifest passes when every listed resource can be opened."""
    resource = tmp_path / "examples" / "demo.pinke"
    resource.parent.mkdir(parents=True)
    resource.write_bytes(b"demo")
    _write_manifest(tmp_path, ["examples/demo.pinke"])
    resources.validate_resource_manifest(tmp_path)


def test_manifest_validation_reports_missing_resources(tmp_path):
    """Missing resources are reported together in a ResourceError."""
    _write_manifest(tmp_path, ["examples/missing.pinke", "pinke/locale/missing.mo"])
    with pytest.raises(resources.ResourceError, match="Missing or unreadable") as error:
        resources.validate_resource_manifest(tmp_path)
    assert "examples/missing.pinke" in str(error.value)
    assert "pinke/locale/missing.mo" in str(error.value)


@pytest.mark.parametrize("entry", ["../outside.pinke", "examples/../../outside.pinke"])
def test_manifest_validation_rejects_parent_traversal(tmp_path, entry):
    """Manifest entries cannot escape the distribution root."""
    _write_manifest(tmp_path, [entry])
    with pytest.raises(resources.ResourceError, match="Unsafe resource manifest entry"):
        resources.validate_resource_manifest(tmp_path)


def test_manifest_validation_rejects_absolute_paths(tmp_path):
    """Absolute resource paths are not accepted in a portable manifest."""
    _write_manifest(tmp_path, [str(tmp_path / "absolute.pinke")])
    with pytest.raises(resources.ResourceError, match="Unsafe resource manifest entry"):
        resources.validate_resource_manifest(tmp_path)


@pytest.mark.parametrize("payload", [None, {}, {"resources": []}, {"resources": [""]}, {"resources": [1]}])
def test_manifest_validation_rejects_invalid_payloads(tmp_path, payload):
    """Malformed manifest structures fail before any resource is used."""
    (tmp_path / resources.MANIFEST_FILENAME).write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(resources.ResourceError):
        resources.validate_resource_manifest(tmp_path)


def test_manifest_validation_rejects_missing_or_malformed_json(tmp_path):
    """Missing and malformed manifests produce a clear ResourceError."""
    with pytest.raises(resources.ResourceError, match="Cannot read resource manifest"):
        resources.validate_resource_manifest(tmp_path)
    (tmp_path / resources.MANIFEST_FILENAME).write_text("not json", encoding="utf-8")
    with pytest.raises(resources.ResourceError, match="Cannot read resource manifest"):
        resources.validate_resource_manifest(tmp_path)


def test_existing_consumers_use_the_shared_source_paths():
    """The established i18n and example APIs expose the shared source locations."""
    from pinke import i18n
    from pinke.storage_portability import default_examples_dir

    assert i18n.LOCALE_DIR == resources.locale_dir()
    assert default_examples_dir() == resources.examples_dir()
