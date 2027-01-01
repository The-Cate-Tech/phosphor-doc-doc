# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""0.1.2: the ways a document could be lost or the program could stop, each closed and held shut.

Found by pressing every key combination, opening files that aren't documents, running two
windows at once and saving in every direction (TESTING.md, "The bug pass of 0.1.2").
"""

import os
import subprocess
import sys
import time
import zipfile
from pathlib import Path
from types import SimpleNamespace

import pytest

pytest.importorskip("PySide6")
from PySide6.QtCore import QEvent, QMimeData, QPoint, Qt, QUrl  # noqa: E402
from PySide6.QtGui import QDropEvent, QInputMethodEvent, QKeyEvent, QKeySequence  # noqa: E402
from PySide6.QtWidgets import QApplication, QMessageBox, QToolBar, QToolButton  # noqa: E402

from phosphor_doc_doc import instances, opening, recent, stuck, updates  # noqa: E402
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


def wait_until(app, ready, seconds=10):
    end = time.time() + seconds
    while time.time() < end and not ready():
        pump(app, 0.05)
    return ready()


@pytest.fixture
def win(app, monkeypatch):
    from phosphor_doc_doc.ui import dialogs, theme
    from phosphor_doc_doc.ui.main_window import MainWindow

    app.setStyleSheet(theme.stylesheet() + dialogs.style())
    w = MainWindow()
    w.said = []                                     # what it would have put in a message window
    monkeypatch.setattr(w, "_cannot", lambda text, detail="": w.said.append(text))
    w.show()
    pump(app)
    w.canvas.setFocus()
    yield w
    w.dialogs.close_all()
    w.canvas.set_document(None)
    w._end_safety()
    w.presence.close()
    if w.doc:
        w.doc.close()
    w.doc = None
    w.hide()
    w.deleteLater()


def text_of(app, win) -> str:
    win.doc.command(".uno:SelectAll")
    pump(app, 0.3)
    found = win.doc.selection()
    win.doc.key(0, 1029 | 8192)         # Ctrl+End: let go of the selection
    pump(app, 0.1)
    return found


def press(app, win, keys: str) -> None:
    k = QKeySequence(keys)[0]
    win.canvas.keyPressEvent(QKeyEvent(QEvent.KeyPress, k.key(), k.keyboardModifiers(), ""))
    pump(app, 0.3)


# ---- charts (the bug that started this pass) ------------------------------------------


@pytest.mark.parametrize("ext, inside", [("docx", "word/charts/"), ("odt", "Object ")])
def test_a_chart_survives_opening_and_saving(app, win, tmp_path, ext, inside):
    """0.1.1 dropped every chart on opening, and then crashed saving the file as .docx."""
    assert win.open_path(str(DATA / "chart.docx"))
    pump(app, 0.5)
    win.doc.type_text("A line above the chart. ")
    pump(app, 0.3)
    out = tmp_path / f"kept.{ext}"
    assert win._write(out, ext)
    assert any(inside in n for n in zipfile.ZipFile(out).namelist())
    again = lok.Document(out)            # and the result opens
    assert again.kind == lok.TEXT
    again.close()
    win.doc.activate()


def test_old_profiles_get_their_charts_back(tmp_path):
    """A profile written by 0.1.1 holds the setting that removed charts; it must be turned off there."""
    profile = tmp_path / "p"
    lok._write_profile(str(profile), "", True)
    xcu = (profile / "user" / "registrymodifications.xcu").read_text()
    assert 'oor:name="DisableActiveContent" oor:op="fuse"><value>false</value>' in xcu
    for name in ("DisableMacrosExecution", "DisablePythonRuntime", "BlockUntrustedRefererLinks"):
        assert f'oor:name="{name}" oor:op="fuse"><value>true</value>' in xcu
    assert 'oor:name="MacroSecurityLevel" oor:op="fuse"><value>3</value>' in xcu
    assert 'oor:name="Link" oor:op="fuse"><value>2</value>' in xcu          # 2 is "never update links"


MACRO = """<?xml version="1.0" encoding="UTF-8"?>
<office:document xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0"
 xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0" xmlns:script="urn:oasis:names:tc:opendocument:xmlns:script:1.0"
 xmlns:xlink="http://www.w3.org/1999/xlink" xmlns:ooo="http://openoffice.org/2004/office"
 office:version="1.3" office:mimetype="application/vnd.oasis.opendocument.text">
 <office:scripts>
  <office:script script:language="ooo:Basic"><ooo:libraries><ooo:library-embedded ooo:name="Standard">
   <ooo:module ooo:name="Module1"><ooo:source-code>Sub Main
 Dim n As Integer
 n = FreeFile
 Open "@MARK@" For Output As #n
 Print #n, "ran"
 Close #n
