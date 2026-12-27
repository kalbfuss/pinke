import os

# Qt must run headless in tests; set before any QApplication is created.
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

from pinke.i18n import ENGLISH, set_language
from pinke.storage import Storage


class _FakeLocale:
    """A QLocale stand-in with a fixed name."""

    def __init__(self, name):
        self._name = name

    def name(self):
        return self._name


class _FakeQLocale:
    """A QLocale stand-in whose system locale is fixed to US English."""

    @staticmethod
    def system():
        return _FakeLocale("en_US")


@pytest.fixture(autouse=True)
def english_language(monkeypatch):
    """Pin the active language and the system locale to English around each test.

    This keeps tests independent of the host machine's locale: a MainWindow
    constructed with the default "system" preference always resolves to
    English. Tests that need another locale stub ``pinke.app.QLocale`` again.
    """
    import pinke.app as app_module

    monkeypatch.setattr(app_module, "QLocale", _FakeQLocale)
    set_language(ENGLISH)
    yield
    set_language(ENGLISH)


@pytest.fixture
def storage(tmp_path):
    s = Storage(seeded_db_copy(tmp_path, "test.db"))
    yield s
    s.close()

from PySide6.QtCore import QSettings

from pinke.app import MainWindow
from ui_helpers import seeded_db_copy


@pytest.fixture
def window(tmp_path, qapp, qtbot):
    """A MainWindow on a fresh temp database; closed (and storage closed) after the test."""
    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)
    win = MainWindow(str(seeded_db_copy(tmp_path)), settings=settings)
    qtbot.addWidget(win)
    return win
