# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""The main window: one menu bar, one toolbar, the page, one status line."""

from __future__ import annotations

import json
import os
from pathlib import Path

import qtawesome as qta
from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QAction, QActionGroup, QFont, QIcon, QKeySequence
from PySide6.QtWidgets import (
    QComboBox, QFileDialog, QFontComboBox, QLabel, QMainWindow, QMessageBox, QSlider, QToolBar,
)

from .. import __version__
from ..engine import lok
from . import theme
from .canvas import Canvas

APP_NAME = "Phosphor Doc-Docs"

OPEN_FILTER = (
    "Documents (*.odt *.fodt *.docx *.doc *.dot *.dotx *.rtf *.txt *.wpd *.wps *.wri *.sxw *.sdw *.abw *.lwp *.pages *.html *.htm);;"
    "OpenDocument (*.odt *.fodt);;Word (*.docx *.doc *.dot *.dotx);;Rich Text (*.rtf);;"
    "WordPerfect (*.wpd);;Microsoft Works (*.wps);;Plain text (*.txt);;All files (*)"
)
SAVE_FILTERS = {
    "OpenDocument Text (*.odt)": "odt",
    "Word 2007 and later (*.docx)": "docx",
    "Word 97-2003 (*.doc)": "doc",
    "Rich Text (*.rtf)": "rtf",
    "Plain text (*.txt)": "txt",
}
# Shown name -> the engine's style name
STYLES = {
    "Body": "Standard",
    "Title": "Title",
    "Subtitle": "Subtitle",
    "Heading 1": "Heading 1",
    "Heading 2": "Heading 2",
    "Heading 3": "Heading 3",
    "Quotation": "Quotations",
    "Preformatted": "Preformatted Text",
}
SIZES = ["8", "9", "10", "10.5", "11", "12", "14", "16", "18", "20", "24", "28", "36", "48", "72"]