End Sub</ooo:source-code></ooo:module></ooo:library-embedded></ooo:libraries></office:script>
  <office:event-listeners>
   <script:event-listener script:language="ooo:script" script:event-name="office:load-finished" xlink:href="vnd.sun.star.script:Standard.Module1.Main?language=Basic&amp;location=document" xlink:type="simple"/>
   <script:event-listener script:language="ooo:script" script:event-name="dom:load" xlink:href="vnd.sun.star.script:Standard.Module1.Main?language=Basic&amp;location=document" xlink:type="simple"/>
  </office:event-listeners>
 </office:scripts>
 <office:body><office:text><text:p>Before</text:p>
  <text:section text:name="Linked"><text:section-source xlink:href="@SECRET@" xlink:type="simple" xlink:show="embed" text:filter-name="Text"/><text:p>what the file itself says</text:p></text:section>
 </office:text></office:body>
</office:document>
"""


def test_a_document_still_cannot_run_a_macro_or_pull_in_another_file(app, win, tmp_path):
    """With charts allowed again, the other doors stay shut: a macro bound to "on open" doesn't
    run, and a section linked to a private file doesn't read it. (Weak evidence on its own: no
    setting tried made either happen in this engine. See TESTING.md.)"""
    mark, secret = tmp_path / "ran.txt", tmp_path / "secret.txt"
    secret.write_text("TOP-SECRET-LINE")
    doc = tmp_path / "m.fodt"
    doc.write_text(MACRO.replace("@MARK@", str(mark)).replace("@SECRET@", secret.as_uri()))
    assert win.open_path(str(doc))
    pump(app, 1.5)
    found = text_of(app, win)
    assert not mark.exists()
    assert "TOP-SECRET-LINE" not in found and "what the file itself says" in found


# ---- keys that used to end the program ------------------------------------------------


@pytest.mark.parametrize("keys", ["Ctrl+F4", "Ctrl+Shift+M", "Ctrl+Shift+O", "Ctrl+Shift+J", "Ctrl+Alt+C", "Alt+Shift+E",
                                  "F2", "F5", "F8", "F11", "Insert", "Alt+C", "Ctrl+Shift+F5"])
def test_the_engines_own_shortcuts_dont_reach_it(app, win, keys):
    """Ctrl+F4, Ctrl+Shift+M and Ctrl+Shift+O ended 0.1.1 on the spot, unsaved work and all.
    Others put a comment or a formula in the text, or switched typing off."""
    win.doc.type_text("One ")
    press(app, win, keys)
    assert not win.dialogs.open
    win.doc.type_text("two")
    pump(app, 0.5)
    assert text_of(app, win) == "One two"
    assert win._context == "Text"


def test_ctrl_w_closes_the_window_and_asks_first(app, win, monkeypatch):
    """Ctrl+W, the key for "close this" everywhere, went to the engine, which closed the document
    under the window and took the program down."""
    assert win.a_close.shortcut().toString() == "Ctrl+W"
    asked = []
    monkeypatch.setattr(win, "close", lambda: asked.append(True))
    win.a_close.triggered.disconnect()
    win.a_close.triggered.connect(win.close)
    win.doc.type_text("Unsaved")
    win.a_close.trigger()
    assert asked == [True]
    press(app, win, "Ctrl+W")           # and should it ever reach the page, the engine never sees it
    win.doc.type_text("!")
    pump(app, 0.4)
    assert text_of(app, win) == "Unsaved!"


def test_keys_that_move_and_delete_still_work(app, win):
    win.doc.type_text("Alpha beta gamma")
    press(app, win, "Ctrl+Backspace")
    press(app, win, "Ctrl+Left")
    win.doc.type_text("X")
    pump(app, 0.4)
    assert text_of(app, win) == "Alpha Xbeta "
    assert win._spacing_acts[3].shortcut().toString() == "Ctrl+2"
    win._spacing_acts[3].trigger()      # double line spacing, on the key people know it by
    pump(app, 0.3)
    out = Path(win._safety.dir.parent, "spacing-test.odt")
    assert win.doc.save_as(out, "odt")
    assert 'fo:line-height="200%"' in zipfile.ZipFile(out).read("content.xml").decode()
    out.unlink()


def test_redo_has_both_shortcuts(win):
    assert {s.toString() for s in win.a_redo.shortcuts()} == {"Ctrl+Y", "Ctrl+Shift+Z"}


# ---- emoji and input methods ----------------------------------------------------------


def test_emoji_and_composed_text_arrive_whole(app, win):
    """An emoji became a private-use box: a key event holds one 16-bit unit and an emoji is two."""
    c = win.canvas
    win.doc.type_text("A")
    c.inputMethodEvent(_commit("😀"))
    c.keyPressEvent(QKeyEvent(QEvent.KeyPress, 0, Qt.NoModifier, "🎉"))
    c.inputMethodEvent(_draft("にほ"))
    c.inputMethodEvent(_draft("にほん"))
    pump(app, 0.3)
    assert "にほん" in text_of(app, win)           # shown while it is being put together
    c.inputMethodEvent(_commit("日本"))
    c.inputMethodEvent(_draft("x"))
    c.inputMethodEvent(_draft(""))                 # given up
    win.doc.type_text("é!")
    pump(app, 0.5)
    assert text_of(app, win) == "A😀🎉日本é!"
    assert c.inputMethodQuery(Qt.ImCursorRectangle).height() > 0


def _commit(text):
    e = QInputMethodEvent("", [])
    e.setCommitString(text)
    return e


def _draft(text):
    return QInputMethodEvent(text, [])


# ---- files that aren't documents ------------------------------------------------------


def _files(tmp_path):
    chart = (DATA / "chart.docx").read_bytes()
    made = {
        "cut.docx": chart[:3000], "bytes.dat": bytes(range(256)) * 20, "real.pdf": b"%PDF-1.7\n%\xe2\xe3\xcf\xd3\n1 0 obj\n",
        "photo.png": b"\x89PNG\r\n\x1a\n" + b"\0" * 64, "values.csv": b"a,b\n1,2\n", "BMW.txt": b"BMW makes cars.\n", "PK.txt": b"PK is short for penalty kick.\n",
        "sheet.fods": b'<?xml version="1.0"?><office:document xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" office:mimetype="application/vnd.oasis.opendocument.spreadsheet"/>',
    }
    for name, data in made.items():
        (tmp_path / name).write_bytes(data)
    with zipfile.ZipFile(DATA / "chart.docx") as good, zipfile.ZipFile(tmp_path / "broken-inside.docx", "w") as z:
        for n in good.namelist():
            z.writestr(n, b"<w:document><w:body><w:p>stops here" if n == "word/document.xml" else good.read(n))
    with zipfile.ZipFile(tmp_path / "folder.zip", "w") as z:
        z.writestr("a.txt", "hello")
    with zipfile.ZipFile(tmp_path / "book.xlsx", "w") as z:
        z.writestr("[Content_Types].xml", "<Types/>")
        z.writestr("xl/workbook.xml", "<workbook/>")
    with zipfile.ZipFile(tmp_path / "slides.odp", "w") as z:
        z.writestr("mimetype", "application/vnd.oasis.opendocument.presentation")
    return tmp_path


@pytest.mark.parametrize("name, says", [
    ("cut.docx", "damaged"), ("bytes.dat", "isn't a kind of document"), ("real.pdf", "is a PDF"), ("photo.png", "Insert > Picture"),
    ("values.csv", "spreadsheet"), ("sheet.fods", "is a spreadsheet"), ("folder.zip", "compressed folder"), ("book.xlsx", "is a spreadsheet"),
    ("slides.odp", "is a presentation"), ("broken-inside.docx", "holds its text is broken"), ("gone.odt", "isn't there any more"), ("", "is a folder")])
def test_what_isnt_a_document_is_refused_in_plain_words(tmp_path, name, says):
    with pytest.raises(opening.CannotOpen, match=says):
        opening.check(_files(tmp_path) / name)


@pytest.mark.parametrize("name", ["BMW.txt", "PK.txt"])
def test_a_note_that_starts_like_a_file_signature_is_still_a_note(tmp_path, name):
    assert opening.check(_files(tmp_path) / name).load.name == name


@pytest.mark.parametrize("name", ["cut.docx", "bytes.dat", "folder.zip", "real.pdf", "broken-inside.docx"])
def test_the_window_refuses_them_and_carries_on(app, win, tmp_path, name):
    """A cut-off .docx, a .zip or raw bytes made the engine wait for ever: no window, no message."""
    assert not win.open_path(str(_files(tmp_path) / name))
    assert len(win.said) == 1 and name in win.said[0]
    win.doc.type_text("Still here")
    pump(app, 0.4)
    assert text_of(app, win) == "Still here"


def test_text_from_old_windows_keeps_its_accents(app, win, tmp_path):
    """Notepad's "ANSI" text showed a question mark for every accented letter."""
    note = tmp_path / "letter.txt"
    note.write_bytes("Café, naïve, 5 €, “quoted”\r\n".encode("cp1252"))
    assert win.open_path(str(note))
    pump(app, 0.5)
    assert text_of(app, win).strip() == "Café, naïve, 5 €, “quoted”"
    assert win.doc.path == note and "Windows-1252" in win.statusBar().currentMessage()
    assert win.windowTitle().startswith("letter.txt")
    win.doc.type_text(" ✓")
    pump(app, 0.3)
    assert win.save()
    assert "Café, naïve, 5 €, “quoted” ✓" in note.read_bytes().decode("utf-8")
    copies = Path(os.environ["XDG_STATE_HOME"], "phosphor-doc-doc", "opened")
    win.new_document()
    assert not any(copies.iterdir())             # the readable copy is gone with the document


