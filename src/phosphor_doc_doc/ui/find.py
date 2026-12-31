# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""Find and replace: one quiet strip under the toolbar, never a window over the text."""

from __future__ import annotations

import json

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QCheckBox, QHBoxLayout, QLabel, QLineEdit, QPushButton, QToolButton, QVBoxLayout, QWidget

import qtawesome as qta

from ..engine import lok
from . import theme

FIND, FIND_ALL, REPLACE, REPLACE_ALL = 0, 1, 2, 3
_IGNORE_CASE, _WHOLE_WORD = 256, 16


class FindBar(QWidget):
    def __init__(self, window):
        super().__init__(window)
        self.window_ = window
        self._then = None           # what to do once the engine has said how many there are
        rows = QVBoxLayout(self)
        rows.setContentsMargins(10, 6, 10, 6)
        rows.setSpacing(5)
        self.what = QLineEdit(placeholderText="Find")
        self.with_ = QLineEdit(placeholderText="Replace with")
        for e in (self.what, self.with_):
            e.setMaximumWidth(320)
            e.setMinimumWidth(180)
        self.case = QCheckBox("Match case")
        self.words = QCheckBox("Whole words")
        self.said = QLabel("")
        self.said.setObjectName("dim")
        top, self.lower = QHBoxLayout(), QWidget()
        low = QHBoxLayout(self.lower)
        low.setContentsMargins(0, 0, 0, 0)

        def button(text, slot, tip=""):
            b = QPushButton(text)
            b.setToolTip(tip)
            b.clicked.connect(slot)
            return b
        for w in (self.what, button("Previous", lambda: self.find(True), "Shift+F3"), button("Next", lambda: self.find(), "F3"),
                  button("Find All", self.find_all, "Select every match"), self.case, self.words, self.said):
            top.addWidget(w)
        top.addStretch(1)
        close = QToolButton(toolTip="Close  (Esc)")
        close.setIcon(qta.icon("ph.x", color=theme.LABEL, color_active=theme.HOVER_FG))
        close.setAccessibleName("Close")
        close.clicked.connect(self.dismiss)
        top.addWidget(close)
        for w in (self.with_, button("Replace", self.replace), button("Replace All", self.replace_all)):
            low.addWidget(w)
        low.addStretch(1)
        rows.addLayout(top)
        rows.addWidget(self.lower)
        self.what.returnPressed.connect(self.find)
        self.with_.returnPressed.connect(self.replace)
        self.what.textChanged.connect(lambda: self.said.setText(""))
        self.hide()

    def open(self, replace: bool = False) -> None:
        self.lower.setVisible(replace)
        self.show()
        chosen = self.window_.doc.selection().strip() if self.window_.doc else ""
        if chosen and "\n" not in chosen and len(chosen) < 100:
            self.what.setText(chosen)
        self.what.setFocus()
        self.what.selectAll()

    def dismiss(self) -> None:
        self.hide()
        self.window_.canvas.setFocus()

    def keyPressEvent(self, event) -> None:
        if event.key() == Qt.Key_Escape:
            self.dismiss()
        else:
            super().keyPressEvent(event)

    def _search(self, command: int, backward: bool = False) -> bool:
        if not self.window_.doc or not self.what.text():
            return False
        args = {
            "SearchItem.SearchString": ("string", self.what.text()),
            "SearchItem.ReplaceString": ("string", self.with_.text()),
            "SearchItem.Backward": ("boolean", "true" if backward else "false"),
            "SearchItem.SearchFlags": ("long", str(_WHOLE_WORD if self.words.isChecked() else 0)),
            "SearchItem.TransliterateFlags": ("long", str(0 if self.case.isChecked() else _IGNORE_CASE)),
            "SearchItem.Command": ("long", str(command)),
        }
        self.window_.doc.command(".uno:ExecuteSearch", json.dumps({k: {"type": t, "value": v} for k, (t, v) in args.items()}))
        return True

    def find(self, backward: bool = False) -> None:
        self._then = None
        self.said.setText("")
        self._search(FIND, backward is True)

    def find_all(self) -> None:
        self._then = "count"
        self._search(FIND_ALL)

    def replace(self) -> None:
        self._then = None
        self._search(REPLACE)

    def replace_all(self) -> None:
        self._then = "replace"
        self._search(FIND_ALL)

    def on_event(self, kind: int, payload: str) -> None:
        if kind == lok.SEARCH_NOT_FOUND:
            self._then = None
            self.said.setText("Not found")
        elif kind == lok.SEARCH_RESULT and self._then:
            try:
                n = len(json.loads(payload).get("searchResultSelection", []))
            except ValueError:
                return
            then, self._then = self._then, None
            if then == "replace":
                self._search(REPLACE_ALL)
            self.said.setText(f"{n} {'replaced' if then == 'replace' else 'found'}")
