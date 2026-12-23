# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""Version 0.1's features, each checked in the saved file rather than on the screen."""

import http.server
import json
import re
import threading
import time
import zipfile
from pathlib import Path

import pytest

pytest.importorskip("PySide6")
from PySide6.QtCore import QMimeData, QPoint, QPointF, Qt  # noqa: E402
from PySide6.QtGui import QGuiApplication, QImage  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402
from PySide6.QtWidgets import QApplication, QLineEdit  # noqa: E402

from phosphor_doc_doc import recovery  # noqa: E402
from phosphor_doc_doc.engine import lok  # noqa: E402

DATA = Path(__file__).parent / "data"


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
    from phosphor_doc_doc.ui import dialogs, theme
    from phosphor_doc_doc.ui.main_window import MainWindow

    app.setStyleSheet(theme.stylesheet() + dialogs.style())
    w = MainWindow()
    w.show()
    pump(app)
    w.canvas.setFocus()
    yield w
    w.dialogs.close_all()
    w.canvas.set_document(None)
    w._end_safety()
    w.doc.close()
    w.doc = None
    w.hide()
    w.deleteLater()


def saved(win, tmp_path):
    out = tmp_path / "out.odt"
    assert win.doc.save_as(out, "odt")
    z = zipfile.ZipFile(out)
    return z.read("content.xml").decode(), z.read("styles.xml").decode(), z.namelist()


def words(xml):
    return re.sub(r"<[^>]+>", "", re.search(r"<office:body>.*</office:body>", xml, re.S)[0])


def wait_until(app, ready, seconds=10):
    """For things the engine reports when it gets round to it, such as the word count (about 0.8 s)."""
    end = time.time() + seconds
    while time.time() < end and not ready():
        pump(app, 0.05)
    return ready()


def wait_dialog(app, win, seconds=5):
    end = time.time() + seconds
    while time.time() < end and not win.dialogs.open:
        pump(app, 0.05)
    pump(app, 0.5)
    assert win.dialogs.open, "no dialog opened"
    return list(win.dialogs.open.values())[-1]


# ---- dialogs ------------------------------------------------------------------------


@pytest.mark.parametrize("command", [
    "FontDialog", "ParagraphDialog", "PageDialog", "BulletsAndNumberingDialog", "InsertSymbol", "HyperlinkDialog",
    "SetDocumentProperties", "WordCountDialog", "ThesaurusDialog", "FormatColumns"])
def test_dialogs_open_and_close(app, win, command):
    win.doc.type_text("word")
    win._uno(f".uno:{command}")
    d = wait_dialog(app, win)
    assert d.isVisible() and d._cells
    d.close()
    pump(app)
    assert not win.dialogs.open


def test_dialogs_still_open_after_other_documents(app, win, tmp_path):
    """The engine opens dialogs for the view it thinks is current; that must stay ours."""
    win.doc.save_as(tmp_path / "x.odt", "odt")
    other = lok.Document(tmp_path / "x.odt")            # opened and closed beside the window's own
    pump(app, 0.2)
    other.close()
    assert win.doc.save_as(tmp_path / "x.pdf", "pdf")     # this crashed the engine
    win.a_paragraph.trigger()
    wait_dialog(app, win).close()
    pump(app, 0.3)
    win._modified = False
    win.new_document()
    pump(app, 0.3)
    assert win.open_path(str(tmp_path / "x.odt"))
    pump(app, 0.3)
    win.a_page_setup.trigger()
    wait_dialog(app, win)


def test_paragraph_dialog_changes_the_document(app, win, tmp_path):
    win.doc.type_text("indented")
    win.a_paragraph.trigger()
    d = wait_dialog(app, win)
    box = d._cells["spinED_LEFTINDENT"].inner
    box.edit.setText("2.54 cm")                 # another unit than the one shown
    box.edit.editingFinished.emit()
    pump(app)
    d._cells["ok"].inner.click()
    pump(app, 0.6)
    assert not win.dialogs.open
    assert 'fo:margin-left="1in"' in saved(win, tmp_path)[0]


