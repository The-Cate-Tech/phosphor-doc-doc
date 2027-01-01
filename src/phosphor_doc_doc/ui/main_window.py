# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""The main window: a menu bar, two rows of buttons, the page, one status line."""

from __future__ import annotations

import json
import os
import shutil
import tempfile
from pathlib import Path

import qtawesome as qta
from PySide6.QtCore import QSize, QStandardPaths, QStringListModel, Qt, QTimer, QUrl
from PySide6.QtGui import QAction, QActionGroup, QColor, QDesktopServices, QFont, QFontDatabase, QIcon, QKeySequence, QPainter, QPixmap
from PySide6.QtWidgets import (
    QApplication, QComboBox, QFileDialog, QGridLayout, QInputDialog, QLabel, QLineEdit, QListView, QMainWindow, QMenu,
    QMessageBox, QPushButton, QSizePolicy, QSlider, QToolBar, QToolButton, QVBoxLayout, QWidget, QWidgetAction,
)

from .. import __version__, instances, opening, recent, recovery, settings, stuck
from ..engine import lok
from . import theme, windows
from .canvas import Canvas
from .dialogs import DialogHost
from .find import FindBar

APP_NAME = "Phosphor Docs"
BYLINE = "By Dennis Godowsky, a.k.a. Cate-Tech"
ISSUES = "https://github.com/The-Cate-Tech/phosphor-docs/issues"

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
COLOURS = [
    ("Black", "000000"), ("Dark grey", "444444"), ("Grey", "808080"), ("Light grey", "C0C0C0"), ("White", "FFFFFF"),
    ("Dark red", "9C1C1C"), ("Red", "E03131"), ("Orange", "E8730C"), ("Gold", "C99700"), ("Brown", "7A4B1E"),
    ("Dark green", "1B6E3A"), ("Green", "2F9E44"), ("Teal", "0B7285"), ("Light blue", "339AF0"), ("Blue", "1864AB"),
    ("Navy", "152A5C"), ("Indigo", "4C3FB5"), ("Purple", "862E9C"), ("Pink", "D6336C"), ("Plum", "5C1F4A"),
]
HIGHLIGHTS = [
    ("Yellow", "FFF176"), ("Green", "B9F6A5"), ("Aqua", "A7F0F0"), ("Blue", "B3D7FF"), ("Pink", "FFC2DD"),
    ("Orange", "FFD59E"), ("Violet", "DCC8FF"), ("Grey", "DDDDDD"),
]
# Paper, in hundredths of a millimetre, upright
PAPERS = {
    "Letter  (8.5 × 11 in)": (21590, 27940), "Legal  (8.5 × 14 in)": (21590, 35560), "Tabloid  (11 × 17 in)": (27940, 43180),
    "Executive  (7.25 × 10.5 in)": (18415, 26670), "A3  (297 × 420 mm)": (29700, 42000), "A4  (210 × 297 mm)": (21000, 29700),
    "A5  (148 × 210 mm)": (14800, 21000), "B5  (176 × 250 mm)": (17600, 25000), "Envelope #10  (4.1 × 9.5 in)": (10478, 24130),
}
# Left and right, top and bottom, in hundredths of a millimetre
MARGINS = {"Normal  (1 in)": (2540, 2540), "Narrow  (0.5 in)": (1270, 1270), "Moderate  (0.75 in sides)": (1905, 2540), "Wide  (2 in sides)": (5080, 2540)}
SIZES = ["8", "9", "10", "10.5", "11", "12", "14", "16", "18", "20", "24", "28", "36", "48", "72"]


def _arg(name: str, kind: str, value) -> str:
    return json.dumps({name: {"type": kind, "value": value}})


def _args(**values) -> str:
    """Engine arguments; the type follows from the value, and __ stands for a dot."""
    kinds = {bool: "boolean", int: "long", str: "string"}
    return json.dumps({k.replace("__", "."): {"type": kinds[type(v)], "value": str(v).lower() if isinstance(v, bool) else str(v)}
                       for k, v in values.items()})


class FontList(QStringListModel):
    """Font names, each drawn in its own letters when it comes into view."""

    def data(self, index, role=Qt.DisplayRole):
        if role == Qt.FontRole:
            name = super().data(index, Qt.DisplayRole)
            # A symbol font can't spell its own name; those stay in the interface font.
            if name and QFontDatabase.WritingSystem.Latin in QFontDatabase.writingSystems(name):
                return QFont(name, 12)
            return None
        return super().data(index, role)


class FontBox(QComboBox):
    """A plain drop-down: click anywhere on it for the list. With the list open, typing the
    first letters jumps to a font."""

    def __init__(self):
        super().__init__()
        # The buttons' pictures come from icon fonts loaded into this program; not for writing.
        icons = {name for name in qta._instance().fontname.values()}
        self.setModel(FontList(sorted(
            (f for f in QFontDatabase.families() if f not in icons and not QFontDatabase.isPrivateFamily(f)), key=str.lower), self))
        self.setMaxVisibleItems(16)
        view = QListView()
        view.setUniformItemSizes(True)          # or every font is loaded just to measure it
        view.setMinimumWidth(300)
        self.setView(view)

    def show_font(self, name: str) -> None:
        """Show what the text uses, also when that font isn't installed here."""
        self.setPlaceholderText(name)
        self.setCurrentIndex(self.findText(name, Qt.MatchFixedString))


