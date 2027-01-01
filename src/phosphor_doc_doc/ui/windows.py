# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""Phosphor Docs' own small windows: print, PDF options, settings, recovered work."""

from __future__ import annotations

import math
import time
from pathlib import Path

from PySide6.QtCore import QRectF, QTimer, QUrl
from PySide6.QtGui import QColor, QDesktopServices, QImage, QPainter
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QFileDialog, QFormLayout, QHBoxLayout, QLabel, QLineEdit,
    QListWidget, QMessageBox, QPushButton, QRadioButton, QScrollArea, QFrame, QSpinBox, QVBoxLayout, QWidget,
)

import threading

import qtawesome as qta

from .. import printing, updates
from . import theme


def _title(text: str) -> QLabel:
    t = QLabel(text)
    t.setObjectName("sectionTitle")
    return t


def _buttons(dialog: QDialog, ok: str, slot=None) -> QHBoxLayout:
    row = QHBoxLayout()
    row.addStretch(1)
    cancel, go = QPushButton("Cancel"), QPushButton(ok)
    cancel.setAutoDefault(False)
    go.setDefault(True)
    cancel.clicked.connect(dialog.reject)
    go.clicked.connect(slot or dialog.accept)
    row.addWidget(cancel)
    row.addWidget(go)
    dialog.go = go
    return row


