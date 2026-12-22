# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""Cut, copy, paste and the right-click menu, driven by keys, buttons and mouse clicks."""

import time

import pytest

pytest.importorskip("PySide6")
from PySide6.QtCore import QPoint, Qt  # noqa: E402
from PySide6.QtGui import QContextMenuEvent, QGuiApplication  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402
from PySide6.QtWidgets import QApplication, QMenu  # noqa: E402

CTRL, SHIFT = Qt.ControlModifier, Qt.ShiftModifier


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


def pump(app, seconds=0.4):
    end = time.time() + seconds
    while time.time() < end:
        app.processEvents()
        time.sleep(0.01)


@pytest.fixture
def win(app):
    from phosphor_doc_doc.ui.main_window import MainWindow

    w = MainWindow()
    w.show()
    w.activateWindow()
    pump(app, 0.6)
    w.canvas.setFocus()
    QGuiApplication.clipboard().clear()
    yield w
    w.canvas.set_document(None)
    w.doc.close()
    w.doc = None
    w.hide()
    w.deleteLater()


def text_of(app, w):
    w.doc.command(".uno:SelectAll")
    pump(app, 0.3)
    return w.doc.selection()


def right_click(app, w, twips):
    c = w.canvas
    o = c._origin()
    pos = QPoint(int(o.x() + twips[0] * c.scale), int(o.y() + twips[1] * c.scale))
    QTest.mouseClick(c.viewport(), Qt.RightButton, Qt.NoModifier, pos)
    for _ in range(40):
        pump(app, 0.05)
        menu = QApplication.activePopupWidget()
        if isinstance(menu, QMenu):
            return menu
    pytest.fail("no right-click menu opened")


def entry(menu, name):
    return next(a for a in menu.actions() if a.text().split("\t")[0] == name)


@pytest.mark.parametrize("cut,paste", [
    ((Qt.Key_X, CTRL), (Qt.Key_V, CTRL)),
    ((Qt.Key_Delete, SHIFT), (Qt.Key_Insert, SHIFT)),
])
def test_keys(app, win, cut, paste):
    c = win.canvas
    QTest.keyClicks(c, "One two.")
    QTest.keyClick(c, Qt.Key_A, CTRL)
    pump(app)
    QTest.keyClick(c, *cut)
    pump(app)
    assert QGuiApplication.clipboard().text() == "One two."
    assert text_of(app, win) == ""
    QTest.keyClick(c, *paste)
    QTest.keyClick(c, *paste)
    pump(app)
    assert text_of(app, win) == "One two.One two."


def test_shortcuts_work_when_the_page_does_not_have_focus(app, win):
    QTest.keyClicks(win.canvas, "Focus.")
    win.canvas.select_all()
    pump(app)
    win.style_box.setFocus()
    QTest.keyClick(win.style_box, Qt.Key_C, CTRL)
    pump(app)
    assert QGuiApplication.clipboard().text() == "Focus."


def test_visible_in_menu_and_toolbar(app, win):
    from PySide6.QtWidgets import QToolBar

    for a in (win.a_cut, win.a_copy, win.a_paste):
        assert a.shortcut().toString()
        assert a in win.findChild(QToolBar).actions()


def test_paste_from_another_program(app, win):
    QGuiApplication.clipboard().setText("From outside\nsecond line")
    win.a_paste.trigger()
    pump(app)
    assert text_of(app, win) == "From outside\nsecond line"


def test_paste_keeps_formatting_or_not(app, win):
    win.a_bold.trigger()
    pump(app, 0.2)
    QTest.keyClicks(win.canvas, "Bold")
    win.canvas.select_all()
    pump(app)
    win.a_cut.trigger()
    win.a_bold.setChecked(False)
    win.doc.command(".uno:ResetAttributes")
    pump(app)
    win.a_paste.trigger()
    pump(app)
    win.canvas.select_all()
    pump(app)
    assert "<b>" in win.doc.selection("text/html")
    QTest.keyClick(win.canvas, Qt.Key_Delete)
    win.doc.command(".uno:ResetAttributes")
    pump(app)
    win.a_paste_plain.trigger()
    pump(app)
    win.canvas.select_all()
    pump(app)
    assert win.doc.selection() == "Bold"
    assert "<b>" not in win.doc.selection("text/html")


def test_right_click_menu(app, win):
    QTest.keyClicks(win.canvas, "Good words here.")
    pump(app)
    menu = right_click(app, win, (1500, 1550))
    assert not entry(menu, "Copy").isEnabled()      # nothing selected, clipboard empty
    assert not entry(menu, "Paste").isEnabled()
    menu.close()
    win.canvas.select_all()
    pump(app)
    menu = right_click(app, win, (1900, 1550))      # inside the selection, which must survive
    assert entry(menu, "Copy").isEnabled()
    entry(menu, "Copy").trigger()
    menu.close()
    pump(app)
    assert QGuiApplication.clipboard().text() == "Good words here."
    assert entry(win.canvas.build_menu(), "Paste").isEnabled()


def test_right_click_fixes_spelling(app, win):
    QTest.keyClicks(win.canvas, "Hello wrold again ")
    pump(app, 1.0)
    menu = right_click(app, win, (2150, 1550))
    entry(menu, "world").trigger()
    menu.close()
    pump(app)
    assert text_of(app, win) == "Hello world again "


def test_right_click_off_the_page_still_opens(app, win):
    menu = right_click(app, win, (1500, 40))
    assert entry(menu, "Select All").isEnabled()
    menu.close()


def test_menu_key(app, win):
    ev = QContextMenuEvent(QContextMenuEvent.Keyboard, QPoint(5, 5), win.canvas.mapToGlobal(QPoint(5, 5)))
    QApplication.sendEvent(win.canvas, ev)
    pump(app, 0.2)
    menu = QApplication.activePopupWidget()
    assert isinstance(menu, QMenu)
    menu.close()


def test_long_selection_is_reported_whole(app, win):
    # Regression: the shim cut every engine event at 512 bytes, about 20 selected lines.
    QGuiApplication.clipboard().setText("\n".join(f"Line {i} with some words" for i in range(45)))
    win.a_paste.trigger()
    pump(app)
    win.canvas.select_all()
    pump(app)
    top = min(r[1] for r in win.canvas._selection)
    bottom = max(r[1] + r[3] for r in win.canvas._selection)
    assert bottom - top > 44 * 240
    assert all(len(r) == 4 for r in win.canvas._selection)