def test_utf16_text(tmp_path):
    f = tmp_path / "wide.txt"
    f.write_bytes("\ufeffcafé 日本".encode("utf-16-le"))
    ready = opening.check(f)
    assert ready.encoding == "UTF-16" and ready.load.read_text(encoding="utf-8") == "café 日本"
    ready.clean()


def test_a_file_that_gets_stuck_offers_a_way_out(monkeypatch):
    started = []
    monkeypatch.setattr(stuck.subprocess, "Popen", lambda cmd, **k: started.append(cmd) or SimpleNamespace(poll=lambda: None, terminate=lambda: started.append("ended")))
    with stuck.Watch("quick.odt", patience=0.5):
        pass
    time.sleep(0.8)
    assert started == []
    with stuck.Watch("slow.odt", patience=0.2):
        time.sleep(0.6)
    assert started[0][-3:] == ["--stuck", str(os.getpid()), "slow.odt"] and started[-1] == "ended"


def test_the_way_out_ends_only_the_stuck_program(tmp_path):
    """The real second program, against a stand-in that hangs: it must go away when that one does."""
    hung = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
    env = dict(os.environ, QT_QPA_PLATFORM="offscreen", PYTHONPATH=str(Path(__file__).resolve().parent.parent / "src"))
    helper = subprocess.Popen([sys.executable, "-m", "phosphor_doc_doc", "--stuck", str(hung.pid), "big.docx"], env=env)
    time.sleep(2.5)
    assert helper.poll() is None            # waiting, window up
    hung.kill()
    hung.wait()
    assert helper.wait(timeout=10) == 0