class Preview(QWidget):
    """Shows sheets of the finished PDF, drawn by PDFium: exactly what will be printed."""

    def __init__(self, pdf: str):
        super().__init__()
        import pypdfium2
        self.file = pypdfium2.PdfDocument(pdf)
        self.count = len(self.file)
        self.pages = list(range(1, self.count + 1))
        self.per_sheet = 1
        self.sheet = 0
        self._cache: dict[tuple[int, int], QImage] = {}
        self.setMinimumSize(380, 480)

    def sheets(self) -> int:
        return max(1, math.ceil(len(self.pages) / self.per_sheet))

    def show_pages(self, pages: list[int], per_sheet: int) -> None:
        self.pages, self.per_sheet = pages, per_sheet
        self.sheet = min(self.sheet, self.sheets() - 1)
        self.update()

    def turn(self, by: int) -> None:
        self.sheet = max(0, min(self.sheets() - 1, self.sheet + by))
        self.update()

    def page_size(self, n: int) -> tuple[float, float]:
        return self.file[n - 1].get_size()

    def image(self, n: int, width: int) -> QImage:
        key = (n, width)
        if key not in self._cache:
            page = self.file[n - 1]
            bitmap = page.render(scale=width / page.get_size()[0], rev_byteorder=False, prefer_bgrx=True)
            self._cache[key] = QImage(bytes(bitmap.buffer), bitmap.width, bitmap.height, bitmap.stride, QImage.Format_RGB32).copy()
            if len(self._cache) > 40:
                self._cache.pop(next(iter(self._cache)))
        return self._cache[key]

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(theme.VIEW_BG))
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        part = self.pages[self.sheet * self.per_sheet:(self.sheet + 1) * self.per_sheet]
        if not part:
            return
        w, h = self.page_size(part[0])
        cols, rows = {1: (1, 1), 2: (2, 1), 4: (2, 2), 6: (3, 2), 9: (3, 3), 16: (4, 4)}[self.per_sheet]
        if self.per_sheet in (2, 6):
            sheet_w, sheet_h = max(w, h), min(w, h)
        else:
            sheet_w, sheet_h = w, h
        k = min((self.width() - 32) / sheet_w, (self.height() - 32) / sheet_h)
        sheet = QRectF((self.width() - sheet_w * k) / 2, (self.height() - sheet_h * k) / 2, sheet_w * k, sheet_h * k)
        p.fillRect(sheet, QColor("#ffffff"))
        cw, ch = sheet.width() / cols, sheet.height() / rows
        for i, n in enumerate(part):
            pw, ph = self.page_size(n)
            z = min(cw / pw, ch / ph) * (1 if self.per_sheet == 1 else 0.95)
            r = QRectF(0, 0, pw * z, ph * z)
            r.moveCenter(QRectF(sheet.x() + (i % cols) * cw, sheet.y() + (i // cols) * ch, cw, ch).center())
            p.drawImage(r, self.image(n, max(1, round(r.width() * self.devicePixelRatioF()))))

    def close_file(self) -> None:
        self.file.close()


PAPERS = {"As the printer is set": "", "Letter": "Letter", "Legal": "Legal", "A4": "A4", "A5": "A5", "A3": "A3", "Tabloid": "Tabloid", "Executive": "Executive"}


class PrintWindow(QDialog):
    def __init__(self, pdf: str, title: str, current_page: int, parent=None):
        super().__init__(parent)
        self.pdf, self.current = pdf, current_page
        self.setWindowTitle("Print")
        self.names, default = printing.printers() if printing.available() else ([], "")
        self.preview = Preview(pdf)
        self.title = title
        self._options: dict[str, tuple[QComboBox, str]] = {}
        outer = QHBoxLayout(self)
        outer.setContentsMargins(14, 14, 14, 14)
        outer.setSpacing(16)
        left = QVBoxLayout()
        left.addWidget(self.preview, 1)
        nav = QHBoxLayout()
        self.where = QLabel()
        for icon, tip, by in (("ph.caret-left", "Previous sheet", -1), ("ph.caret-right", "Next sheet", 1)):
            b = QPushButton(qta.icon(icon, color=theme.LABEL), "")
            b.setToolTip(tip)
            b.setAccessibleName(tip)
            b.setFixedWidth(34)
            b.setAutoDefault(False)
            b.clicked.connect(lambda _=False, n=by: (self.preview.turn(n), self._refresh()))
            nav.addWidget(b)
            if by < 0:
                nav.addWidget(self.where)
        nav.insertStretch(0, 1)
        nav.addStretch(1)
        left.addLayout(nav)
        outer.addLayout(left, 1)

        side = QVBoxLayout()
        form = QFormLayout()
        form.setHorizontalSpacing(14)
        self.printer = QComboBox()
        self.printer.addItems(self.names or ["No printer found"])
        if default:
            self.printer.setCurrentText(default)
        self.printer.setEnabled(bool(self.names))
        self.copies = QSpinBox(minimum=1, maximum=999)
        self.collate = QCheckBox("Collate (1 2 3, 1 2 3)", checked=True)
        self.sides = QComboBox()
        for text, key in (("One side", "one-sided"), ("Both sides, turn on the long edge", "two-sided-long-edge"),
                          ("Both sides, turn on the short edge", "two-sided-short-edge")):
            self.sides.addItem(text, key)
        self.paper = QComboBox()
        for text, key in PAPERS.items():
            self.paper.addItem(text, key)
        self.per_sheet = QComboBox()
        for n in (1, 2, 4, 6, 9, 16):
            self.per_sheet.addItem(str(n), n)
        self.scaling = QComboBox()
        for text, key in (("Actual size", "none"), ("Fit to the paper", "fit"), ("Fill the paper", "fill")):
            self.scaling.addItem(text, key)
        form.addRow("Printer", self.printer)
        form.addRow("Copies", self.copies)
        form.addRow("", self.collate)
        side.addLayout(form)
        side.addWidget(_title("Pages"))
        self.all, self.one, self.some = QRadioButton(f"All {self.preview.count}"), QRadioButton(f"This page ({current_page})"), QRadioButton("Choose")
        self.all.setChecked(True)
        self.which = QLineEdit(placeholderText="1-3, 7")
        self.which.textEdited.connect(lambda: self.some.setChecked(True))
        row = QHBoxLayout()
        row.addWidget(self.some)
        row.addWidget(self.which, 1)
        side.addWidget(self.all)
        side.addWidget(self.one)
        side.addLayout(row)
        side.addWidget(_title("Paper"))
        form2 = QFormLayout()
        form2.setHorizontalSpacing(14)
        form2.addRow("Sides", self.sides)
        form2.addRow("Paper size", self.paper)
        form2.addRow("Pages per sheet", self.per_sheet)
        form2.addRow("Scale", self.scaling)
        side.addLayout(form2)
        self.more = QPushButton("Printer's own options…")
        self.more.setAutoDefault(False)
        self.more.setEnabled(bool(self.names))
        self.more.clicked.connect(self._show_options)
        side.addWidget(self.more)
        self.box = QScrollArea(widgetResizable=True, frameShape=QFrame.NoFrame)
        self.box.hide()
        side.addWidget(self.box, 1)
        self.note = QLabel("")
        self.note.setWordWrap(True)
        self.note.setObjectName("dim")
        side.addWidget(self.note)
        side.addStretch(1)
        side.addLayout(_buttons(self, "Print", self._print))
        holder = QWidget()
        holder.setLayout(side)
        holder.setFixedWidth(340)
        outer.addWidget(holder)
        for signal in (self.all.toggled, self.one.toggled, self.some.toggled, self.which.textChanged, self.per_sheet.currentIndexChanged):
            signal.connect(lambda *_: self._refresh())
        self.printer.currentIndexChanged.connect(lambda *_: (self._options.clear(), self.box.hide()))
        self.resize(900, 680)
        self._refresh()

    def chosen_pages(self) -> list[int]:
        if self.one.isChecked():
            return [min(self.current, self.preview.count)]
        if self.some.isChecked():
            return printing.parse_pages(self.which.text(), self.preview.count)
        return list(range(1, self.preview.count + 1))

    def _refresh(self) -> None:
        try:
            pages = self.chosen_pages()
            self.note.setText("" if self.names else "Add a printer in your desktop's Settings, under Printers. Export as PDF works without one.")
            self.go.setEnabled(bool(self.names))
        except ValueError as e:
            self.note.setText(str(e))
            self.go.setEnabled(False)
            return
        self.preview.show_pages(pages, self.per_sheet.currentData())
        self.where.setText(f"Sheet {self.preview.sheet + 1} of {self.preview.sheets()}")

    def _show_options(self) -> None:
        self._options.clear()
        body = QWidget()
        form = QFormLayout(body)
        for o in printing.printer_options(self.printer.currentText()):
            if o.key in ("PageSize", "PageRegion", "Duplex"):
                continue
            c = QComboBox()
            c.addItems(o.choices)
            c.setCurrentText(o.current)
            c.setMaximumWidth(150)
            form.addRow(o.label, c)
            self._options[o.key] = (c, o.current)
        if not self._options:
            form.addRow(QLabel("This printer offers no more options."))
        self.box.setWidget(body)
        self.box.show()

    def job(self) -> printing.Job:
        return printing.Job(
            printer=self.printer.currentText() if self.names else "", copies=self.copies.value(), collate=self.collate.isChecked(),
            pages=[] if self.all.isChecked() else self.chosen_pages(), sides=self.sides.currentData(),
            paper=self.paper.currentData(), per_sheet=self.per_sheet.currentData(), scaling=self.scaling.currentData(),
            extra={k: c.currentText() for k, (c, was) in self._options.items() if c.currentText() != was}, title=self.title)

    def _print(self) -> None:
        ok, said = printing.send(self.job(), self.pdf)
        if ok:
            self.accept()
        else:
            self.note.setText("The print system said: " + (said or "no reason given"))

    def done(self, result) -> None:
        self.preview.close_file()
        super().done(result)


class PdfOptions(QDialog):
    def __init__(self, count: int, parent=None):
        super().__init__(parent)
        self.count = count
        self.setWindowTitle("Export as PDF")
        box = QVBoxLayout(self)
        box.setContentsMargins(16, 14, 16, 14)
        form = QFormLayout()
        form.setHorizontalSpacing(14)
        self.pages = QLineEdit(placeholderText="All, or 1-3, 7")
        self.kind = QComboBox()
        for text, key in (("Normal PDF", 0), ("For archiving (PDF/A-2b)", 2), ("For archiving (PDF/A-3b)", 3)):
            self.kind.addItem(text, key)
        self.outline = QCheckBox("Headings as bookmarks", checked=True)
        self.tagged = QCheckBox("Accessible to screen readers (tagged)", checked=True)
        self.password = QLineEdit(placeholderText="None", echoMode=QLineEdit.Password)
        self.again = QLineEdit(echoMode=QLineEdit.Password)
        form.addRow("Pages", self.pages)
        form.addRow("Kind", self.kind)
        form.addRow("", self.outline)
        form.addRow("", self.tagged)
        form.addRow("Password to open", self.password)
        form.addRow("Type it again", self.again)
        box.addLayout(form)
        self.note = QLabel("")
        self.note.setObjectName("dim")
        self.note.setWordWrap(True)
        box.addWidget(self.note)
        box.addLayout(_buttons(self, "Export…", self._check))
        # The archive format forbids passwords.
        self.kind.currentIndexChanged.connect(lambda: [w.setEnabled(not self.kind.currentData()) for w in (self.password, self.again)])

    def _check(self) -> None:
        try:
            if self.pages.text().strip():
                printing.parse_pages(self.pages.text(), self.count)
        except ValueError as e:
            self.note.setText(str(e))
            return
        if self.password.isEnabled() and self.password.text() != self.again.text():
            self.note.setText("The two passwords are different.")
            return
        self.accept()

    def options(self) -> dict:
        o: dict[str, tuple[str, str]] = {
            "SelectPdfVersion": ("long", str(self.kind.currentData())),
            "ExportBookmarks": ("boolean", str(self.outline.isChecked()).lower()),
            "UseTaggedPDF": ("boolean", str(self.tagged.isChecked()).lower()),
        }
        if self.pages.text().strip():
            o["PageRange"] = ("string", printing.ranges(printing.parse_pages(self.pages.text(), self.count)))
        if self.password.isEnabled() and self.password.text():
            o["EncryptFile"] = ("boolean", "true")
            o["DocumentOpenPassword"] = ("string", self.password.text())
        return {k: {"type": t, "value": v} for k, (t, v) in o.items()}


class SettingsWindow(QDialog):
    def __init__(self, values: dict, parent=None):
        super().__init__(parent)
        self.values = dict(values)
        self.setWindowTitle("Settings")
        box = QVBoxLayout(self)
        box.setContentsMargins(16, 14, 16, 14)
        form = QFormLayout()
        form.setHorizontalSpacing(14)
        form.setVerticalSpacing(10)
        self.author = QLineEdit(values["author"], placeholderText="Not set")
        self.author.setMinimumWidth(280)
        self.folder = QLineEdit(values["save_folder"], placeholderText="Documents")
        pick = QPushButton("Choose…")
        pick.setAutoDefault(False)
        pick.clicked.connect(self._pick)
        row = QHBoxLayout()
        row.addWidget(self.folder, 1)
        row.addWidget(pick)
        self.minutes = QSpinBox(minimum=0, maximum=60, suffix=" minutes", specialValueText="Never")
        self.minutes.setValue(values["safety_minutes"])
        self.mode = QComboBox()
        for key, mode in theme.PAGE_MODES.items():
            self.mode.addItem(mode["label"], key)
        self.mode.setCurrentIndex(max(0, self.mode.findData(values["page_mode"])))
        self.spelling = QCheckBox("Check spelling as you type", checked=values["spelling"])
        self.recent = QCheckBox("Remember the files I opened lately", checked=values["recent"])
        form.addRow("Your name", self.author)
        form.addRow("Save new files in", row)
        form.addRow("Safety copy every", self.minutes)
        form.addRow("Show the page as", self.mode)
        form.addRow("", self.spelling)
        form.addRow("", self.recent)
        box.addLayout(form)
        note = QLabel("Your name goes into the files you make and marks your comments. Leave it empty to keep it out. It takes effect at the next start.")
        note.setWordWrap(True)
        note.setObjectName("dim")
        box.addWidget(note)
        box.addLayout(_buttons(self, "OK"))

    def _pick(self) -> None:
        path = QFileDialog.getExistingDirectory(self, "Save new files in", self.folder.text() or str(Path.home()))
        if path:
            self.folder.setText(path)

    def result_values(self) -> dict:
        return {"author": self.author.text().strip(), "save_folder": self.folder.text().strip(), "safety_minutes": self.minutes.value(),
                "page_mode": self.mode.currentData(), "spelling": self.spelling.isChecked(), "recent": self.recent.isChecked()}


class RecoverWindow(QDialog):
    """Work left behind by a session that ended badly."""

    def __init__(self, found: list[dict], parent=None):
        super().__init__(parent)
        self.setWindowTitle("Recovered work")
        self.choice = "later"
        box = QVBoxLayout(self)
        box.setContentsMargins(16, 14, 16, 14)
        text = QLabel("Phosphor Docs closed without finishing last time. These safety copies hold work that wasn't saved.")
        text.setWordWrap(True)
        box.addWidget(text)
        self.list = QListWidget()
        for f in found:
            name = Path(f["original"]).name if f["original"] else "Untitled document"
            self.list.addItem(f"{name}   {time.strftime('%b %d, %H:%M', time.localtime(f['time']))}")
        self.list.setCurrentRow(0)
        self.list.setMinimumSize(420, 120)
        box.addWidget(self.list)
        row = QHBoxLayout()
        for label, choice in (("Delete it", "delete"), ("Ask me next time", "later"), ("Open it", "open")):
            b = QPushButton(label)
            b.setAutoDefault(choice == "open")
            b.setDefault(choice == "open")
            b.clicked.connect(lambda _=False, c=choice: self._pick(c))
            row.addWidget(b)
            if choice == "delete":
                row.addStretch(1)
        box.addLayout(row)

    def _pick(self, choice: str) -> None:
        if choice == "delete" and QMessageBox.question(self, "Delete the safety copy?", "The unsaved work in it will be gone for good.") != QMessageBox.Yes:
            return
        self.choice = choice
        self.accept()

    def index(self) -> int:
        return self.list.currentRow()


class ShortcutsWindow(QDialog):
    """Every shortcut the menus have, read from the menus themselves, so it can't go out of date."""

    MOVING = [
        ("By word", "Ctrl+Left, Ctrl+Right"), ("Start or end of the line", "Home, End"),
        ("Start or end of the document", "Ctrl+Home, End"), ("Next or previous page", "Ctrl+Page Down, Up"),
        ("Select while moving", "hold Shift"), ("Delete a word", "Ctrl+Backspace, Ctrl+Delete"),
        ("Move a paragraph up or down", "Ctrl+Alt+Up, Ctrl+Alt+Down"),
        ("A space that never breaks the line", "Ctrl+Shift+Space"), ("Next cell in a table", "Tab"),
        ("Zoom", "Ctrl+mouse wheel"), ("Right-click menu", "Menu key, Shift+F10"),
    ]

    def __init__(self, groups: list[tuple[str, list[tuple[str, str]]]], parent=None):
        super().__init__(parent)
        self.setWindowTitle("Keyboard Shortcuts")
        outer = QVBoxLayout(self)
        outer.setContentsMargins(16, 14, 16, 14)
        body = QWidget()
        columns = QHBoxLayout(body)
        columns.setSpacing(28)
        groups = [*groups, ("Moving and selecting", self.MOVING)]
        total = sum(len(rows) + 2 for _, rows in groups)
        column, used = None, total
        for name, rows in groups:
            if column is None or used + len(rows) + 2 > total / 3 + 4:
                column, used = QVBoxLayout(), 0
                column.setSpacing(3)
                columns.addLayout(column)
            used += len(rows) + 2
            column.addWidget(_title(name))
            for what, keys in rows:
                line = QHBoxLayout()
                k = QLabel(keys)
                k.setObjectName("value")
                line.addWidget(QLabel(what))
                line.addStretch(1)
                line.addSpacing(18)
                line.addWidget(k)
                column.addLayout(line)
            column.addSpacing(10)
        for i in range(columns.count()):
            columns.itemAt(i).layout().addStretch(1)
        area = QScrollArea(widgetResizable=True, frameShape=QFrame.NoFrame)
        area.setWidget(body)
        outer.addWidget(area, 1)
        row = QHBoxLayout()
        row.addStretch(1)
        close = QPushButton("Close")
        close.setDefault(True)
        close.clicked.connect(self.accept)
        row.addWidget(close)
        outer.addLayout(row)
        self.resize(min(body.sizeHint().width() + 64, 1400), min(body.sizeHint().height() + 110, 720))


class UpdateWindow(QDialog):
    """Asks the system's package tool whether a newer Phosphor Docs is ready. Installing is Software's job."""

    def __init__(self, version: str, parent=None, check=updates.newer, packaged=None):
        super().__init__(parent)
        self.setWindowTitle("Check for Updates")
        self.version, self._check = version, check
        self._result: tuple[str, str] | None = None
        box = QVBoxLayout(self)
        box.setContentsMargins(18, 16, 18, 14)
        box.setSpacing(10)
        self.said = QLabel("")
        self.said.setWordWrap(True)
        self.said.setMinimumWidth(400)
        self.more = QLabel("")
        self.more.setWordWrap(True)
        self.more.setObjectName("dim")
        box.addWidget(self.said)
        box.addWidget(self.more)
        row = QHBoxLayout()
        row.addStretch(1)
        self.action, close = QPushButton(""), QPushButton("Close")
        self.action.setAutoDefault(False)
        self.action.hide()
        close.setDefault(True)
        close.clicked.connect(self.accept)
        row.addWidget(self.action)
        row.addWidget(close)
        box.addLayout(row)
        if not (updates.from_package() if packaged is None else packaged):
            self.said.setText(f"This is Phosphor Docs {version}. It wasn't installed from the Phosphor repository, so it doesn't update with the system.")
            self.more.setText("New versions are on its Releases page. Installed from the Phosphor repository, it updates with your other apps.")
            self._offer("Open the Releases Page", lambda: QDesktopServices.openUrl(QUrl(updates.HOME_PAGE)))
            return
        self.said.setText("Asking the software source…")
        self.more.setText("Phosphor Docs itself doesn't go online. It asks this computer's own update service, the one behind Software.")
        threading.Thread(target=self._ask, daemon=True).start()
        self._poll = QTimer(self, interval=150, timeout=self._look)
        self._poll.start()

    def _offer(self, text: str, slot) -> None:
        self.action.setText(text)
        self.action.clicked.connect(slot)
        self.action.show()

    def _ask(self) -> None:
        try:
            found = self._check()
            self._result = ("new", found) if found else ("none", "")
        except updates.NotFollowed:
            self._result = ("alone", "")
        except updates.CheckError as e:
            self._result = ("error", str(e))
        except Exception as e:      # nothing here may take the window down
            self._result = ("error", str(e))

    def _software(self) -> None:
        if not updates.open_software():
            self.more.setText(f"Software isn't installed here. In a terminal: sudo dnf upgrade {updates.PACKAGE}")

    def _look(self) -> None:
        if self._result is None:
            return
        self._poll.stop()
        kind, text = self._result
        if kind == "none":
            self.said.setText(f"Phosphor Docs {self.version} is the newest version.")
            self.more.setText("")
        elif kind == "alone":
            self.said.setText(f"This is Phosphor Docs {self.version}. This computer doesn't look for its updates.")
            self.more.setText("It was installed from a single downloaded file. With the Phosphor repository added, "
                              "it updates with your other apps. The page behind this button says how.")
            self._offer("How to Add the Repository", lambda: QDesktopServices.openUrl(QUrl(updates.REPOSITORY)))
        elif kind == "new":
            self.said.setText(f"Phosphor Docs {text} is ready." if text[:1].isdigit() else "A newer Phosphor Docs is ready.")
            self.more.setText(f"You have {self.version}. Updates are installed in Software, on its Updates page, with your other apps.")
            self._offer("Open Software", self._software)
        else:
            self.said.setText("Phosphor Docs couldn't find out whether an update is ready.")
            self.more.setText(f"{text} Software's Updates page shows what is waiting.")
            self._offer("Open Software", self._software)
