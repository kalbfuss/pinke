"""Tests for command-line import and isolated Linux desktop integration."""
import codecs
import configparser
import shutil
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

import pinke.app as app_module
import pinke.portability_controller as controller_module
from pinke.app import PinkeApp
from pinke.cli import CliError, parse_cli_args
from pinke.portability import CONTAINER_MAGIC, ExportPackageData, ManifestData
from pinke.portability_controller import PortabilityController
from pinke.storage_portability import ImportInspection


def test_parse_cli_args_extracts_import_and_preserves_qt_arguments():
    """The Pinke option is removed while all other Qt arguments keep their order."""
    options = parse_cli_args(
        ["-style", "fusion", "--import", "/tmp/example.pinke", "-platform", "offscreen"]
    )

    assert options.import_path == "/tmp/example.pinke"
    assert options.remaining == ["-style", "fusion", "-platform", "offscreen"]


@pytest.mark.parametrize("argv", [["--import"], ["--import", "a", "--import", "b"]])
def test_parse_cli_args_rejects_missing_or_repeated_import(argv):
    """Missing values and repeated import options produce the localized usage error."""
    with pytest.raises(CliError, match="Usage: pinke"):
        parse_cli_args(argv)


def test_main_dispatches_import_path_to_application(monkeypatch):
    """The executable entry point passes the exact path and cleaned Qt argv."""
    application = Mock()
    application_class = Mock(return_value=application)
    monkeypatch.setattr(app_module, "PinkeApp", application_class)
    monkeypatch.setattr(sys, "argv", ["pinke", "--import", "example.pinke"])

    app_module.main()

    application_class.assert_called_once_with(
        import_path="example.pinke", qt_argv=["pinke"]
    )
    application.run.assert_called_once_with()


def test_main_reports_missing_import_value(monkeypatch, capsys):
    """A missing CLI value exits with status 2 and the usage message."""
    monkeypatch.setattr(sys, "argv", ["pinke", "--import"])

    with pytest.raises(SystemExit) as caught:
        app_module.main()

    assert caught.value.code == 2
    assert "Usage: pinke [--import PATH]" in capsys.readouterr().err


def test_application_run_uses_shared_import_coordinator(tmp_path, monkeypatch):
    """PinkeApp forwards a desktop path without creating a real Qt session."""
    class FakeQApplication:
        """Minimal QApplication stand-in for entry-point coordination."""

        def __init__(self, argv):
            self.argv = argv

        @staticmethod
        def instance():
            """Return no existing application."""
            return None

        def setApplicationName(self, name):
            """Accept the application name."""
            self.name = name

        def exec(self):
            """Return a successful event-loop result."""
            return 0

    window = SimpleNamespace(
        show=Mock(),
        portability=SimpleNamespace(import_path=Mock(return_value=True)),
    )
    monkeypatch.setattr(app_module, "QApplication", FakeQApplication)
    monkeypatch.setattr(app_module, "MainWindow", lambda path: window)
    application = PinkeApp(
        tmp_path / "pinke.db", import_path="example.pinke", qt_argv=["pinke"]
    )

    assert application.run() == 0
    window.show.assert_called_once_with()
    window.portability.import_path.assert_called_once_with("example.pinke")


@pytest.mark.parametrize("kind", ["project", "template"])
def test_controller_dispatches_validated_manifest_kind(monkeypatch, kind):
    """CLI opening uses the validated manifest kind and shared storage flow."""
    package = ExportPackageData(
        manifest=ManifestData(
            kind=kind,
            project_uuid="project-uuid" if kind == "project" else None,
            template_uuid="template-uuid",
            template_included=True,
        )
    )
    inspection = ImportInspection(
        kind=kind,
        action="create",
        object_uuid="object-uuid",
        object_name="Object",
        summary="Summary",
        requires_confirmation=False,
    )

    class FakeStorage:
        """Record inspection and apply calls without a database."""

        def __init__(self):
            self.calls = []

        def inspect_portability_import(
            self, package, *, expected_kind=None, target_folder_id=None
        ):
            """Record read-only inspection arguments."""
            self.calls.append(("inspect", expected_kind, target_folder_id))
            return inspection

        def apply_portability_import(
            self, package, *, expected_kind=None, target_folder_id=None
        ):
            """Record atomic apply arguments."""
            self.calls.append(("apply", expected_kind, target_folder_id))
            return inspection

    storage = FakeStorage()
    window = SimpleNamespace(
        storage=storage,
        target_folder_id=lambda: 77,
        refresh_views=Mock(),
    )
    monkeypatch.setattr(
        controller_module, "read_container", lambda path, expected_kind=None: package
    )
    monkeypatch.setattr(
        controller_module.QMessageBox, "information", staticmethod(lambda *args: None)
    )
    controller = PortabilityController(window)

    assert controller.import_path("example.pinke") is True
    expected_folder = 77 if kind == "project" else None
    assert storage.calls == [
        ("inspect", kind, expected_folder),
        ("apply", kind, expected_folder),
    ]
    window.refresh_views.assert_called_once_with()


def test_linux_integration_is_isolated_and_preserves_zip_association(
    tmp_path, monkeypatch
):
    """Copied XDG files identify Pinke only and leave ordinary ZIP handling intact."""
    data_home = tmp_path / "data"
    config_home = tmp_path / "config"
    monkeypatch.setenv("XDG_DATA_HOME", str(data_home))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(config_home))
    source = Path(__file__).parents[1] / "packaging" / "linux"
    mime_directory = data_home / "mime" / "packages"
    application_directory = data_home / "applications"
    mime_directory.mkdir(parents=True)
    application_directory.mkdir(parents=True)
    shutil.copy(source / "pinke-mime.xml", mime_directory / "pinke-mime.xml")
    shutil.copy(source / "pinke.desktop", application_directory / "pinke.desktop")
    config_home.mkdir()
    mimeapps = config_home / "mimeapps.list"
    mimeapps.write_text(
        "[Default Applications]\n"
        "application/zip=archive-manager.desktop;\n"
        "application/vnd.pinke.export=pinke.desktop;\n",
        encoding="utf-8",
    )

    namespace = {"mime": "http://www.freedesktop.org/standards/shared-mime-info"}
    root = ET.parse(mime_directory / "pinke-mime.xml").getroot()
    mime_types = root.findall("mime:mime-type", namespace)
    assert len(mime_types) == 1
    assert mime_types[0].attrib["type"] == "application/vnd.pinke.export"
    match = mime_types[0].find("mime:magic/mime:match", namespace)
    assert match.attrib["offset"] == "0"
    assert match.attrib["value"] == r"PINKE\r\n\x1a"
    magic = codecs.decode(match.attrib["value"], "unicode_escape").encode("latin-1")
    assert magic == CONTAINER_MAGIC
    assert mime_types[0].find("mime:glob", namespace).attrib["pattern"] == "*.pinke"
    sample = tmp_path / "sample.pinke"
    sample.write_bytes(CONTAINER_MAGIC + b"PK\x03\x04payload")
    assert sample.read_bytes().startswith(magic)
    assert not b"PK\x03\x04payload".startswith(magic)

    desktop = configparser.RawConfigParser()
    desktop.read(application_directory / "pinke.desktop", encoding="utf-8")
    assert desktop["Desktop Entry"]["Exec"] == "pinke --import %f"
    assert desktop["Desktop Entry"]["MimeType"] == "application/vnd.pinke.export;"
    assert "application/zip" not in (mime_directory / "pinke-mime.xml").read_text()
    assert "application/zip=archive-manager.desktop;" in mimeapps.read_text()