# ---- several windows ------------------------------------------------------------------


def test_a_window_can_be_asked_to_come_forward(app, win, monkeypatch):
    came = []
    monkeypatch.setattr(win.presence, "_raised", lambda token: came.append(token))
    pipe = instances.folder() / f"{os.getpid()}.pipe"
    assert instances._tell(pipe, "raise token-123") and instances._tell(pipe, "raise")
    assert wait_until(app, lambda: len(came) == 2) and came == ["token-123", ""]
    assert oct(instances.folder().stat().st_mode & 0o777) == "0o700" and oct(pipe.stat().st_mode & 0o777) == "0o600"


def test_which_window_has_a_file(tmp_path):
    other = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
    d, doc = instances.folder(), tmp_path / "a.odt"
    doc.write_text("x")
    (d / f"{other.pid}.json").write_text('{"path": "%s"}' % doc)
    try:
        assert instances.holder(doc) == other.pid
        assert instances.holder(tmp_path / "b.odt") is None
        assert not instances.bring_forward(other.pid)       # nobody listening: not counted as shown
    finally:
        other.kill()
        other.wait()
    assert instances.holder(doc) is None                    # a window that is gone holds nothing
    assert not (d / f"{other.pid}.json").exists()


def test_opening_never_replaces_work(app, win, tmp_path, monkeypatch):
    spawned, shown = [], []
    monkeypatch.setattr(instances, "new_window", lambda paths=(): spawned.append(list(paths)) or True)
    a, b = tmp_path / "a.odt", tmp_path / "b.odt"
    for f in (a, b):
        win.doc.save_as(f, "odt")
    assert win.is_blank()
    assert win.open_file(str(a)) and spawned == [] and win.doc.path == a      # an unused window takes the file
    assert not win.is_blank()
    assert win.open_file(str(b)) and spawned == [[str(b)]] and win.doc.path == a    # a used one starts another
    monkeypatch.setattr(win, "_come_forward", lambda token: shown.append("me"))
    assert win.open_file(str(a)) and shown == ["me"] and len(spawned) == 1    # its own file: nothing new
    monkeypatch.setattr(instances, "holder", lambda p: 4242)
    monkeypatch.setattr(instances, "bring_forward", lambda pid: shown.append(pid) or True)
    assert win.open_file(str(b)) and shown == ["me", 4242] and len(spawned) == 1    # open elsewhere: shown there
    win.a_new.trigger()
    assert spawned[-1] == [] and win.doc.path == a                              # New is a new window too


