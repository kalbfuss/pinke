"""Tests for package metadata and executable entry points."""
import re
import runpy
from importlib.metadata import version
from pathlib import Path
from unittest.mock import Mock

import pinke
import pinke.app as app_module


def test_version_matches_project_metadata():
    """Package and distribution versions match the authoritative project file."""
    pyproject = Path(__file__).resolve().parents[1] / "pyproject.toml"
    match = re.search(r'(?m)^version\s*=\s*"([^"]+)"\s*$', pyproject.read_text(encoding="utf-8"))
    assert match is not None
    expected = match.group(1)
    assert pinke.__version__ == expected
    assert version("pinke") == expected


def test_main_runs_pinke_app(monkeypatch):
    """main constructs the application and runs its event loop."""
    app = Mock()
    app_class = Mock(return_value=app)
    monkeypatch.setattr(app_module, "PinkeApp", app_class)

    app_module.main()

    app_class.assert_called_once_with()
    app.run.assert_called_once_with()


def test_module_entry_point_runs_only_as_main(monkeypatch):
    """Importing pinke.__main__ is inert; executing it calls main once."""
    main_mock = Mock()
    monkeypatch.setattr(app_module, "main", main_mock)

    runpy.run_module("pinke.__main__", run_name="pinke.__main__")
    main_mock.assert_not_called()

    runpy.run_module("pinke.__main__", run_name="__main__")
    main_mock.assert_called_once_with()