class Byline(QLabel):
    """The name, version and author in the status line: all of it, or nothing when there's no room."""

    def __init__(self, text: str):
        super().__init__(text)
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.setMinimumWidth(0)

    def paintEvent(self, event) -> None:
        if self.width() >= self.sizeHint().width():
            super().paintEvent(event)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.doc: lok.Document | None = None
        self.settings = settings.load()
        self._password: str | None = None      # of the protected file that is open
        self._safety: recovery.SafetyCopy | None = None
        self._unsaved_since_copy = False
        self._context = "Text"                 # what the cursor is in: Text, Table, Graphic...
        self._modified = False
        self._syncing = False
        self._ready: opening.Ready | None = None    # a UTF-8 copy the open file was read from, if any
        self._on_disk: tuple[int, int] | None = None   # the open file as Phosphor Docs last read or wrote it
        self.presence = instances.Presence(self._come_forward)
        self.setWindowIcon(QIcon(str(Path(__file__).resolve().parent.parent / "assets" / "phosphor-doc-doc.svg")))
        self.resize(1180, 860)
        self.canvas = Canvas(self)
        self.canvas.set_page_mode(self.settings["page_mode"] if self.settings["page_mode"] in theme.PAGE_MODES else theme.DEFAULT_PAGE_MODE)
        self.canvas.state_changed.connect(self._on_state)
        self.canvas.engine_event.connect(self._on_engine)
        self.canvas.picture_opened.connect(lambda: self._uno(".uno:GraphicDialog"))
        self.canvas.modified.connect(self._touched)
        self.canvas.files_dropped.connect(self.open_files)
        self.canvas.menu_extra = self._context_menu
        self.canvas.zoom_changed = self._show_zoom
        self.dialogs = DialogHost(self, on_close=self.canvas.setFocus)
        self.canvas.dialog_message.connect(self.dialogs.handle)
        self.find_bar = FindBar(self)
        middle = QWidget()
        column = QVBoxLayout(middle)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(0)
        column.addWidget(self.find_bar)
        column.addWidget(self.canvas, 1)
        self.setCentralWidget(middle)
        self._build_actions()
        self._build_menus()
        self._build_toolbar()
        self._build_status()
        # The engine reports spelling only when it changes; it starts as the setting says.
        self._on_state(".uno:SpellOnline", str(self.settings["spelling"]).lower())
        self._safety_timer = QTimer(self, timeout=self._safety_copy)
        self._start_safety_timer()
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
        self.a_new = A("New", "ph.file", QKeySequence.New, self.new_window, tip="New document, in a window of its own")
        self.a_open = A("Open…", "ph.folder-open", QKeySequence.Open, self.open_dialog)
        self.a_save = A("Save", "ph.floppy-disk", QKeySequence.Save, self.save)
        self.a_save_as = A("Save As…", None, QKeySequence.SaveAs, self.save_as)
        self.a_pdf = A("Export as PDF…", "ph.file-pdf", None, self.export_pdf)
        self.a_print = A("Print…", "ph.printer", QKeySequence.Print, self.print_document)
        self.a_properties = A("Properties…", None, None, uno=".uno:SetDocumentProperties")
        self.a_settings = A("Settings…", None, "Ctrl+,", self.open_settings)
        self.a_close = A("Close", None, "Ctrl+W", self.close)
        self.a_quit = A("Quit", None, "Ctrl+Q", self.close)
        self.a_undo = A("Undo", "ph.arrow-counter-clockwise", "Ctrl+Z", uno=".uno:Undo")
        self.a_redo = A("Redo", "ph.arrow-clockwise", "Ctrl+Y", uno=".uno:Redo")
        self.a_redo.setShortcuts([QKeySequence("Ctrl+Y"), QKeySequence("Ctrl+Shift+Z")])     # both habits
        self.a_goto = A("Go to Page…", None, "Ctrl+G", uno=".uno:GotoPage")
        self.a_spelling = A("Spelling…", "mdi6.spellcheck", "F7", uno=".uno:SpellingAndGrammarDialog", tip="Check the spelling of the whole document")
        self.a_footnote = A("Footnote", None, None, uno=".uno:InsertFootnote")
        self.a_endnote = A("Endnote", None, None, uno=".uno:InsertEndnote")
        self.a_columns = A("Columns…", None, None, uno=".uno:FormatColumns")
        self.a_keys = A("Keyboard Shortcuts", None, "Ctrl+/", self.show_shortcuts)
        self.a_update = A("Check for Updates…", None, None, self.check_for_updates)
        self.a_report = A("Report a Problem…", None, None, lambda: QDesktopServices.openUrl(QUrl(ISSUES)))
        self.a_cut = A("Cut", "ph.scissors", "Ctrl+X", self._on_canvas(self.canvas.cut))
        self.a_copy = A("Copy", "ph.copy", "Ctrl+C", self._on_canvas(self.canvas.copy))
        self.a_paste = A("Paste", "ph.clipboard", "Ctrl+V", self._on_canvas(self.canvas.paste))
        self.a_paste_plain = A("Paste Without Formatting", None, "Ctrl+Shift+V", self._on_canvas(self.canvas.paste_plain))
        self.a_paste_match = A("Paste to Match This Document", None, "Ctrl+Alt+V", self._on_canvas(self.canvas.paste_matching))
        self.a_find = A("Find…", "ph.magnifying-glass", QKeySequence.Find, lambda: self.find_bar.open())
        self.a_replace = A("Find and Replace…", None, "Ctrl+H", lambda: self.find_bar.open(True))
        self.a_next = A("Find Next", None, "F3", lambda: self.find_bar.find() if self.find_bar.what.text() else self.find_bar.open())
        self.a_previous = A("Find Previous", None, "Shift+F3", lambda: self.find_bar.find(True))
        self.a_painter = A("Copy Formatting", "ph.paint-brush", None, uno=".uno:FormatPaintbrush", checkable=True,
                           tip="Copy Formatting: click it, then select the text to change")
        self.a_all = A("Select All", None, QKeySequence.SelectAll, uno=".uno:SelectAll")
        self.a_bold = A("Bold", "ph.text-bolder", QKeySequence.Bold, uno=".uno:Bold", checkable=True)
        self.a_italic = A("Italic", "ph.text-italic", QKeySequence.Italic, uno=".uno:Italic", checkable=True)
        self.a_under = A("Underline", "ph.text-underline", QKeySequence.Underline, uno=".uno:Underline", checkable=True)
        self.a_strike = A("Strikethrough", "ph.text-strikethrough", "Ctrl+Shift+X", uno=".uno:Strikeout", checkable=True)
        self.a_super = A("Superscript", "mdi6.format-superscript", "Ctrl+Shift+P", uno=".uno:SuperScript", checkable=True)
        self.a_sub = A("Subscript", "mdi6.format-subscript", "Ctrl+Shift+B", uno=".uno:SubScript", checkable=True)
        self.a_clear = A("Clear Formatting", "ph.eraser", "Ctrl+M", uno=".uno:ResetAttributes")
        self.a_grow = A("Larger", None, "Ctrl+]", uno=".uno:Grow")
        self.a_shrink = A("Smaller", None, "Ctrl+[", uno=".uno:Shrink")
        self.a_character = A("Character…", None, "Ctrl+D", uno=".uno:FontDialog")
        self.a_paragraph = A("Paragraph…", None, None, uno=".uno:ParagraphDialog")
        self.a_indent = A("Increase Indent", "mdi6.format-indent-increase", None, uno=".uno:IncrementIndent")
        self.a_outdent = A("Decrease Indent", "mdi6.format-indent-decrease", None, uno=".uno:DecrementIndent")
        self.a_list_dialog = A("Lists and Levels…", None, None, uno=".uno:BulletsAndNumberingDialog")
        self.a_demote = A("One Level Down", None, "Alt+Shift+Right", uno=".uno:DecrementLevel", tip="Move this list item one level in")
        self.a_promote = A("One Level Up", None, "Alt+Shift+Left", uno=".uno:IncrementLevel")
        self.a_page_break = A("Page Break", "mdi6.format-page-break", "Ctrl+Return", uno=".uno:InsertPagebreak")
        self.a_blank_page = A("Blank Page", None, None, self._blank_page)
        self.a_picture = A("Picture…", "ph.image", None, self.insert_picture)
        self.a_link = A("Link…", "ph.link", "Ctrl+K", uno=".uno:HyperlinkDialog")
        self.a_symbol = A("Special Character…", "mdi6.omega", None, uno=".uno:InsertSymbol")
        self.a_page_setup = A("Page Setup…", None, None, uno=".uno:PageDialog")
        self.a_marks = A("Formatting Marks", "mdi6.format-pilcrow", "Ctrl+F10", uno=".uno:ControlCodes", checkable=True)
        self.a_header = A("Header", None, None, lambda: self._toggle_band("Header"), checkable=True)
        self.a_footer = A("Footer", None, None, lambda: self._toggle_band("Footer"), checkable=True)
        self.a_left = A("Align Left", "ph.text-align-left", "Ctrl+L", uno=".uno:LeftPara", checkable=True)
        self.a_centre = A("Center", "ph.text-align-center", "Ctrl+E", uno=".uno:CenterPara", checkable=True)
        self.a_right = A("Align Right", "ph.text-align-right", "Ctrl+R", uno=".uno:RightPara", checkable=True)
        self.a_justify = A("Justify", "ph.text-align-justify", "Ctrl+J", uno=".uno:JustifyPara", checkable=True)
        self.a_bullets = A("Bulleted List", "ph.list-bullets", None, uno=".uno:DefaultBullet", checkable=True)
        self.a_numbers = A("Numbered List", "ph.list-numbers", None, uno=".uno:DefaultNumbering", checkable=True)
        # Single, 1.5 and double on Ctrl+1, Ctrl+5 and Ctrl+2, the keys most people already know.
        self._spacing_acts = [A(t, None, k, uno=".uno:" + u) for t, k, u in (
            ("Single", "Ctrl+1", "SpacePara1"), ("1.15", None, "SpacePara115"), ("1.5", "Ctrl+5", "SpacePara15"), ("Double", "Ctrl+2", "SpacePara2"))]
        self.a_spell = A("Check Spelling as You Type", None, None, uno=".uno:SpellOnline", checkable=True)
        self.a_zoom_in = A("Zoom In", None, QKeySequence.ZoomIn, lambda: self._zoom_to(self.canvas.zoom * 1.1))
        self.a_zoom_out = A("Zoom Out", None, QKeySequence.ZoomOut, lambda: self._zoom_to(self.canvas.zoom / 1.1))
        self.a_zoom_100 = A("Actual Size", None, "Ctrl+0", lambda: self._zoom_to(1.0))
        self.a_fit_width = A("Page Width", None, None, lambda: self._fit("width"))
        self.a_fit_page = A("Whole Page", None, None, lambda: self._fit("page"))
        self.a_fit_many = A("Several Pages", None, None, lambda: self._fit("many"))
        self._table_acts = {
            "Insert Row Above": ".uno:InsertRowsBefore", "Insert Row Below": ".uno:InsertRowsAfter",
            "Insert Column Left": ".uno:InsertColumnsBefore", "Insert Column Right": ".uno:InsertColumnsAfter", "-1": None,
            "Delete Row": ".uno:DeleteRows", "Delete Column": ".uno:DeleteColumns", "Delete Table": ".uno:DeleteTable", "-2": None,
            "Merge Cells": ".uno:MergeCells", "Split Cells…": ".uno:SplitCell", "-3": None,
            "Fit Columns to Text": ".uno:SetOptimalColumnWidth", "Even Columns": ".uno:DistributeColumns",
            "Even Rows": ".uno:DistributeRows", "-4": None,
            "Align Top": ".uno:CellVertTop", "Align Middle": ".uno:CellVertCenter", "Align Bottom": ".uno:CellVertBottom", "-5": None,
            "Repeat Heading Row": ".uno:HeadingRowsRepeat", "Table Properties…": ".uno:TableDialog",
        }
        whole = {".uno:DistributeColumns": ".uno:EntireRow", ".uno:DistributeRows": ".uno:EntireColumn", ".uno:SetOptimalColumnWidth": ".uno:EntireRow"}
        self._table_actions = [None if u is None else A(t, slot=lambda _=False, u=u: self._even(whole[u], u)) if u in whole else A(t, uno=u)
                               for t, u in self._table_acts.items()]
        self._picture_actions = [
            A("In Line with Text", uno=".uno:SetAnchorToChar"), None,
            A("Text Above and Below", uno=".uno:WrapOff"), A("Text on Both Sides", uno=".uno:WrapOn"),
            A("Text on the Wider Side", uno=".uno:WrapIdeal"), A("In Front of Text", uno=".uno:WrapThrough"),
            A("Behind Text", uno=".uno:WrapThroughTransparencyToggle"), None,
            A("Describe for Screen Readers…", uno=".uno:ObjectTitleDescription"), A("Picture Properties…", uno=".uno:GraphicDialog"),
        ]
        self._checks = {a.data(): a for a in (
            self.a_strike, self.a_super, self.a_sub, self.a_marks, self.a_painter,
            self.a_bold, self.a_italic, self.a_under, self.a_left, self.a_centre, self.a_right,
            self.a_justify, self.a_bullets, self.a_numbers, self.a_spell)}

    @staticmethod
    def _put(menu, actions) -> None:
        for a in actions:
            menu.addAction(a) if a is not None else menu.addSeparator()

    def _build_menus(self):
        bar = self.menuBar()
        m = bar.addMenu("&File")
        self._put(m, [self.a_new, self.a_open])
        self.recent_menu = m.addMenu("Open Recent")
        self.recent_menu.aboutToShow.connect(self._fill_recent)
        m.aboutToShow.connect(lambda: self.recent_menu.setEnabled(bool(self.settings["recent"] and recent.load())))
        self._put(m, [None, self.a_save, self.a_save_as, self.a_pdf, None, self.a_print, None,
                      self.a_properties, self.a_settings, None, self.a_close, self.a_quit])
        m = bar.addMenu("&Edit")
        self._put(m, [self.a_undo, self.a_redo, None, self.a_cut, self.a_copy, self.a_paste, self.a_paste_match,
                      self.a_paste_plain, self.a_painter, None, self.a_all, None, self.a_find, self.a_replace, self.a_next, self.a_previous,
                      None, self.a_goto])
        m = bar.addMenu("&View")
        group = QActionGroup(self)
        for key, mode in theme.PAGE_MODES.items():
            a = QAction(mode["label"], self, checkable=True, checked=key == self.canvas.page_mode)
            a.triggered.connect(lambda _=False, k=key: self.canvas.set_page_mode(k))
            group.addAction(a)
            m.addAction(a)
        self._put(m, [None, self.a_marks, None, self.a_fit_width, self.a_fit_page, self.a_fit_many, None,
                      self.a_zoom_in, self.a_zoom_out, self.a_zoom_100])

        m = bar.addMenu("&Insert")
        self._put(m, [self.a_page_break, self.a_blank_page, None])
        m.addMenu(self._table_picker(QMenu("Table", self)))
        self._put(m, [self.a_picture, self.a_link, self.a_symbol, None, self.a_footnote, self.a_endnote, None, self.a_header, self.a_footer])
        numbers = m.addMenu("Page Numbers")
        for text, band, side in (("Bottom Center", "Footer", "CenterPara"), ("Bottom Right", "Footer", "RightPara"),
                                 ("Top Center", "Header", "CenterPara"), ("Top Right", "Header", "RightPara")):
            numbers.addAction(text, lambda b=band, s=side: self._page_numbers(b, s))
        numbers.addSeparator()
        for text, uno in (("Page Number Here", ".uno:InsertPageNumberField"), ("Page Count Here", ".uno:InsertPageCountField")):
            numbers.addAction(text, lambda u=uno: self._uno(u))
        self._put(m, [None, self._act("Date", uno=".uno:InsertDateField"), self._act("Time", uno=".uno:InsertTimeField")])

        m = bar.addMenu("F&ormat")
        self._put(m, [self.a_character, self.a_paragraph, None, self.a_bold, self.a_italic, self.a_under])
        lines = m.addMenu("Underline Style")
        for text, uno in (("Double", "UnderlineDouble"), ("Dotted", "UnderlineDotted")):
            lines.addAction(text, lambda u=uno: self._uno(".uno:" + u))
        lines.addAction("More…", lambda: self._uno(".uno:FontDialog"))
        self._put(m, [self.a_strike, self.a_super, self.a_sub, self.a_grow, self.a_shrink])
        case = m.addMenu("Change Case")
        for text, uno in (("Sentence case", "ChangeCaseToSentenceCase"), ("lower case", "ChangeCaseToLower"), ("UPPER CASE", "ChangeCaseToUpper"),
                          ("Capitalize Every Word", "ChangeCaseToTitleCase"), ("tOGGLE cASE", "ChangeCaseToToggleCase"), ("", ""), ("Small Capitals", "SmallCaps")):
            case.addAction(text, lambda u=uno: self._uno(".uno:" + u)) if text else case.addSeparator()
        self._put(m, [None, self.a_left, self.a_centre, self.a_right, self.a_justify])
        spacing = m.addMenu("Line Spacing")
        self._fill_spacing(spacing)
        self._put(m, [self.a_indent, self.a_outdent, None, self.a_bullets, self.a_numbers, self.a_promote, self.a_demote, self.a_list_dialog, None, self.a_clear])

        m = bar.addMenu("&Layout")
        margins = m.addMenu("Margins")
        for text, (sides, ends) in MARGINS.items():
            margins.addAction(text, lambda s=sides, e=ends: self._margins(s, e))
        margins.addSeparator()
        margins.addAction("Custom…", lambda: self._uno(".uno:PageDialog"))
        turn = m.addMenu("Orientation")
        turn.addAction("Portrait", lambda: self._paper(landscape=False))
        turn.addAction("Landscape", lambda: self._paper(landscape=True))
        size = m.addMenu("Paper Size")
        for text, wh in PAPERS.items():
            size.addAction(text, lambda p=wh: self._paper(p))
        size.addSeparator()
        size.addAction("Custom…", lambda: self._uno(".uno:PageDialog"))
        self._put(m, [None, self.a_columns, self.a_page_setup])

        self.table_menu = bar.addMenu("T&able")
        self.table_menu.addMenu(self._table_picker(QMenu("Insert Table", self)))
        self._put(self.table_menu, [None, *self._table_actions])
        self.picture_menu = bar.addMenu("&Picture")
        self._put(self.picture_menu, self._picture_actions)

        m = bar.addMenu("&Tools")
        self._put(m, [self.a_spelling, self.a_spell, None, self._act("Word Count…", uno=".uno:WordCountDialog"),
                      self._act("Thesaurus…", shortcut="Shift+F7", uno=".uno:ThesaurusDialog")])
        m = bar.addMenu("&Help")
        self._put(m, [self.a_keys, None, self.a_update, self.a_report, None])
        m.addAction(QAction("About Phosphor Docs", self, triggered=self.about))
        self._follow_context()

    def _fill_spacing(self, menu) -> None:
        self._put(menu, self._spacing_acts)
        menu.addSeparator()
        menu.addAction("More Space Between Paragraphs", lambda: self._uno(".uno:ParaspaceIncrease"))
        menu.addAction("Less Space Between Paragraphs", lambda: self._uno(".uno:ParaspaceDecrease"))
        menu.addSeparator()
        menu.addAction("Exact…", lambda: self._uno(".uno:ParagraphDialog"))

    def _table_picker(self, menu: QMenu) -> QMenu:
        """Pick a size on a small grid."""
        rows, cols = 8, 8
        body = QWidget()
        box = QVBoxLayout(body)
        box.setContentsMargins(8, 6, 8, 6)
        said = QLabel("Rows and columns")
        said.setObjectName("dim")
        grid = QGridLayout()
        grid.setSpacing(2)
        cells = {}

        def show(r, c):
            for (i, j), b in cells.items():
                b.setStyleSheet(f"background: {theme.SELECT_BG if i <= r and j <= c else theme.INPUT_BG}; border: 1px solid {theme.ACCENT if i <= r and j <= c else theme.BTN_EDGE}; border-radius: 2px; padding: 0;")
            said.setText(f"{r + 1} × {c + 1}" if r >= 0 else "Rows and columns")
        for r in range(rows):
            for c in range(cols):
                b = QPushButton()
                b.setFixedSize(20, 20)
                b.setAccessibleName(f"{r + 1} rows, {c + 1} columns")
                b.enterEvent = lambda _e, r=r, c=c: show(r, c)
                b.clicked.connect(lambda _=False, r=r, c=c: (self._close_menus(), self.insert_table(r + 1, c + 1)))
                cells[r, c] = b
                grid.addWidget(b, r, c)
        box.addLayout(grid)
        box.addWidget(said)
        act = QWidgetAction(menu)
        act.setDefaultWidget(body)
        menu.addAction(act)
        menu.aboutToShow.connect(lambda: show(-1, -1))
        menu.addAction("Other Size…", self._table_ask)
        return menu

    def _colour_picker(self, menu: QMenu, colours, none: str, choose, more) -> QMenu:
        body = QWidget()
        grid = QGridLayout(body)
        grid.setContentsMargins(8, 6, 8, 6)
        grid.setSpacing(4)
        for i, (name, rgb) in enumerate(colours):
            b = QPushButton()
            b.setFixedSize(24, 24)
            b.setToolTip(name)
            b.setAccessibleName(name)
            b.setStyleSheet(f"background: #{rgb}; border: 1px solid {theme.BTN_EDGE}; border-radius: 4px; padding: 0;")
            b.clicked.connect(lambda _=False, v=rgb: (self._close_menus(), choose(int(v, 16))))
            grid.addWidget(b, i // 5, i % 5)
        menu.addAction(none, lambda: choose(-1))
        act = QWidgetAction(menu)
        act.setDefaultWidget(body)
        menu.addAction(act)
        menu.addAction("More…", more)
        return menu

    @staticmethod
    def _close_menus() -> None:
        from PySide6.QtWidgets import QApplication
        while QApplication.activePopupWidget():
            QApplication.activePopupWidget().close()

    def _colour_button(self, icon: str, tip: str, menu: QMenu, attr: str, repeat) -> QToolButton:
        """Click to use the last colour again, the arrow to pick another."""
        b = QToolButton()
        b.setPopupMode(QToolButton.MenuButtonPopup)
        b.setMenu(menu)
        b.setToolTip(tip)
        b.setAccessibleName(tip)
        b.clicked.connect(repeat)
        setattr(self, attr, b)
        b.icon_name = icon
        return b

    def _tint(self, button: QToolButton, rgb: int) -> None:
        pm = QPixmap(36, 36)
        pm.fill(Qt.transparent)
        p = QPainter(pm)
        qta.icon(button.icon_name, color=theme.LABEL).paint(p, 4, 0, 28, 28)
        p.fillRect(4, 29, 28, 6, QColor(rgb) if rgb >= 0 else QColor(theme.DIM))
        p.end()
        button.setIcon(QIcon(pm))

    def _row(self, name: str) -> QToolBar:
        tb = QToolBar(name, self)
        tb.setMovable(False)
        tb.setIconSize(QSize(18, 18))
        tb.setContextMenuPolicy(Qt.PreventContextMenu)
        self.addToolBar(tb)
        # In a narrow window Qt moves what doesn't fit behind a button at the row's end. Its
        # stock arrow is dark on this dark bar, so the buttons simply seemed to be gone.
        more = tb.findChild(QToolButton, "qt_toolbar_ext_button")
        if more:
            more.setIcon(qta.icon("ph.caret-double-right", color=theme.HOVER_FG))
            more.setIconSize(QSize(12, 12))
            more.setStyleSheet("padding: 0; border: none;")     # it is 12 pixels wide; the usual padding left no room
            more.setToolTip("More")
        return tb

    def _menu_button(self, icon: str, tip: str, menu: QMenu) -> QToolButton:
        b = QToolButton()
        b.setIcon(qta.icon(icon, color=theme.LABEL, color_active=theme.HOVER_FG))
        b.setPopupMode(QToolButton.InstantPopup)
        b.setMenu(menu)
        b.setToolTip(tip)
        b.setAccessibleName(tip)
        return b

    def _build_toolbar(self):
        def put(tb, actions):
            for a in actions:
                tb.addAction(a) if a is not None else tb.addSeparator()
        tb = self._row("Document")
        put(tb, [self.a_new, self.a_open, self.a_save, self.a_pdf, self.a_print, None, self.a_undo, self.a_redo, None,
                 self.a_cut, self.a_copy, self.a_paste, self.a_painter, None, self.a_find, None])
        tb.addWidget(self._menu_button("ph.table", "Table", self._table_picker(QMenu(self))))
        put(tb, [self.a_picture, self.a_link, self.a_symbol, self.a_page_break, None, self.a_marks])

        self.addToolBarBreak()
        tb = self._row("Formatting")
        self.style_box = QComboBox()
        self.style_box.addItems(STYLES)
        self.style_box.setMinimumWidth(136)
        self.style_box.setToolTip("Paragraph style")
        self.style_box.activated.connect(self._apply_style)
        tb.addWidget(self.style_box)
        self.font_box = FontBox()
        self.font_box.setFixedWidth(190)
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
        put(tb, [self.a_bold, self.a_italic, self.a_under, self.a_strike, self.a_super, self.a_sub])
        self._ink, self._marker = 0xE03131, 0xFFF176
        colours = self._colour_picker(QMenu(self), COLOURS, "Automatic", self._set_ink, lambda: self._uno(".uno:FontDialog"))
        tb.addWidget(self._colour_button("mdi6.format-color-text", "Text color", colours, "ink_button", lambda: self._set_ink(self._ink)))
        marks = self._colour_picker(QMenu(self), HIGHLIGHTS, "None", self._set_marker, lambda: self._uno(".uno:FontDialog"))
        tb.addWidget(self._colour_button("mdi6.marker", "Highlight", marks, "marker_button", lambda: self._set_marker(self._marker)))
        self._tint(self.ink_button, self._ink)
        self._tint(self.marker_button, self._marker)
        put(tb, [self.a_clear, None, self.a_left, self.a_centre, self.a_right, self.a_justify])
        spacing = QMenu(self)
        self._fill_spacing(spacing)
        tb.addWidget(self._menu_button("mdi6.format-line-spacing", "Line spacing", spacing))
        put(tb, [None, self.a_bullets, self.a_numbers, self.a_outdent, self.a_indent])
        for w in (self.style_box, self.font_box, self.size_box):
            w.setFocusPolicy(Qt.ClickFocus)

    def _build_status(self):
        sb = self.statusBar()
        sb.setSizeGripEnabled(False)
        self.page_label, self.words_label = QLabel("Page 1 of 1"), QLabel("")
        sb.addWidget(self.page_label)
        sb.addWidget(self.words_label)
        self.language_label, self.proof_label = QLabel(""), QLabel("")
        sb.addWidget(self.language_label)
        sb.addWidget(self.proof_label)
        # Out of the way, and the first thing to give up its room in a narrow window.
        self.byline = Byline(f"{APP_NAME} {__version__}  ·  {BYLINE}")
        sb.addPermanentWidget(self.byline, 1)
        self.zoom_label = QLabel("100%")
        self.zoom_slider = QSlider(Qt.Horizontal)
        self.zoom_slider.setRange(10, 300)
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
        self._uno(".uno:CharFontName", _arg("CharFontName.FamilyName", "string", self.font_box.currentText()))

    def _apply_size(self, *_):
        try:
            size = float(self.size_box.currentText().replace(",", "."))
        except ValueError:
            return
        if 2 <= size <= 400:
            self._uno(".uno:FontHeight", _arg("FontHeight.Height", "float", str(size)))

    def _set_ink(self, rgb: int) -> None:
        if rgb >= 0:
            self._ink = rgb
        self._tint(self.ink_button, rgb)
        self._uno(".uno:Color", _args(Color=rgb))

    def _set_marker(self, rgb: int) -> None:
        if rgb >= 0:
            self._marker = rgb
        self._tint(self.marker_button, rgb)
        self._uno(".uno:CharBackColor", _args(CharBackColor=rgb))

    def _blank_page(self) -> None:
        self._uno(".uno:InsertPagebreak")
        self._uno(".uno:InsertPagebreak")

    def _even(self, select: str, command: str) -> None:
        """These work on the selected cells; with none selected, on the whole width or height."""
        if not self.canvas._selection:
            self.doc.command(select)
        self._uno(command)

    def insert_table(self, rows: int, cols: int) -> None:
        self._uno(".uno:InsertTable", _args(Columns=cols, Rows=rows))

    def _table_ask(self) -> None:
        rows, ok = QInputDialog.getInt(self, "Insert Table", "Rows", 3, 1, 2000)
        if ok:
            cols, ok = QInputDialog.getInt(self, "Insert Table", "Columns", 3, 1, 60)
            if ok:
                self.insert_table(rows, cols)

    def insert_picture(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Insert Picture", self._folder(),
                                              "Pictures (*.png *.jpg *.jpeg *.gif *.webp *.svg *.bmp *.tif *.tiff);;All files (*)")
        if path:
            self._uno(".uno:InsertGraphic", _args(FileName=Path(path).as_uri()))

    def _band(self, which: str, on: bool) -> None:
        self.doc.command(f".uno:InsertPage{which}", _args(PageStyle=self._style_name, On=on))
        (self.a_header if which == "Header" else self.a_footer).setChecked(on)

    def _toggle_band(self, which: str) -> None:
        action = self.a_header if which == "Header" else self.a_footer
        on = action.isChecked()             # already flipped by the click
        if not on and QMessageBox.question(
                self, f"Remove the {which.lower()}?", f"Removing the {which.lower()} deletes what is written in it.") != QMessageBox.Yes:
            action.setChecked(True)
            return
        self._band(which, on)               # turning it on also puts the cursor in it
        self.canvas.setFocus()

    def _page_numbers(self, band: str, side: str) -> None:
        # Asking for a band that is already there changes nothing but moves the cursor into it.
        # From inside it, .uno:JumpToFooter goes back to the text where the cursor was.
        self._band(band, True)
        for command in (f".uno:{side}", ".uno:InsertPageNumberField", f".uno:JumpTo{band}"):
            self.doc.command(command)
        self.canvas.setFocus()

    def _margins(self, sides: int, ends: int) -> None:
        self._uno(".uno:PageLRMargin", _args(Page__Left=sides, Page__Right=sides))
        self._uno(".uno:PageULMargin", _args(Page__Upper=ends, Page__Lower=ends))

    def _paper(self, size: tuple[int, int] | None = None, landscape: bool | None = None) -> None:
        if not self.doc or not self.canvas._pages:
            return
        page = self.canvas._pages[min(self._page - 1, len(self.canvas._pages) - 1)]
        w, h = (round(v * 2540 / 1440) for v in page[2:])
        wide = w > h if landscape is None else landscape
        short, long = size or sorted((w, h))
        w, h = (long, short) if wide else (short, long)
        self._uno(".uno:AttributePage", _args(AttributePage__Landscape=wide))
        self._uno(".uno:AttributePageSize", _args(AttributePageSize__Width=w, AttributePageSize__Height=h))

    # ---- what the cursor is in ------------------------------------------------------

    def _follow_context(self) -> None:
        in_table, on_picture = "Table" in self._context, self._context in ("Graphic", "Frame") or bool(self.canvas._graphic)
        for a in self._table_actions:
            if a:
                a.setEnabled(in_table)
        for a in self._picture_actions:
            if a:
                a.setEnabled(on_picture)

    def _context_menu(self, menu: QMenu) -> None:
        actions = self._picture_actions if self.canvas._graphic else self._table_actions if "Table" in self._context else [self.a_character, self.a_paragraph, self.a_link]
        menu.addSeparator()
        if "Table" in self._context and not self.canvas._graphic:
            self._put(menu.addMenu("Table"), actions)
        elif self.canvas._graphic:
            self._put(menu.addMenu("Picture"), actions)
        else:
            self._put(menu, actions)

    def _on_engine(self, kind: int, payload: str) -> None:
        if kind in (lok.SEARCH_NOT_FOUND, lok.SEARCH_RESULT):
            self.find_bar.on_event(kind, payload)
        elif kind == lok.CONTEXT_CHANGED:
            self._context = payload.split()[-1] if payload.split() else "Text"
            self._follow_context()
        elif kind == lok.GRAPHIC_SELECTION:
            self._follow_context()

    def _on_state(self, name: str, value: str) -> None:
        self._syncing = True
        try:
            if name in self._checks:
                self._checks[name].setChecked(value == "true")
                if name == ".uno:SpellOnline":
                    self.proof_label.setText("Spelling on" if value == "true" else "Spelling off")
            elif name == ".uno:CharFontName" and value:
                self.font_box.show_font(value)
            elif name == ".uno:FontHeight" and value:
                size = value.split()[0]
                size = size.rstrip("0").rstrip(".") if "." in size else size
                self.size_box.setEditText("" if size == "0" else size)     # 0: mixed sizes, or a picture
            elif name == ".uno:StyleApply" and value:
                shown = next((k for k, v in STYLES.items() if v == value or k == value), None)
                # The engine follows every heading with its "Body Text" style. In a new document that
                # is made to look exactly like Body (lok._BLANK_FODT), and it is called Body here.
                if value in ("Default Paragraph Style", "Body Text", "Text body", "Text Body"):
                    shown = "Body"
                # With a picture or frame selected the engine names its frame style: not a paragraph style.
                if value not in ("Graphics", "Frame", "OLE", "Formula", "Labels", "Marginalia", "Watermark"):
                    self._show_style(shown or value)
            elif name == ".uno:StatePageNumber":
                self.page_label.setText(value)
                numbers = [int(n) for n in value.replace(",", "").split() if n.isdigit()]
                self._page = numbers[0] if numbers else 1
            elif name == ".uno:LanguageStatus":
                self.language_label.setText(value.partition(";")[0])
            elif name in (".uno:InsertPageHeader", ".uno:InsertPageFooter"):
                self._band_state(name[-6:], value)
            elif name == ".uno:StateWordCount":
                self.words_label.setText(value)
            elif name == ".uno:ModifiedStatus":
                # Recovered work counts as unsaved until it is saved, whatever the engine thinks.
                self._modified = value == "true" or self._leftover is not None
                if not self._modified and self._safety:
                    self._unsaved_since_copy = False
                self._retitle()
            elif name in (".uno:Undo", ".uno:Redo"):
                (self.a_undo if name.endswith("Undo") else self.a_redo).setEnabled(value != "disabled")
        finally:
            self._syncing = False

    def _show_style(self, name: str) -> None:
        """The style at the cursor, also one this short list doesn't offer (a table cell's,
        a caption's, one a Word file brought along)."""
        i = self.style_box.findText(name, Qt.MatchFixedString)
        self.style_box.setPlaceholderText(name)
        self.style_box.setCurrentIndex(i)

    _style_name = "Default Page Style"
    _page = 1

    def _band_state(self, which: str, value: str) -> None:
        """The engine lists the page styles that have a header (or footer)."""
        try:
            styles = json.loads(value)
        except ValueError:
            return
        on = any(v in (True, "true") for v in styles.values()) if isinstance(styles, dict) else False
        (self.a_header if which == "Header" else self.a_footer).setChecked(on)

    # ---- view -----------------------------------------------------------------------

    def _fit(self, how: str) -> None:
        self.canvas.fit_to(how)
        self._show_zoom()
        self.canvas.setFocus()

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
        # [*] is Qt's own mark for unsaved changes: it shows as * and tells the desktop too.
        self.setWindowTitle(f"{name.replace('[*]', '[ *]')}[*] — {APP_NAME}")
        self.setWindowModified(self._modified)

    # ---- files ----------------------------------------------------------------------

    def _set_document(self, doc: lok.Document) -> None:
        old = self.doc
        if self._ready:
            self._ready.clean()
            self._ready = None
        self.dialogs.close_all()
        self.canvas.set_document(None)
        self._end_safety()
        if old:
            old.close()
            doc.activate()          # or the engine reports nothing about it until the first key
        self.doc = doc
        self._modified = False
        self._password = None
        self._context = "Text"
        self._page = 1
        self.a_header.setChecked(False)
        self.a_footer.setChecked(False)
        if doc.untitled:            # the engine says nothing about these until the first key
            self.font_box.show_font(lok.DEFAULT_FONT)
            self.size_box.setEditText(str(lok.DEFAULT_SIZE))
            self._show_style("Body")
        self.canvas.set_document(doc)
        self._stamp()
        self.presence.set_path(None if doc.untitled else doc.path)
        self._safety = recovery.SafetyCopy(None if doc.untitled else doc.path)
        self._unsaved_since_copy = False
        self._follow_context()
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
        """A blank document in this window."""
        if self.doc and not self._may_discard():
            return
        self._set_document(lok.Document.new())

    def is_blank(self) -> bool:
        """Nothing in this window to lose: an untitled document nobody has typed in."""
        return bool(self.doc) and self.doc.untitled and not self._modified and self._leftover is None

    def new_window(self) -> None:
        """File > New. Every document has a window of its own, so nothing is ever replaced."""
        if not instances.new_window():
            self.new_document()         # couldn't start another window: the old way, asking first

    def _folder(self) -> str:
        """Where the file windows start: next to the open file, or the chosen folder."""
        if self.doc and not self.doc.untitled:
            return str(self.doc.path.parent)
        chosen = self.settings["save_folder"]
        if chosen and Path(chosen).is_dir():
            return chosen
        return QStandardPaths.writableLocation(QStandardPaths.DocumentsLocation) or str(Path.home())

    def open_dialog(self) -> None:
        paths, _ = QFileDialog.getOpenFileNames(self, "Open", self._folder(), OPEN_FILTER)
        self.open_files(paths)

    def open_files(self, paths) -> None:
        for path in paths:
            self.open_file(path)

    def open_file(self, path: str) -> bool:
        """Open a file the person chose: here if this window is unused, else in a window of its
        own. A file some window already has open is shown, not opened a second time."""
        if self.doc and not self.doc.untitled and instances._same(str(self.doc.path), path):
            self._come_forward("")
            return True
        other = instances.holder(path)
        if other and instances.bring_forward(other):
            return True
        if self.is_blank():
            return self.open_path(path)
        if instances.new_window([path]):
            return True
        return self._may_discard() and self.open_path(path)

    def _come_forward(self, token: str) -> None:
        """Another Phosphor Docs was asked for the file this window has: show this window."""
        if token:
            os.environ["XDG_ACTIVATION_TOKEN"] = token      # the desktop's leave to take the focus
        if self.isMinimized():
            self.showNormal()
        self.show()
        self.raise_()
        self.activateWindow()
        if self.windowHandle():
            self.windowHandle().requestActivate()
        QApplication.alert(self)

    def _fill_recent(self) -> None:
        menu = self.recent_menu
        menu.clear()
        home = str(Path.home())
        for path in recent.load():
            if not os.path.exists(path):
                continue
            folder = os.path.dirname(path)
            folder = "~" + folder[len(home):] if folder.startswith(home) else folder
            a = menu.addAction(f"{os.path.basename(path)}    {folder}".replace("&", "&&"))
            a.setToolTip(path)
            a.triggered.connect(lambda _=False, p=path: self.open_file(p))
        if menu.isEmpty():
            menu.addAction("Nothing here yet").setEnabled(False)
        menu.addSeparator()
        menu.addAction("Clear This List", recent.clear)

    def _remember(self, path) -> None:
        if self.settings["recent"]:
            recent.add(path)

    def _ask_password(self, name: str, wrong: bool) -> str | None:
        text, ok = QInputDialog.getText(
            self, "Password", ("That password didn't open it. " if wrong else "") + f"Password for {name}:", QLineEdit.Password)
        return text if ok else None

    def _cannot(self, said: str, detail: str = "") -> None:
        box = QMessageBox(QMessageBox.Warning, APP_NAME, said, parent=self)
        if detail:
            box.setDetailedText(detail)
        box.exec()

    def open_path(self, path: str) -> bool:
        """Open a file in this window, replacing what it shows."""
        name = Path(path).name
        try:
            ready = opening.check(path)
        except opening.CannotOpen as e:
            self._cannot(str(e))
            return False
        password = None
        while True:
            try:
                with stuck.Watch(name):
                    doc = lok.Document(ready.load, password)
                break
            except lok.PasswordNeeded:
                password = self._ask_password(name, password is not None)
                if password is None:
                    ready.clean()
                    return False
            except lok.EngineError as e:
                ready.clean()
                self._cannot(f"Phosphor Docs couldn't open {name}. It may be damaged, or a kind of file Phosphor Docs doesn't read.", str(e))
                return False
        if doc.kind != lok.TEXT:
            what = {1: "a spreadsheet", 2: "a presentation", 3: "a drawing"}.get(doc.kind, "not a text document")
            doc.close()
            ready.clean()
            self._cannot(f"{name} is {what}. Phosphor Docs opens text documents.")
            return False
        doc.path = Path(path).resolve()         # also when it was read from a UTF-8 copy
        self._set_document(doc)
        self._ready = ready
        self._password = password
        self._remember(doc.path)
        if ready.encoding:
            self.statusBar().showMessage(f"Read as {ready.encoding} text. Saving writes it as UTF-8, which every program reads today.", 12000)
        return True

    def _stamp(self) -> None:
        """Note what the open file looks like on disk, to notice if another program changes it."""
        self._on_disk = None
        if self.doc and not self.doc.untitled:
            try:
                st = os.stat(self.doc.path)
                self._on_disk = (st.st_mtime_ns, st.st_size)
            except OSError:
                pass

    # ---- safety copies --------------------------------------------------------------

    def _start_safety_timer(self) -> None:
        minutes = self.settings["safety_minutes"]
        self._safety_timer.stop()
        if minutes:
            self._safety_timer.start(minutes * 60_000)

    def _touched(self) -> None:
        self._unsaved_since_copy = True

    def _safety_copy(self) -> None:
        # A password-protected file gets no safety copy: the copy would hold its text in the open.
        if self.doc and self._safety and self._modified and self._unsaved_since_copy and not self._password and not self.dialogs.open:
            if self._safety.write(self.doc):
                self._unsaved_since_copy = False

    def _end_safety(self) -> None:
        """The document was saved, or closed on purpose: its copies have done their job."""
        if self._leftover:
            shutil.rmtree(self._leftover, ignore_errors=True)
            self._leftover = None
        if self._safety:
            self._safety.remove()
            self._safety = None

    def offer_recovery(self) -> None:
        """At start: is there work a crashed session left behind?"""
        found = recovery.leftovers()
        if not found:
            return
        ask = windows.RecoverWindow(found, self)
        ask.exec()
        chosen = found[max(0, ask.index())]
        if ask.choice == "delete":
            shutil.rmtree(chosen["dir"], ignore_errors=True)
        elif ask.choice == "open" and self.open_path(str(chosen["copy"])):
            # Opened as a new, unsaved document: the original is never overwritten unasked.
            self.doc.untitled = True
            self._recovered = Path(chosen["original"]).stem if chosen.get("original") else ""
            self._modified = True
            self._leftover = chosen["dir"]
            self._retitle()

    _recovered = ""
    _leftover: Path | None = None

    # ---- printing and settings ------------------------------------------------------

    def print_document(self) -> None:
        if not self.doc:
            return
        with tempfile.TemporaryDirectory(prefix="pdd-print-") as d:
            pdf = Path(d, "document.pdf")
            if not self.doc.save_as(pdf, "pdf"):
                QMessageBox.warning(self, APP_NAME, "Could not prepare the document for printing.")
                return
            title = "Untitled" if self.doc.untitled else self.doc.path.name
            windows.PrintWindow(str(pdf), title, self._page, self).exec()
        self.canvas.setFocus()

    def open_settings(self) -> None:
        w = windows.SettingsWindow(self.settings, self)
        if w.exec():
            self.settings = w.result_values()
            try:
                settings.save(self.settings)
            except OSError as e:
                QMessageBox.warning(self, APP_NAME, f"Could not keep the settings: {e.strerror}.")
            self._start_safety_timer()
            if not self.settings["recent"]:
                recent.clear()
            self.canvas.set_page_mode(self.settings["page_mode"])
            if self.a_spell.isChecked() != self.settings["spelling"]:
                self._uno(".uno:SpellOnline")          # it only knows how to flip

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
        start = str(Path(self._folder(), (self._recovered or "Untitled") + ".odt")) if self.doc.untitled else str(self.doc.path.with_suffix(".odt") if self.doc.path.suffix.lstrip(".").lower() not in SAVE_FILTERS.values() else self.doc.path)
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

    def _changed_elsewhere(self, target: Path) -> bool:
        if self._on_disk is None or self.doc.untitled or not instances._same(str(target), str(self.doc.path)):
            return False
        try:
            st = os.stat(target)
        except OSError:
            return False                # gone: saving simply puts it back
        return (st.st_mtime_ns, st.st_size) != self._on_disk

    def _write(self, target: Path, ext: str) -> bool:
        if self._password and not self._confirm_open_text(target):
            return False
        other = instances.holder(target)
        if other:
            self._cannot(f"{target.name} is open in another Phosphor Docs window. Saving over it from here would undo what is being written there.\n\nSave under another name, or close that window first.")
            instances.bring_forward(other)
            return False
        if self._changed_elsewhere(target):
            box = QMessageBox(QMessageBox.Warning, APP_NAME, f"{target.name} was changed by another program after you opened it.", parent=self)
            box.setInformativeText("Saving now replaces those changes with what is in this window.")
            go = box.addButton("Save Anyway", QMessageBox.AcceptRole)
            box.setDefaultButton(box.addButton(QMessageBox.Cancel))
            box.exec()
            if box.clickedButton() is not go:
                return False
        if ext != "odt" and self._safety and self._modified and not self._password:
            # Writing another program's format is the engine's riskiest job. Should it fall over,
            # the safety copy made here is offered at the next start with nothing missing.
            if self._safety.write(self.doc):
                self._unsaved_since_copy = False
        if not self.doc.save_as(target, ext, take_ownership=True):
            folder = target.parent
            why = ("the folder isn't there any more" if not folder.is_dir()
                   else "you don't have permission to write in that folder" if not os.access(folder, os.W_OK)
                   else "you don't have permission to change that file" if target.exists() and not os.access(target, os.W_OK)
                   else "the disk may be full, or the place can't be written to")
            self._cannot(f"Could not save {target.name}: {why}.\n\nYour work is still here. Try File > Save As with another folder.")
            return False
        self.doc.path = target.resolve()
        self.doc.untitled = False
        self._modified = False
        self._password = None
        self._recovered = ""
        self._end_safety()
        self._safety = recovery.SafetyCopy(self.doc.path)
        self._unsaved_since_copy = False
        self._stamp()
        self.presence.set_path(self.doc.path)
        self._remember(self.doc.path)
        self._retitle()
        return True

    def _confirm_open_text(self, target: Path) -> bool:
        """Phosphor Docs can open a protected file but not yet write one, and must say so."""
        box = QMessageBox(QMessageBox.Warning, APP_NAME, "This file was protected by a password. Phosphor Docs can't put the password back yet.", parent=self)
        box.setInformativeText(f"Saving will write {target.name} without a password, so anyone who has the file can read it.")
        go = box.addButton("Save Without a Password", QMessageBox.AcceptRole)
        box.setDefaultButton(box.addButton(QMessageBox.Cancel))
        box.exec()
        return box.clickedButton() is go

    def export_pdf(self) -> None:
        if not self.doc:
            return
        ask = windows.PdfOptions(max(1, len(self.canvas._pages)), self)
        if not ask.exec():
            return
        start = str(Path(self._folder(), "Untitled.pdf")) if self.doc.untitled else str(self.doc.path.with_suffix(".pdf"))
        path, _ = QFileDialog.getSaveFileName(self, "Export as PDF", start, "PDF (*.pdf)")
        if path:
            target = Path(path if path.lower().endswith(".pdf") else path + ".pdf")
            if not self.doc.save_as(target, "pdf", options=ask.options()):
                self._cannot(f"Could not export {target.name}. Check that the folder can be written to and the disk isn't full.")

    def about(self) -> None:
        QMessageBox.about(
            self, f"About {APP_NAME}",
            f"<b>{APP_NAME}</b> {__version__}<br>{BYLINE}<br><br>"
            "A word processor for the Phosphor suite. Free software under the GNU GPL, "
            "version 3 or later. Until version 0.1.2 it was called Phosphor Doc-Docs.<br><br>The document engine is <b>LibreOffice</b> (MPL-2.0), "
            "used unmodified through LibreOfficeKit. Phosphor Docs is not affiliated with or "
            "endorsed by The Document Foundation.<br><br>No telemetry. Your documents stay on this computer.")

    def show_shortcuts(self) -> None:
        def walk(menu, rows, prefix=""):
            for a in menu.actions():
                if a.menu():
                    walk(a.menu(), rows, a.text().replace("&", "") + ": ")
                elif not a.shortcut().isEmpty():
                    keys = " or ".join(k.toString(QKeySequence.NativeText) for k in a.shortcuts())
                    rows.append((prefix + a.text().replace("&", "").rstrip("…"), keys))
            return rows
        groups = [(top.text().replace("&", ""), walk(top.menu(), [])) for top in self.menuBar().actions()]
        windows.ShortcutsWindow([g for g in groups if g[1]], self).exec()
        self.canvas.setFocus()

    def check_for_updates(self) -> None:
        windows.UpdateWindow(__version__, self).exec()
        self.canvas.setFocus()

    def closeEvent(self, event) -> None:
        if not self._may_discard():
            event.ignore()
            return
        self.dialogs.close_all()
        self.canvas.set_document(None)
        self._end_safety()
        self.presence.close()
        if self.doc:
            self.doc.close()
            self.doc = None
        if self._ready:
            self._ready.clean()
        event.accept()
        # The engine's own exit handlers crash when run inside a host process (a known
        # LibreOfficeKit trait), so once every document is closed and saved, leave directly.
        os._exit(0)