def test_dropping_files_opens_them(app, win, tmp_path, monkeypatch):
    opened = []
    monkeypatch.setattr(win, "open_file", lambda p: opened.append(p) or True)
    data = QMimeData()
    data.setUrls([QUrl.fromLocalFile(str(tmp_path / "x.odt")), QUrl("https://example.org/y.odt")])
    win.canvas.dropEvent(QDropEvent(QPoint(50, 50), Qt.CopyAction, data, Qt.LeftButton, Qt.NoModifier))
    assert opened == [str(tmp_path / "x.odt")]          # only files on this computer


def test_saving_over_a_file_another_window_has_is_refused(app, win, tmp_path, monkeypatch):
    """Two windows on one file: the last to save silently undid the other's work."""
    target = tmp_path / "shared.odt"
    target.write_text("theirs")
    monkeypatch.setattr(instances, "holder", lambda p: 4242 if Path(p) == target else None)
    monkeypatch.setattr(instances, "bring_forward", lambda pid: True)
    win.doc.type_text("mine")
    assert not win._write(target, "odt")
    assert target.read_text() == "theirs" and "another Doc-Docs window" in win.said[0]


def test_a_file_changed_by_another_program_isnt_overwritten_unasked(app, win, tmp_path, monkeypatch):
    f = tmp_path / "plan.odt"
    win.doc.type_text("first")
    assert win._write(f, "odt")
    win.doc.type_text(" more")
    pump(app, 0.3)
    assert win.save()                                   # its own saves never trigger the question
    time.sleep(0.02)
    f.write_bytes(f.read_bytes() + b"\n")               # a sync tool or another editor
    asked = []
    monkeypatch.setattr(QMessageBox, "exec", lambda box: asked.append(box.text()) or 0)
    win.doc.type_text(" again")
    pump(app, 0.3)
    size = f.stat().st_size
    assert not win.save() and f.stat().st_size == size and "changed by another program" in asked[0]


def test_a_save_that_fails_says_why(app, win, tmp_path):
    """Run as an ordinary account, as on Petra: root may write anywhere, so as root only the first half
    says anything. (Until 2026-12-31 this was only ever run as root, and its first line was wrong.)"""
    win.doc.type_text("Keep me")
    # A folder that has gone is made again by the engine, and the work is saved: nothing to complain of.
    gone = tmp_path / "no-such-folder" / "x.odt"
    assert win._write(gone, "odt") and gone.is_file() and not win.said
    # A place where no folder can be made: the save fails, and says so.
    (tmp_path / "a-file").write_text("not a folder")
    assert not win._write(tmp_path / "a-file" / "x.odt", "odt")
    assert "Could not save x.odt" in win.said[-1] and "Your work is still here" in win.said[-1]
    locked = tmp_path / "locked"
    locked.mkdir()
    locked.chmod(0o500)
    if os.getuid():                     # root may write anywhere
        assert not win._write(locked / "x.odt", "odt") and "permission" in win.said[-1]
    locked.chmod(0o700)
    pump(app, 0.3)
    assert text_of(app, win) == "Keep me"


def test_a_safety_copy_is_made_before_writing_another_programs_format(app, win, tmp_path, monkeypatch):
    win.doc.type_text("words")
    assert wait_until(app, lambda: win._modified)
    copies = []
    monkeypatch.setattr(win._safety, "write", lambda doc: copies.append(True) or True)
    saver = win._safety
    assert win._write(tmp_path / "out.docx", "docx") and copies == [True]
    assert saver is not win._safety


# ---- recent files ---------------------------------------------------------------------


def test_recent_files(app, win, tmp_path):
    recent.clear()
    files = [tmp_path / f"{n}.odt" for n in "abc"]
    for f in files:
        assert win._write(f, "odt")
    assert recent.load() == [str(f) for f in reversed(files)]
    files[1].unlink()
    win._fill_recent()
    shown = [a.text() for a in win.recent_menu.actions() if a.text()]
    assert shown[0].startswith("c.odt") and shown[1].startswith("a.odt") and shown[-1] == "Clear This List" and len(shown) == 3
    assert oct(Path(os.environ["XDG_STATE_HOME"], "phosphor-doc-doc", "recent.json").stat().st_mode & 0o777) == "0o600"
    win.settings["recent"] = False
    recent.clear()
    assert win._write(tmp_path / "d.odt", "odt") and recent.load() == []      # switched off: nothing is kept
    win.settings["recent"] = True


# ---- updates --------------------------------------------------------------------------