def test_character_dialog_effects(app, win, tmp_path):
    win.doc.type_text("small caps")
    win.a_all.trigger()
    pump(app, 0.2)
    win.a_character.trigger()
    d = wait_dialog(app, win)
    d._cells["tabcontrol"].inner.tab_names.setCurrentRow(1)
    pump(app)
    case = d._cells["effectslb"].inner
    case.setCurrentIndex(case.findText("Small capitals"))
    case.activated.emit(case.currentIndex())
    pump(app)
    d._cells["ok"].inner.click()
    pump(app, 0.6)
    assert 'fo:font-variant="small-caps"' in saved(win, tmp_path)[0]


# ---- text ---------------------------------------------------------------------------


@pytest.mark.parametrize("action, expect", [
    ("a_strike", "line-through"), ("a_super", 'text-position="super'), ("a_sub", 'text-position="sub'),
    ("a_grow", 'font-size="14pt"'), ("a_indent", "margin-left=")])
def test_format_buttons(app, win, tmp_path, action, expect):
    win.doc.type_text("some words")
    win.a_all.trigger()
    pump(app, 0.2)
    getattr(win, action).trigger()
    pump(app)
    assert expect in saved(win, tmp_path)[0]


def test_colour_highlight_and_clear(app, win, tmp_path):
    win.doc.type_text("colour")
    win.a_all.trigger()
    pump(app, 0.2)
    win._set_ink(0xE03131)
    win._set_marker(0xFFF176)
    pump(app)
    content = saved(win, tmp_path)[0]
    assert 'fo:color="#e03131"' in content and 'fo:background-color="#fff176"' in content
    win.a_clear.trigger()
    pump(app)
    assert "#e03131" not in saved(win, tmp_path)[0]


def test_format_painter(app, win, tmp_path):
    win.doc.type_text("aaa bbb")
    win.doc.key(0, 1028 | 8192)
    win.doc.key(0, 1027 | 8192 | 4096)
    win.a_bold.trigger()
    pump(app)
    win.a_painter.trigger()
    pump(app)
    c = win.canvas
    end = c._to_view(c._cursor).center().toPoint()
    at = QPoint(end.x() + 14, end.y())              # inside "bbb"
    QTest.mouseDClick(c.viewport(), Qt.LeftButton, Qt.NoModifier, at)
    pump(app)
    body = re.search(r"<text:p.*?</text:p>", saved(win, tmp_path)[0])[0]
    bold = re.findall(r"<text:span[^>]*>([^<]*)", body)
    assert "bbb" in "".join(bold)


def test_find_and_replace(app, win, tmp_path):
    win.doc.type_text("One two one. Oneness.")
    bar = win.find_bar
    bar.open(True)
    bar.what.setText("one")
    bar.find_all()
    pump(app)
    assert bar.said.text() == "3 found"
    bar.words.setChecked(True)
    bar.with_.setText("six")
    bar.replace_all()
    pump(app, 0.6)
    assert bar.said.text() == "2 replaced"
    text = words(saved(win, tmp_path)[0])
    assert "Oneness" in text and text.count("six") == 2
    bar.what.setText("zebra")
    bar.find()
    pump(app, 0.8)
    assert bar.said.text() == "Not found"


