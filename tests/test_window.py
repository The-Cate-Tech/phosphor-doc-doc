# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""The whole window, headless: type through the canvas, format, save, check the file."""

import re
import time
import zipfile

import pytest

pytest.importorskip("PySide6")
from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


def pump(app, seconds=0.5):
    end = time.time() + seconds
    while time.time() < end:
        app.processEvents()
        time.sleep(0.01)


def test_type_format_save(app, tmp_path):
    from phosphor_doc_doc.ui import theme
    from phosphor_doc_doc.ui.main_window import MainWindow

    app.setStyleSheet(theme.stylesheet())
    win = MainWindow()
    win.show()
    pump(app, 0.8)
    c = win.canvas
    c.setFocus()
    before = c.viewport().grab().toImage()
    QTest.keyClicks(c, "Plain. ")
    win.a_bold.trigger()
    pump(app, 0.2)
    QTest.keyClicks(c, "Bold.")
    pump(app, 1.0)
    # The page on screen must change as you type. (Regression: against LibreOffice 26.2 the
    # engine reported no changed areas and the page stayed blank; see docs/DECISIONS.md D9.)
    assert c.viewport().grab().toImage() != before
    assert win.a_spell.isChecked()              # spelling is on without being asked for
    assert win.a_bold.isChecked()               # the toolbar follows the engine's state
    assert win.windowTitle().startswith("• ")   # modified
    assert "words" in win.words_label.text()
    out = tmp_path / "window.docx"
    assert win._write(out, "docx")
    pump(app, 0.3)
    assert win.windowTitle().startswith("window.docx")
    xml = zipfile.ZipFile(out).read("word/document.xml").decode()
    assert re.search(r"<w:b/>.*?Bold\.", xml, re.S)
    assert "Plain. " in xml
    assert not win.grab().isNull()
    c.set_document(None)
    win.doc.close()


def test_every_icon_name_exists():
    import json
    from pathlib import Path

    import qtawesome

    charmap = next(Path(qtawesome.__file__).parent.glob("fonts/phosphor-charmap*.json"))
    names = set(json.loads(charmap.read_text()))
    source = (Path(__file__).resolve().parent.parent / "src/phosphor_doc_doc/ui/main_window.py").read_text()
    for name in re.findall(r'"ph\.([a-z0-9-]+)"', source):
        assert name in names, name