def _dnf(code, out="", err=""):
    return lambda *a, **k: SimpleNamespace(returncode=code, stdout=out, stderr=err)


def _none(name):
    return None


def _tools(pk=None, dnf=None):
    """Stand-ins for pkcon and dnf, and a record of which were asked."""
    asked = []

    def run(ask, **k):
        if "repoquery" in ask:          # "where did this copy come from": this computer's own records
            return SimpleNamespace(returncode=0, stdout="phosphor\n", stderr="")
        asked.append(ask[0])
        reply = pk if ask[0] == "pkcon" else dnf
        if reply is None:
            raise FileNotFoundError(ask[0])
        return SimpleNamespace(returncode=reply[0], stdout=reply[1], stderr="")
    return run, asked


def test_update_check_asks_packagekit_first():
    """The suite's standard since 2026-12-30: PackageKit has the keys an ordinary account's dnf lacks."""
    have = lambda name: "/usr/bin/" + name      # noqa: E731
    run, asked = _tools(pk=(5, "There are no updates available at this time.\n"))
    assert updates.newer(run, have) is None and asked == ["pkcon"]
    listed = ("Bug fix      phosphor-mic-0.2.0-1.el10.x86_64 (phosphor)\n"
              "Available    phosphor-doc-doc-0.1.3-1.el10.x86_64 (phosphor)    Write and edit documents\n")
    run, asked = _tools(pk=(0, listed))
    assert updates.newer(run, have) == "0.1.3" and asked == ["pkcon"]
    run, asked = _tools(pk=(0, "Available    phosphor-doc-doc-extras-1.0-1.el10.noarch (phosphor)\n"))
    assert updates.newer(run, have) is None             # another package whose name only starts the same
    # PackageKit there but failing, or not there at all: dnf answers.
    run, asked = _tools(pk=(1, "Failed to contact PackageKit"), dnf=(100, "\nphosphor-doc-doc.x86_64  0.1.3-1.el10  phosphor\n"))
    assert updates.newer(run, have) == "0.1.3" and asked == ["pkcon", "dnf"]
    run, asked = _tools(dnf=(0, ""))
    assert updates.newer(run, _none) is None and asked == ["dnf"]


def test_a_copy_from_a_single_file_is_never_called_newest(app):
    """Installed from a downloaded .rpm, no software source carries it: "nothing waiting" means nothing."""
    from phosphor_doc_doc.ui.windows import UpdateWindow

    def run(ask, **k):
        if "repoquery" in ask:
            return SimpleNamespace(returncode=0, stdout="@commandline\n", stderr="")
        return SimpleNamespace(returncode=5 if ask[0] == "pkcon" else 0, stdout="", stderr="")
    with pytest.raises(updates.NotFollowed):
        updates.newer(run, lambda name: "/usr/bin/" + name)
    with pytest.raises(updates.NotFollowed):
        updates.newer(run, _none)
    w = UpdateWindow("0.1.2", check=lambda: updates.newer(run, _none), packaged=True)
    assert wait_until(app, lambda: "doesn't look for its updates" in w.said.text(), 5)
    assert "newest" not in w.said.text() and not w.action.isHidden()
    w.close()

    def from_repo(ask, **k):
        return SimpleNamespace(returncode=5 if ask[0] == "pkcon" else 0, stdout="phosphor\n" if "repoquery" in ask else "", stderr="")
    assert updates.newer(from_repo, lambda name: "/usr/bin/" + name) is None


def test_the_software_app_fits_the_desktop(monkeypatch):
    started = []
    have = lambda name: "/usr/bin/" + name      # noqa: E731
    monkeypatch.setenv("XDG_CURRENT_DESKTOP", "KDE")
    assert updates.open_software(have, lambda cmd, **k: started.append(cmd))
    monkeypatch.setenv("XDG_CURRENT_DESKTOP", "GNOME")
    assert updates.open_software(have, lambda cmd, **k: started.append(cmd))
    assert started == [["/usr/bin/plasma-discover", "--mode", "update"], ["/usr/bin/gnome-software", "--mode=updates"]]
    assert not updates.open_software(_none, lambda cmd, **k: started.append(cmd))


def test_update_check_reads_dnf():
    assert updates.newer(_dnf(0), _none) is None
    assert updates.newer(_dnf(100, "\nphosphor-doc-doc.x86_64    0.1.3-1.el10    phosphor\n"), _none) == "0.1.3"
    with pytest.raises(updates.CheckError):
        updates.newer(_dnf(1, err="Error: Failed to download metadata for repo 'phosphor'"), _none)
    # dnf skips a repository whose key this account's cache lacks, and then says "nothing to
    # update". That must never be reported as "you have the newest".
    with pytest.raises(updates.CheckError):
        updates.newer(_dnf(0, err="Importing GPG key 0xA53D7305 ... Ignoring repositories: phosphor"), _none)

    def gone(*a, **k):
        raise FileNotFoundError("dnf")
    with pytest.raises(updates.CheckError):
        updates.newer(gone, _none)