def test_font_list_opens_with_a_click_anywhere(app, win, tmp_path):
    box = win.font_box
    assert not box.isEditable() and box.count() > 3
    assert not [i for i in range(box.count()) if "Awesome" in box.itemText(i) or "codicon" in box.itemText(i)]
    QTest.mouseClick(box, Qt.LeftButton, Qt.NoModifier, QPoint(20, box.height() // 2))     # on the name, not the arrow
    pump(app)
    assert box.view().isVisible()
    box.hidePopup()
    win.doc.type_text("fonts")
    win.a_all.trigger()
    pump(app, 0.3)
    pick = next(i for i in range(box.count()) if box.itemText(i) != box.currentText())
    box.setCurrentIndex(pick)
    box.activated.emit(pick)
    pump(app)
    assert box.itemText(pick) in saved(win, tmp_path)[0]
    box.show_font("Not Installed Sans")
    assert box.currentIndex() == -1 and box.placeholderText() == "Not Installed Sans"


def test_font_and_size_are_right_before_the_first_key(app, win, tmp_path):
    assert (win.font_box.currentText() or win.font_box.placeholderText(), win.size_box.currentText()) == ("Carlito", "12")
    win.doc.type_text("size")
    pump(app)
    assert 'font-size="12pt"' in saved(win, tmp_path)[1]
    other = tmp_path / "other.fodt"
    other.write_text(lok._BLANK_FODT.replace("Carlito", "Liberation Serif").replace("12pt", "20pt").replace("<text:p/>", "<text:p>x</text:p>"))
    assert win.open_path(str(other))
    pump(app, 2.5)          # the engine takes about 1.3 s to say
    assert (win.font_box.currentText() or win.font_box.placeholderText(), win.size_box.currentText()) == ("Liberation Serif", "20")
    win.new_document()
    assert win.size_box.currentText() == "12"


# ---- pages --------------------------------------------------------------------------


def test_margins_paper_and_direction(app, win, tmp_path):
    from phosphor_doc_doc.ui.main_window import PAPERS

    win._margins(1270, 1270)
    win._paper(PAPERS["A4  (210 × 297 mm)"], landscape=True)
    pump(app, 0.6)
    styles = saved(win, tmp_path)[1]
    assert 'fo:margin-left="0.5in"' in styles and 'fo:margin-top="0.5in"' in styles
    assert 'fo:page-width="11.6929in"' in styles and 'print-orientation="landscape"' in styles


def test_page_break_and_blank_page(app, win):
    win.doc.type_text("first")
    win.a_page_break.trigger()
    pump(app)
    assert len(win.canvas._pages) == 2
    win.a_blank_page.trigger()
    pump(app)
    assert len(win.canvas._pages) == 4


def test_page_numbers_land_in_the_footer(app, win, tmp_path):
    win.doc.type_text("body")
    win._page_numbers("Footer", "CenterPara")
    pump(app)
    assert win.a_footer.isChecked()
    win.doc.type_text(" more body")                 # the cursor must be back in the text
    pump(app)
    content, styles, _ = saved(win, tmp_path)
    assert "text:page-number" in re.search(r"<style:footer>.*?</style:footer>", styles, re.S)[0]
    assert "page-number" not in content and "more body" in content


def test_several_pages_keep_clicks_true(app, win):
    win.doc.type_text("page one")
    for i in range(3):
        win._uno(".uno:InsertPagebreak")
    pump(app)
    win.doc.type_text("last page")
    win._fit("many")
    pump(app)
    c = win.canvas
    assert c.columns > 1
    for i, (page, _) in enumerate(c._places):       # view -> document -> view, on every page
        spot = (page[0] + page[2] // 2, page[1] + page[3] // 2, 0, 0)
        back = c._to_twips(c._to_view(spot).topLeft().toPoint())
        assert abs(back[0] - spot[0]) < 60 and abs(back[1] - spot[1]) < 60, i
    win._fit("width")
    assert c.columns == 1


# ---- tables and pictures ------------------------------------------------------------


def test_table_rows_merge_and_menu(app, win, tmp_path):
    win.insert_table(2, 3)
    pump(app)
    act = {a.text(): a for a in win._table_actions if a}
    assert act["Insert Row Below"].isEnabled()
    act["Insert Row Below"].trigger()
    pump(app)
    c = win.canvas
    first = c._to_view(c._cursor).center().toPoint()
    QTest.mousePress(c.viewport(), Qt.LeftButton, Qt.NoModifier, first)
    QTest.mouseMove(c.viewport(), first + QPoint(120, 0))
    QTest.mouseMove(c.viewport(), first + QPoint(260, 0))
    pump(app, 0.2)
    QTest.mouseRelease(c.viewport(), Qt.LeftButton, Qt.NoModifier, first + QPoint(260, 0))
    pump(app, 0.3)
    act["Merge Cells"].trigger()
    pump(app)
    content = saved(win, tmp_path)[0]
    assert content.count("<table:table-row") == 3 and "number-columns-spanned" in content
    win.doc.command(".uno:GoToEndOfDoc")
    win.doc.command(".uno:GoToEndOfDoc")
    pump(app)
    assert not act["Insert Row Below"].isEnabled()


def test_dragging_a_column_border(app, win, tmp_path):
    win.insert_table(2, 3)
    pump(app, 0.6)
    c = win.canvas
    entry = c._table["columns"]["entries"][0]
    x = c._table["columns"]["tableOffset"] + entry["position"]
    y = c._table["rows"]["tableOffset"] + 120
    at = c._to_view((x, y, 0, 0)).topLeft().toPoint()
    QTest.mousePress(c.viewport(), Qt.LeftButton, Qt.NoModifier, at)
    assert c._border and c._border["kind"] == "column-middle"
    QTest.mouseMove(c.viewport(), at - QPoint(96, 0))
    QTest.mouseRelease(c.viewport(), Qt.LeftButton, Qt.NoModifier, at - QPoint(96, 0))
    pump(app, 0.6)
    width = lambda: [float(w) for w in re.findall(r'style:column-width="([\d.]+)in"', saved(win, tmp_path)[0])]
    before = width()
    assert len(set(before)) > 1 and abs(min(before) - 1.31) < 0.05       # one inch narrower
    next(a for a in win._table_actions if a and a.text() == "Even Columns").trigger()
    pump(app, 0.5)
    assert len(set(width())) == 1


def test_picture_insert_resize_and_wrap(app, win, tmp_path):
    from phosphor_doc_doc.ui.main_window import _args

    im = QImage(300, 200, QImage.Format_RGB32)
    im.fill(0xFF3366)
    im.save(str(tmp_path / "p q.png"))
    win.doc.type_text("text")
    win._uno(".uno:InsertGraphic", _args(FileName=(tmp_path / "p q.png").as_uri()))
    pump(app, 1.0)
    c = win.canvas
    assert c._graphic and win._picture_actions[0].isEnabled()
    x, y, w, h = c._graphic
    corner = c._handles(c._to_view(c._graphic))[-1].center().toPoint()
    QTest.mousePress(c.viewport(), Qt.LeftButton, Qt.NoModifier, corner)
    QTest.mouseMove(c.viewport(), corner - QPoint(60, 40))
    QTest.mouseMove(c.viewport(), corner - QPoint(120, 80))
    QTest.mouseRelease(c.viewport(), Qt.LeftButton, Qt.NoModifier, corner - QPoint(120, 80))
    pump(app, 0.8)
    assert c._graphic[2] < w * 0.75
    assert abs(c._graphic[2] / c._graphic[3] - w / h) < 0.03        # it kept its shape
    next(a for a in win._picture_actions if a and a.text() == "Text on Both Sides").trigger()
    pump(app)
    content, _, names = saved(win, tmp_path)
    assert any(n.startswith("Pictures/") for n in names) and 'style:wrap="parallel"' in content


# ---- clipboard ----------------------------------------------------------------------


def put(html=None, text="x"):
    data = QMimeData()
    if html:
        data.setHtml(html)
    data.setText(text)
    QGuiApplication.clipboard().setMimeData(data)


WEB = '<p style="font-family:Impact;color:#00ff00">Café <b>bold</b> <a href="https://example.org/">link</a></p>'


def test_paste_keeps_the_look(app, win, tmp_path):
    put(WEB)
    win.a_paste.trigger()
    pump(app)
    content = saved(win, tmp_path)[0]
    assert "Café" in content and "#00ff00" in content and "example.org" in content and 'font-weight="bold"' in content


def test_paste_matching_drops_the_look(app, win, tmp_path):
    put(WEB)
    win.a_paste_match.trigger()
    pump(app)
    content = saved(win, tmp_path)[0]
    assert "Café" in content and "#00ff00" not in content and "Impact" not in content
    assert "example.org" in content and 'font-weight="bold"' in content


def test_copy_offers_formatted_text_to_other_programs(app, win):
    win.doc.type_text("rich")
    win.a_all.trigger()
    win.a_bold.trigger()
    pump(app)
    win.a_copy.trigger()
    data = QGuiApplication.clipboard().mimeData()
    assert data.text() == "Rich" or data.text() == "rich"
    assert "<b>" in data.html() or "font-weight" in data.html()


# ---- staying off the network --------------------------------------------------------


@pytest.fixture
def website(tmp_path):
    hits = []

    class Handler(http.server.BaseHTTPRequestHandler):
        def _any(self):
            hits.append(f"{self.command} {self.path}")
            self.send_error(404)
        do_GET = do_HEAD = do_OPTIONS = do_PROPFIND = _any

        def log_message(self, *a):
            pass
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}", hits
    server.shutdown()


@pytest.mark.parametrize("way", ["a_paste", "a_paste_match"])
def test_pasting_web_text_contacts_nobody(app, win, website, way):
    url, hits = website
    put(f'<link rel="stylesheet" href="{url}/s.css"><p style="background:url({url}/b.png)">a<img src="{url}/i.png" srcset="{url}/j.png 2x">'
        f'<iframe src="{url}/f"></iframe><object data="{url}/o"></object><IMG SRC=" {url}/k.png">b</p>')
    getattr(win, way).trigger()
    pump(app, 1.5)
    assert hits == []


def test_opening_a_document_contacts_nobody(app, win, website, tmp_path):
    url, hits = website
    doc = tmp_path / "linked.fodt"
    doc.write_text(lok._BLANK_FODT.replace(
        "<office:document ", '<office:document xmlns:draw="urn:oasis:names:tc:opendocument:xmlns:drawing:1.0" '
        'xmlns:svg="urn:oasis:names:tc:opendocument:xmlns:svg-compatible:1.0" xmlns:xlink="http://www.w3.org/1999/xlink" ', 1).replace(
        "<text:p/>", f'<text:p><draw:frame svg:width="2in" svg:height="2in" text:anchor-type="as-char"><draw:image xlink:href="{url}/i.png" '
        f'xlink:type="simple" xlink:show="embed" xlink:actuate="onLoad"/></draw:frame>end</text:p><text:section text:name="S"><text:section-source xlink:href="{url}/x.odt"/><text:p/></text:section>'))
    assert win.open_path(str(doc))
    pump(app, 2.0)
    assert hits == []


def test_the_engine_itself_cannot_reach_a_website(app, win, website, tmp_path):
    """Without the paste cleaning, and through the one format known to fetch on opening."""
    url, hits = website
    win.doc.paste(f'<img src="{url}/raw.png">', "text/html")
    page = tmp_path / "page.html"
    page.write_text(f'<html><head><link rel="stylesheet" href="{url}/s.css"></head><body><p>x<img src="{url}/i.png"></p></body></html>')
    pump(app, 1.0)
    assert win.open_path(str(page))
    pump(app, 2.0)
    assert hits == []


# ---- protected files and recovery ---------------------------------------------------


def test_protected_file_opens_with_its_password(app, win, monkeypatch, tmp_path):
    answers = iter(["wrong", "phosphor"])
    asked = []
    monkeypatch.setattr(win, "_ask_password", lambda name, wrong: asked.append(wrong) or next(answers))
    assert win.open_path(str(DATA / "protected.docx"))
    pump(app)
    assert asked == [False, True]
    assert "The secret is phosphor." in words(saved(win, tmp_path)[0])
    # Saving would lose the protection, so it must ask; here the answer is no.
    monkeypatch.setattr(win, "_confirm_open_text", lambda target: False)
    assert not win._write(tmp_path / "open.docx", "docx")
    assert not (tmp_path / "open.docx").exists()


def test_giving_up_on_a_password(app, win, monkeypatch):
    monkeypatch.setattr(win, "_ask_password", lambda name, wrong: None)
    assert not win.open_path(str(DATA / "protected.docx"))
    assert win.doc is not None


def test_safety_copy_and_recovery(app, win, tmp_path, monkeypatch):
    out = tmp_path / "letter.odt"
    win.doc.type_text("saved")
    assert win._write(out, "odt")
    before = out.read_bytes()
    win.doc.type_text(" and not saved")
    pump(app)
    win._safety_copy()
    copy = win._safety.dir / "copy.odt"
    assert copy.is_file() and copy.stat().st_mode & 0o077 == 0 and win._safety.dir.stat().st_mode & 0o077 == 0
    assert win._modified and out.read_bytes() == before     # neither the state nor the file changed
    assert recovery.leftovers() == []                       # this Doc-Docs is alive
    info = win._safety.dir / "info.json"
    info.write_text(json.dumps({**json.loads(info.read_text()), "pid": 4_000_000, "started": "1"}))
    found = recovery.leftovers()
    assert [f["original"] for f in found] == [str(out)]
    from phosphor_doc_doc.ui import windows
    monkeypatch.setattr(windows.RecoverWindow, "exec", lambda self: self._pick("open"))
    win._safety = None                                      # the crash
    win.offer_recovery()
    pump(app)
    assert win.doc.untitled and win._modified
    assert "not saved" in words(saved(win, tmp_path)[0])
    assert win._write(tmp_path / "letter 2.odt", "odt")
    assert recovery.leftovers() == []


def test_protected_file_gets_no_open_safety_copy(app, win):
    win._password = "secret"
    win.doc.type_text("private")
    pump(app)
    win._safety_copy()
    assert not win._safety.dir.exists()


# ---- settings, PDF ------------------------------------------------------------------


def test_settings_survive_and_ignore_rubbish(tmp_path):
    from phosphor_doc_doc import settings

    settings.save({**settings.DEFAULTS, "author": "Dennis", "safety_minutes": 5})
    assert settings.load()["author"] == "Dennis" and settings.load()["safety_minutes"] == 5
    (settings.config_dir() / "settings.json").write_text('{"safety_minutes": "soon", "x": 1}')
    assert settings.load() == settings.DEFAULTS


def test_pdf_options(app, win, tmp_path):
    from phosphor_doc_doc.ui.windows import PdfOptions

    win.doc.type_text("one")
    win.a_blank_page.trigger()
    pump(app)
    ask = PdfOptions(3, win)
    ask.pages.setText("1-2")
    ask.password.setText("abc")
    ask.again.setText("abc")
    assert win.doc.save_as(tmp_path / "locked.pdf", "pdf", options=ask.options())
    import pypdfium2
    with pytest.raises(pypdfium2.PdfiumError):
        pypdfium2.PdfDocument(tmp_path / "locked.pdf")
    assert len(pypdfium2.PdfDocument(tmp_path / "locked.pdf", password="abc")) == 2
    ask.kind.setCurrentIndex(1)
    assert "EncryptFile" not in ask.options()
    assert win.doc.save_as(tmp_path / "archive.pdf", "pdf", options=PdfOptions(3, win).options())


def test_status_bar(app, win):
    win.doc.type_text("three small words")
    assert wait_until(app, lambda: "3 words" in win.words_label.text() and "character" in win.words_label.text())
    assert wait_until(app, lambda: "English" in win.language_label.text() and win.proof_label.text() == "Spelling on")
