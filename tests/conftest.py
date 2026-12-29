import os

# Qt must run headless in tests; set before any QApplication is created.
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

from pinke.i18n import (
    DEFAULT_DECIMALS,
    DEFAULT_THOUSANDS_SEPARATOR,
    ENGLISH,
    set_language,
    set_number_format,
)
from pinke.storage import Storage
from ui_helpers import FakeQLocale, make_window, seeded_db_copy


@pytest.fixture(autouse=True)
def english_language(monkeypatch):
    """Pin the active language, number format, and system locale around each test.

    This keeps tests independent of the host machine's locale: a MainWindow
    constructed with the default "system" preference always resolves to
    English, and the number format is reset to the defaults (0 decimals,
    thousands separator on). Tests that need another locale stub
    ``pinke.app.QLocale`` again; tests that need another format call
    ``set_number_format``.
    """
    import pinke.app as app_module

    monkeypatch.setattr(app_module, "QLocale", FakeQLocale)
    set_language(ENGLISH)
    set_number_format(DEFAULT_DECIMALS, DEFAULT_THOUSANDS_SEPARATOR)
    yield
    set_language(ENGLISH)
    set_number_format(DEFAULT_DECIMALS, DEFAULT_THOUSANDS_SEPARATOR)


@pytest.fixture
def storage(tmp_path):
    s = Storage(seeded_db_copy(tmp_path, "test.db"))
    yield s
    s.close()


@pytest.fixture
def window(tmp_path, qapp, qtbot):
    """A MainWindow on a fresh temp database; closed (and storage closed) after the test."""
    return make_window(tmp_path, qtbot)