def _arg(name: str, kind: str, value) -> str:
    return json.dumps({name: {"type": kind, "value": value}})


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.doc: lok.Document | None = None
        self._modified = False
        self._syncing = False
        self.setWindowIcon(QIcon(str(Path(__file__).resolve().parent.parent / "assets" / "phosphor-doc-doc.svg")))
        self.resize(1180, 860)
        self.canvas = Canvas(self)
        self.canvas.state_changed.connect(self._on_state)
        self.canvas.zoom_changed = self._show_zoom
        self.setCentralWidget(self.canvas)
        self._build_actions()
        self._build_menus()
        self._build_toolbar()
        self._build_status()
        self.new_document()

    # ---- construction ---------------------------------------------------------------

    def _act(self, text, icon=None, shortcut=None, slot=None, uno=None, checkable=False, tip=None):
        a = QAction(text, self)
        if icon:
            a.setIcon(qta.icon(icon, color=theme.LABEL, color_active=theme.HOVER_FG, color_disabled=theme.DISABLED))
        if shortcut:
            a.setShortcut(QKeySequence(shortcut))
            a.setShortcutContext(Qt.WindowShortcut)
        a.setCheckable(checkable)
        a.setToolTip(f"{tip or text}" + (f"  ({QKeySequence(shortcut).toString(QKeySequence.NativeText)})" if shortcut else ""))
        if uno:
            a.setData(uno)
            a.triggered.connect(lambda _=False, u=uno: self._uno(u))
        elif slot:
            a.triggered.connect(slot)
        return a

    def _on_canvas(self, slot):
        """Run a canvas action from a menu, button or shortcut, then go back to the page."""
        def run(_=False):
            slot()
            self.canvas.setFocus()
        return run

    def _build_actions(self):
        A = self._act
        self.a_new = A("New", "ph.file", QKeySequence.New, self.new_document)
        self.a_open = A("Open…", "ph.folder-open", QKeySequence.Open, self.open_dialog)
        self.a_save = A("Save", "ph.floppy-disk", QKeySequence.Save, self.save)
        self.a_save_as = A("Save As…", None, QKeySequence.SaveAs, self.save_as)
        self.a_pdf = A("Export as PDF…", "ph.file-pdf", None, self.export_pdf)
        self.a_quit = A("Quit", None, QKeySequence.Quit, self.close)
        self.a_undo = A("Undo", "ph.arrow-counter-clockwise", QKeySequence.Undo, uno=".uno:Undo")
        self.a_redo = A("Redo", "ph.arrow-clockwise", QKeySequence.Redo, uno=".uno:Redo")
        self.a_cut = A("Cut", "ph.scissors", "Ctrl+X", self._on_canvas(self.canvas.cut))
        self.a_copy = A("Copy", "ph.copy", "Ctrl+C", self._on_canvas(self.canvas.copy))
        self.a_paste = A("Paste", "ph.clipboard", "Ctrl+V", self._on_canvas(self.canvas.paste))
        self.a_paste_plain = A("Paste Without Formatting", None, "Ctrl+Shift+V", self._on_canvas(self.canvas.paste_plain))
        self.a_all = A("Select All", None, QKeySequence.SelectAll, uno=".uno:SelectAll")
        self.a_bold = A("Bold", "ph.text-bolder", QKeySequence.Bold, uno=".uno:Bold", checkable=True)
        self.a_italic = A("Italic", "ph.text-italic", QKeySequence.Italic, uno=".uno:Italic", checkable=True)
        self.a_under = A("Underline", "ph.text-underline", QKeySequence.Underline, uno=".uno:Underline", checkable=True)
        self.a_left = A("Align Left", "ph.text-align-left", "Ctrl+L", uno=".uno:LeftPara", checkable=True)
        self.a_centre = A("Centre", "ph.text-align-center", "Ctrl+E", uno=".uno:CenterPara", checkable=True)
        self.a_right = A("Align Right", "ph.text-align-right", "Ctrl+R", uno=".uno:RightPara", checkable=True)
        self.a_justify = A("Justify", "ph.text-align-justify", "Ctrl+J", uno=".uno:JustifyPara", checkable=True)
        self.a_bullets = A("Bulleted List", "ph.list-bullets", None, uno=".uno:DefaultBullet", checkable=True)
        self.a_numbers = A("Numbered List", "ph.list-numbers", None, uno=".uno:DefaultNumbering", checkable=True)
        self.a_spell = A("Check Spelling as You Type", None, None, uno=".uno:SpellOnline", checkable=True)
        self.a_zoom_in = A("Zoom In", None, QKeySequence.ZoomIn, lambda: self._zoom_to(self.canvas.zoom * 1.1))
        self.a_zoom_out = A("Zoom Out", None, QKeySequence.ZoomOut, lambda: self._zoom_to(self.canvas.zoom / 1.1))
        self.a_zoom_100 = A("Actual Size", None, "Ctrl+0", lambda: self._zoom_to(1.0))
        self._checks = {a.data(): a for a in (
            self.a_bold, self.a_italic, self.a_under, self.a_left, self.a_centre, self.a_right,
            self.a_justify, self.a_bullets, self.a_numbers, self.a_spell)}

    def _build_menus(self):
        bar = self.menuBar()
        m = bar.addMenu("File")
        m.addActions([self.a_new, self.a_open])
        m.addSeparator()
        m.addActions([self.a_save, self.a_save_as, self.a_pdf])
        m.addSeparator()
        m.addAction(self.a_quit)
        m = bar.addMenu("Edit")
        m.addActions([self.a_undo, self.a_redo])
        m.addSeparator()
        m.addActions([self.a_cut, self.a_copy, self.a_paste, self.a_paste_plain, self.a_all])
        m = bar.addMenu("View")
        group = QActionGroup(self)
        for key, mode in theme.PAGE_MODES.items():
            a = QAction(mode["label"], self, checkable=True, checked=key == theme.DEFAULT_PAGE_MODE)
            a.triggered.connect(lambda _=False, k=key: self.canvas.set_page_mode(k))
            group.addAction(a)
            m.addAction(a)
        m.addSeparator()
        m.addActions([self.a_zoom_in, self.a_zoom_out, self.a_zoom_100])
        m = bar.addMenu("Format")
        m.addActions([self.a_bold, self.a_italic, self.a_under])
        m.addSeparator()
        m.addActions([self.a_left, self.a_centre, self.a_right, self.a_justify])
        m.addSeparator()
        m.addActions([self.a_bullets, self.a_numbers])
        m = bar.addMenu("Tools")
        m.addAction(self.a_spell)
        m = bar.addMenu("Help")
        m.addAction(QAction("About Phosphor Doc-Docs", self, triggered=self.about))

    def _build_toolbar(self):
        tb = QToolBar("Main", self)
        tb.setMovable(False)
        tb.setIconSize(QSize(18, 18))
        tb.setContextMenuPolicy(Qt.PreventContextMenu)
        self.addToolBar(tb)
        tb.addActions([self.a_undo, self.a_redo])
        tb.addSeparator()
        tb.addActions([self.a_cut, self.a_copy, self.a_paste])
        tb.addSeparator()
        self.style_box = QComboBox()
        self.style_box.addItems(STYLES)
        self.style_box.setMinimumWidth(118)
        self.style_box.setToolTip("Paragraph style")
        self.style_box.activated.connect(self._apply_style)
        tb.addWidget(self.style_box)
        self.font_box = QFontComboBox()
        self.font_box.setMaximumWidth(190)
        self.font_box.setToolTip("Font")
        self.font_box.activated.connect(self._apply_font)
        tb.addWidget(self.font_box)
        self.size_box = QComboBox()
        self.size_box.setEditable(True)
        self.size_box.addItems(SIZES)
        self.size_box.setFixedWidth(64)
        self.size_box.setToolTip("Font size")
        self.size_box.activated.connect(self._apply_size)
        self.size_box.lineEdit().returnPressed.connect(self._apply_size)
        tb.addWidget(self.size_box)
        tb.addSeparator()
        tb.addActions([self.a_bold, self.a_italic, self.a_under])
        tb.addSeparator()
        tb.addActions([self.a_left, self.a_centre, self.a_right, self.a_justify])
        tb.addSeparator()
        tb.addActions([self.a_bullets, self.a_numbers])
        for w in (self.style_box, self.font_box, self.size_box):
            w.setFocusPolicy(Qt.ClickFocus)

    def _build_status(self):
        sb = self.statusBar()
        sb.setSizeGripEnabled(False)
        self.page_label, self.words_label = QLabel("Page 1 of 1"), QLabel("")
        sb.addWidget(self.page_label)
        sb.addWidget(self.words_label)
        self.zoom_label = QLabel("100%")
        self.zoom_slider = QSlider(Qt.Horizontal)
        self.zoom_slider.setRange(30, 300)
        self.zoom_slider.setValue(100)
        self.zoom_slider.setFixedWidth(120)
        self.zoom_slider.setFocusPolicy(Qt.NoFocus)
        self.zoom_slider.valueChanged.connect(lambda v: self._zoom_to(v / 100))
        sb.addPermanentWidget(self.zoom_slider)
        sb.addPermanentWidget(self.zoom_label)

    # ---- engine commands ------------------------------------------------------------

    def _uno(self, command: str, args: str | None = None) -> None:
        if self.doc:
            self.doc.command(command, args)
        self.canvas.setFocus()

    def _apply_style(self, *_):
        args = {"Style": {"type": "string", "value": STYLES[self.style_box.currentText()]},
                "FamilyName": {"type": "string", "value": "ParagraphStyles"}}
        self._uno(".uno:StyleApply", json.dumps(args))

    def _apply_font(self, *_):
        self._uno(".uno:CharFontName", _arg("CharFontName.FamilyName", "string", self.font_box.currentFont().family()))

    def _apply_size(self, *_):
        try:
            size = float(self.size_box.currentText().replace(",", "."))
        except ValueError:
            return
        if 2 <= size <= 400:
            self._uno(".uno:FontHeight", _arg("FontHeight.Height", "float", str(size)))

    def _on_state(self, name: str, value: str) -> None:
        self._syncing = True
        try:
            if name in self._checks:
                self._checks[name].setChecked(value == "true")
            elif name == ".uno:CharFontName" and value:
                self.font_box.setCurrentFont(QFont(value))
            elif name == ".uno:FontHeight" and value:
                self.size_box.setEditText(value.split()[0].rstrip("0").rstrip(".") if "." in value else value.split()[0])
            elif name == ".uno:StyleApply" and value:
                shown = next((k for k, v in STYLES.items() if v == value or k == value), None)
                if value == "Default Paragraph Style":
                    shown = "Body"
                if shown:
                    self.style_box.setCurrentText(shown)
            elif name == ".uno:StatePageNumber":
                self.page_label.setText(value)
            elif name == ".uno:StateWordCount":
                self.words_label.setText(value)
            elif name == ".uno:ModifiedStatus":
                self._modified = value == "true"
                self._retitle()
            elif name in (".uno:Undo", ".uno:Redo"):
                (self.a_undo if name.endswith("Undo") else self.a_redo).setEnabled(value != "disabled")
        finally:
            self._syncing = False

    # ---- view -----------------------------------------------------------------------

    def _zoom_to(self, zoom: float) -> None:
        self.canvas.set_zoom(zoom)
        self._show_zoom()

    def _show_zoom(self) -> None:
        pct = round(self.canvas.zoom * 100)
        self.zoom_label.setText(f"{pct}%")
        self.zoom_slider.blockSignals(True)
        self.zoom_slider.setValue(pct)
        self.zoom_slider.blockSignals(False)

    def _retitle(self) -> None:
        name = "Untitled" if not self.doc or self.doc.untitled else self.doc.path.name
        self.setWindowTitle(f"{'• ' if self._modified else ''}{name} — {APP_NAME}")

    # ---- files ----------------------------------------------------------------------

    def _set_document(self, doc: lok.Document) -> None:
        old = self.doc
        self.canvas.set_document(None)
        if old:
            old.close()
        self.doc = doc
        self._modified = False
        self.canvas.set_document(doc)
        self._retitle()
        self.canvas.setFocus()

    def _may_discard(self) -> bool:
        if not self._modified:
            return True
        box = QMessageBox(self)
        box.setWindowTitle(APP_NAME)
        box.setText("Save changes to this document?")
        box.setStandardButtons(QMessageBox.Save | QMessageBox.Discard | QMessageBox.Cancel)
        box.setDefaultButton(QMessageBox.Save)
        choice = box.exec()
        if choice == QMessageBox.Save:
            return self.save()
        return choice == QMessageBox.Discard

    def new_document(self) -> None:
        if self.doc and not self._may_discard():
            return
        self._set_document(lok.Document.new())

    def open_dialog(self) -> None:
        if not self._may_discard():
            return
        path, _ = QFileDialog.getOpenFileName(self, "Open", "", OPEN_FILTER)
        if path:
            self.open_path(path)

    def open_path(self, path: str) -> bool:
        try:
            doc = lok.Document(path)
        except lok.EngineError as e:
            QMessageBox.warning(self, APP_NAME, str(e))
            return False
        self._set_document(doc)
        return True

    def save(self) -> bool:
        if not self.doc:
            return False
        ext = self.doc.path.suffix.lstrip(".").lower()
        if self.doc.untitled or ext not in SAVE_FILTERS.values():
            return self.save_as()
        return self._write(self.doc.path, ext)

    def save_as(self) -> bool:
        if not self.doc:
            return False
        start = "Untitled.odt" if self.doc.untitled else str(self.doc.path.with_suffix(".odt") if self.doc.path.suffix.lstrip(".").lower() not in SAVE_FILTERS.values() else self.doc.path)
        path, chosen = QFileDialog.getSaveFileName(self, "Save As", start, ";;".join(SAVE_FILTERS))
        if not path:
            return False
        ext = SAVE_FILTERS.get(chosen, "odt")
        target = Path(path)
        if target.suffix.lstrip(".").lower() in SAVE_FILTERS.values():
            ext = target.suffix.lstrip(".").lower()
        else:
            target = target.with_name(target.name + "." + ext)
        return self._write(target, ext)

    def _write(self, target: Path, ext: str) -> bool:
        if not self.doc.save_as(target, ext, take_ownership=True):
            QMessageBox.warning(self, APP_NAME, f"Could not save {target.name}.")
            return False
        self.doc.path = target.resolve()
        self.doc.untitled = False
        self._modified = False
        self._retitle()
        return True

    def export_pdf(self) -> None:
        if not self.doc:
            return
        start = "Untitled.pdf" if self.doc.untitled else str(self.doc.path.with_suffix(".pdf"))
        path, _ = QFileDialog.getSaveFileName(self, "Export as PDF", start, "PDF (*.pdf)")
        if path:
            target = Path(path if path.lower().endswith(".pdf") else path + ".pdf")
            if not self.doc.save_as(target, "pdf"):
                QMessageBox.warning(self, APP_NAME, f"Could not export {target.name}.")

    def about(self) -> None:
        QMessageBox.about(
            self, f"About {APP_NAME}",
            f"<b>{APP_NAME}</b> {__version__}<br>by Dennis Godowsky (Cate-Tech)<br><br>"
            "A word processor for the Phosphor suite. Free software under the GNU GPL, "
            "version 3 or later.<br><br>The document engine is <b>LibreOffice</b> (MPL-2.0), "
            "used unmodified through LibreOfficeKit. Doc-Docs is not affiliated with or "
            "endorsed by The Document Foundation.<br><br>No telemetry. No network code.")

    def closeEvent(self, event) -> None:
        if not self._may_discard():
            event.ignore()
            return
        self.canvas.set_document(None)
        if self.doc:
            self.doc.close()
            self.doc = None
        event.accept()
        # The engine's own exit handlers crash when run inside a host process (a known
        # LibreOfficeKit trait), so once every document is closed and saved, leave directly.
        os._exit(0)