@pytest.mark.parametrize("check, packaged, says", [
    (lambda: None, True, "is the newest"), (lambda: "0.1.3", True, "0.1.3 is ready"), (lambda: None, False, "wasn't installed from the Phosphor repository")])
def test_update_window(app, check, packaged, says):
    from phosphor_doc_doc.ui.windows import UpdateWindow
    w = UpdateWindow("0.1.2", check=check, packaged=packaged)
    assert wait_until(app, lambda: says in w.said.text(), 5)
    w.close()


def test_update_window_never_claims_newest_after_an_error(app):
    from phosphor_doc_doc.ui.windows import UpdateWindow

    def fail():
        raise updates.CheckError("This account can't ask the software source by itself.")
    w = UpdateWindow("0.1.2", check=fail, packaged=True)
    assert wait_until(app, lambda: "couldn't find out" in w.said.text(), 5) and not w.action.isHidden()
    w.close()


# ---- the window -----------------------------------------------------------------------


def test_the_style_box_shows_the_real_style(app, win):
    """In a table cell it kept showing whatever the last paragraph outside had."""
    win.style_box.setCurrentText("Heading 1")
    win._apply_style()
    win.doc.type_text("Title\n")
    win.insert_table(2, 2)
    assert wait_until(app, lambda: win.style_box.placeholderText() == "Table Contents")
    assert win.style_box.currentIndex() == -1


def test_buttons_that_dont_fit_can_be_reached(app, win):
    """In a narrow window the hidden buttons' "more" arrow was dark on a dark bar."""
    bars = win.findChildren(QToolBar)
    assert len(bars) == 2
    for bar in bars:
        more = bar.findChild(QToolButton, "qt_toolbar_ext_button")
        assert more is not None and not more.icon().isNull() and more.toolTip() == "More"


def test_no_characters_stand_in_for_icons(win):
    """A stock Rocky font set shows an empty box for ✕, ‹ and •."""
    src = Path(__file__).resolve().parent.parent / "src" / "phosphor_doc_doc" / "ui"
    for f in src.glob("*.py"):
        assert not set("✕‹›●•◀▶✓✔") & set(f.read_text()), f.name
    assert "[*]" in win.windowTitle() and not win.isWindowModified()


def test_shortcut_list_comes_from_the_menus(app, win, monkeypatch):
    from phosphor_doc_doc.ui import windows
    seen = []
    monkeypatch.setattr(windows.ShortcutsWindow, "exec", lambda self: seen.append(self) or 0)
    win.a_keys.trigger()
    labels = [w.text() for w in seen[0].findChildren(type(win.page_label))]
    for wanted in ("Save", "Ctrl+S", "Close", "Ctrl+W", "Go to Page", "Spelling", "F7", "Ctrl+Y or Ctrl+Shift+Z"):
        assert wanted in labels, wanted


def test_the_byline_and_american_spelling(win):
    from phosphor_doc_doc import __version__
    assert win.byline.text() == f"Phosphor Doc-Docs {__version__}  ·  By Dennis Godowsky, a.k.a. Cate-Tech"
    texts = {a.text() for a in win.findChildren(type(win.a_new))} | {win.ink_button.toolTip()}
    assert "Center" in texts and "Text color" in texts and not {"Centre", "Text colour"} & texts


def test_the_spelling_window_corrects(app, win):
    from PySide6.QtWidgets import QPushButton
    win.doc.type_text("Teh garden is ready.")
    win.doc.command(".uno:GoToStartOfDoc")
    pump(app, 0.5)
    win.a_spelling.trigger()
    assert wait_until(app, lambda: any(d.windowTitle().startswith("Spelling") for d in win.dialogs.open.values()))
    box = next(d for d in win.dialogs.open.values() if d.windowTitle().startswith("Spelling"))
    pump(app, 0.5)
    correct = next(b for b in box.findChildren(QPushButton) if b.text().replace("&", "") == "Correct")
    correct.click()             # at the last mistake the engine asks one more thing: this froze the program
    assert wait_until(app, lambda: any(d.is_message for d in win.dialogs.open.values()))
    note = next(d for d in win.dialogs.open.values() if d.is_message)
    next(b for b in note.findChildren(QPushButton) if b.text().replace("&", "") == "OK").click()
    assert wait_until(app, lambda: not any(d.is_message for d in win.dialogs.open.values()))
    win.dialogs.close_all()
    pump(app, 0.4)
    found = text_of(app, win)
    assert "Teh" not in found and found.endswith("garden is ready.")


