# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""phosphor-doc-doc --selftest: prove an installed copy works, without touching your files.

Uses a throwaway profile and folder. Runs without a display unless QT_QPA_PLATFORM is set. The
package builds run it, and so can anyone who wants to know whether their install is healthy.
"""

from __future__ import annotations

import os
import re
import sys
import tempfile
import time
import zipfile
from pathlib import Path


def _checks(folder: Path):
    from PySide6.QtWidgets import QApplication

    from .engine import lok
    from .ui import theme
    from .ui.main_window import MainWindow

    app = QApplication(sys.argv[:1])
    app.setStyleSheet(theme.stylesheet())

    def pump(seconds):
        end = time.time() + seconds
        while time.time() < end:
            app.processEvents()
            time.sleep(0.01)

    win = MainWindow()
    win.show()
    pump(1.0)
    yield "window opens", win.isVisible() and win.doc is not None
    before = win.canvas.viewport().grab().toImage()
    win.doc.type_text("Plain words. ")
    win.a_bold.trigger()
    pump(0.3)
    win.doc.type_text("Bold words.")
    pump(1.0)
    yield "the page changes while typing", win.canvas.viewport().grab().toImage() != before
    docx = folder / "a.docx"
    win.doc.save_as(docx, "docx")
    xml = zipfile.ZipFile(docx).read("word/document.xml").decode()
    yield "bold is saved", re.search(r"<w:b/>.*?Bold words", xml, re.S) is not None
    for ext in ("odt", "docx", "doc", "rtf", "txt"):
        path = folder / f"b.{ext}"
        ok = win.doc.save_as(path, ext)
        doc = lok.Document(path)
        doc.command(".uno:SelectAll")
        pump(0.4)
        text = doc.selection()
        doc.close()
        yield f".{ext} saves and reopens", ok and "Plain words. Bold words." in text
    pdf = folder / "c.pdf"
    yield "PDF export", win.doc.save_as(pdf, "pdf") and pdf.read_bytes()[:5] == b"%PDF-"
    from .ui.windows import Preview

    preview = Preview(str(pdf))
    yield "print preview", preview.count == 1 and not preview.image(1, 200).isNull()
    preview.close_file()
    win.a_paragraph.trigger()
    pump(1.5)
    yield "dialogs open", bool(win.dialogs.open)
    win.dialogs.close_all()
    # 0.1.2: the faults the bug pass found, checked in the copy that is actually installed.
    made = lok.Document.new()
    made.command(".uno:InsertObjectChart")
    pump(1.5)
    first, again = folder / "chart.docx", folder / "chart-again.docx"
    ok = made.save_as(first, "docx")
    made.close()
    doc = lok.Document(first)
    pump(0.5)
    ok = ok and doc.save_as(again, "docx")
    doc.close()
    yield "a chart survives opening and saving", ok and any(
        n.startswith("word/charts/") for n in zipfile.ZipFile(again).namelist())
    win.doc.command(".uno:GoToEndOfDoc")
    win.doc.commit("\U0001F600")
    pump(0.5)
    win.doc.command(".uno:SelectAll")
    pump(0.4)
    yield "an emoji is typed whole", "\U0001F600" in win.doc.selection()
    from . import opening

    broken = folder / "cut-off.docx"
    broken.write_bytes(docx.read_bytes()[:900])
    try:
        opening.check(broken)
        refused = False
    except opening.CannotOpen:
        refused = True
    yield "a damaged file is refused, not opened", refused
    from PySide6.QtGui import QKeySequence

    keys = [a.shortcut().toString() for a in win.findChildren(type(win.a_bold)) if not a.shortcut().isEmpty()]
    yield "Ctrl+W belongs to the window", QKeySequence("Ctrl+W").toString() in keys
    bundle = Path(__file__).resolve().parents[5]
    if (bundle / "engine").is_dir():    # a packaged copy, not a source checkout
        notices = bundle / "doc" / "licenses" / "README.txt"
        yield "licence notices are ours", "inside Phosphor Doc-Docs" in notices.read_text()


def run() -> int:
    from . import __version__

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    failed = 0
    with tempfile.TemporaryDirectory(prefix="pdd-selftest-") as tmp:
        os.environ["XDG_CONFIG_HOME"] = os.environ["XDG_STATE_HOME"] = tmp
        print(f"Phosphor Doc-Docs {__version__} selftest")
        try:
            for name, ok in _checks(Path(tmp)):
                print(f"  {'ok    ' if ok else 'FAILED'}  {name}", flush=True)
                failed += not ok
        except Exception as e:
            print(f"  FAILED  {type(e).__name__}: {e}")
            failed += 1
    print("selftest: " + ("all passed" if not failed else f"{failed} failed"))
    sys.stdout.flush()
    os._exit(1 if failed else 0)   # the engine's own exit handlers crash (DECISIONS D16)