def test_a_question_from_the_engine_reads_as_words(app, win):
    """It came as an empty-looking text box with the question typed into it."""
    from PySide6.QtWidgets import QLabel, QPlainTextEdit
    win.doc.type_text("Teh end.\n")
    pump(app, 0.4)
    win.a_spelling.trigger()            # from the end of the text the engine first asks whether to start over
    assert wait_until(app, lambda: any(d.is_message for d in win.dialogs.open.values()))
    box = next(d for d in win.dialogs.open.values() if d.is_message)
    assert not box.findChildren(QPlainTextEdit)
    assert any("beginning" in w.text() for w in box.findChildren(QLabel))
    win.dialogs.close_all()


def test_footnote_and_go_to_page(app, win, tmp_path):
    win.doc.type_text("Body text")
    win.a_footnote.trigger()
    pump(app, 0.4)
    win.doc.type_text("The note.")
    pump(app, 0.4)
    assert wait_until(app, lambda: win.style_box.placeholderText() == "Footnote")
    out = tmp_path / "n.odt"
    assert win.doc.save_as(out, "odt")
    assert "<text:note-body>" in zipfile.ZipFile(out).read("content.xml").decode()
    win.a_goto.trigger()
    assert wait_until(app, lambda: any(d.windowTitle() == "Go to Page" for d in win.dialogs.open.values()))
    win.dialogs.close_all()


def test_new_documents_have_one_family_of_type(app, win, tmp_path):
    """Headings came in a different typeface from the text under them."""
    out = tmp_path / "s.odt"
    assert win.doc.save_as(out, "odt")
    styles = zipfile.ZipFile(out).read("styles.xml").decode()
    import re
    heading = re.search(r'<style:style style:name="Heading" .*?</style:style>', styles, re.S)[0]
    assert f'style:font-name="{lok.DEFAULT_FONT}"' in heading
    for name in ("Title", "Heading_20_1", "Heading_20_2", "Heading_20_3"):
        own = re.search(rf'<style:style style:name="{name}" .*?</style:style>', styles, re.S)[0]
        assert "font-name" not in own               # no typeface of their own: they take the text's
    # After a heading the engine continues in its "Body Text" style: here that looks like Body, and is called Body.
    win.style_box.setCurrentText("Heading 1")
    win._apply_style()
    win.doc.type_text("Head\nUnder it")
    assert wait_until(app, lambda: win.style_box.currentText() == "Body" and win.style_box.currentIndex() == 0)
    assert win.doc.save_as(out, "odt")
    body = re.search(r'<style:style style:name="Text_20_body" .*?</style:style>', zipfile.ZipFile(out).read("styles.xml").decode(), re.S)[0]
    assert 'fo:margin-bottom="0in"' in body and 'fo:line-height="100%"' in body


def test_a_document_is_not_closed_under_an_answer_still_in_the_engine(app):
    """The 0.1.2 build stopped on Petra here: a dialog's answer was still inside the engine, on its
    own thread, when the document was closed. A slow machine never showed it. This makes the
    answer slow on purpose, so the order is the same everywhere."""
    import threading
    doc = lok.Document.new()
    order = []

    class Slow:
        def __init__(self, lib):
            self._lib = lib

        def __getattr__(self, name):
            return getattr(self._lib, name)

        def pdd_dialog(self, *a):
            time.sleep(0.6)
            order.append("answered")

        def pdd_close(self, d):
            order.append("closed")
            return self._lib.pdd_close(d)

    doc._lib = Slow(doc._lib)
    t = threading.Thread(target=doc.dialog, args=("1", {"id": "x"}), daemon=True)
    t.start()
    time.sleep(0.1)                     # the answer is inside the engine now
    doc.close()
    assert order == ["answered", "closed"]
    doc.dialog("1", {"id": "x"})        # after closing: nothing happens, and nothing breaks
    assert order == ["answered", "closed"]

    # An answer that never comes back (a question nobody answered): the document is left alone.
    held = lok.Document.new()
    held.PATIENCE = 0.3
    gate = threading.Event()
    seen = []

    class Stuck(Slow):
        def pdd_dialog(self, *a):
            gate.wait(5)

        def pdd_close(self, d):
            seen.append("closed")
            return self._lib.pdd_close(d)

    real = held._lib
    held._lib = Stuck(real)
    threading.Thread(target=held.dialog, args=("1", {"id": "x"}), daemon=True).start()
    time.sleep(0.1)
    held.close()
    assert seen == []
    gate.set()
