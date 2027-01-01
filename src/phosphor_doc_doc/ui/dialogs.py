# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""The engine's own dialogs, drawn as Phosphor windows.

LibreOffice has a mature dialog for nearly every formatting job. Through LibreOfficeKit it
does not open a window for one: it describes the dialog as JSON (each control with a type, an
id, a place in a grid and a value) and keeps running. This module turns that description into
Qt controls, sends each change back to the engine, and applies what the engine answers (a
control that changed, greyed out or disappeared).

So the settings, their limits and their meaning are LibreOffice's; the window is ours. The
message format is defined by vcl/jsdialog (jsdialogbuilder.cxx writes it, executor.cxx reads
the answers). Decision D29.
"""

from __future__ import annotations

import base64
import json
import re
import threading
from pathlib import Path

import qtawesome as qta
from PySide6.QtCore import QDate, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QIcon, QImage, QPixmap
from PySide6.QtWidgets import (
    QAbstractItemView, QButtonGroup, QCalendarWidget, QCheckBox, QComboBox, QDialog, QFrame,
    QGridLayout, QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem, QPlainTextEdit,
    QPushButton, QRadioButton, QScrollArea, QScrollBar, QSizePolicy, QStackedWidget, QToolButton,
    QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget,
)

from . import theme

# Only these arrive as windows. The engine also describes a sidebar, a ribbon and a formula
# bar this way; Phosphor Docs has its own interface and ignores them.
WINDOW_KINDS = {"dialog", "popup", "modalpopup", "messagebox"}
# Buttons and tabs that lead nowhere here: Help opens LibreOffice's website, and the others
# configure things only LibreOffice's own interface shows.
HIDE_BUTTONS = {"help"}
HIDE_TABS = {"asiantypo", "asianlayout", "customprops", "cmisprops", "macros", "macro", "general_cmis"}
UNIT_TWIPS = {"″": 1440, '"': 1440, "in": 1440, "inch": 1440, "cm": 566.93, "mm": 56.693, "pt": 20, "pi": 240}
_IGNORED = {"scrollbar", "scrollbarbox", "control", "dockingwindow", "floatingwindow"}


def label(text: str) -> str:
    """LibreOffice marks the shortcut letter with ~; Qt with &."""
    return (text or "").replace("&", "&&").replace("~", "&", 1)


def percent(text: str) -> str:
    return "".join(chr(b) if chr(b).isascii() and chr(b).isalnum() else f"%{b:02X}" for b in text.encode())


def pixmap(uri: str) -> QPixmap:
    data = base64.b64decode(uri.partition(",")[2]) if uri.startswith("data:") else b""
    return QPixmap.fromImage(QImage.fromData(data)) if data else QPixmap()


def parse_number(typed: str, shown: str) -> float | None:
    """What was typed as a plain number in the unit the box is showing ('2 cm' in an inch box)."""
    m = re.match(r"\s*([-+]?\d*[.,]?\d+)\s*([^\d\s]*)", typed)
    if not m:
        return None
    value = float(m[1].replace(",", "."))
    unit = re.sub(r"[-+\d.,\s]", "", shown).lower()
    typed_unit = m[2].lower()
    if typed_unit and typed_unit != unit and typed_unit in UNIT_TWIPS and unit in UNIT_TWIPS:
        value *= UNIT_TWIPS[typed_unit] / UNIT_TWIPS[unit]
    return value


class NumberBox(QWidget):
    """A number with its unit and two small arrows. The engine formats the text ('0.79″')."""

    changed = Signal(str)

    def __init__(self, node: dict):
        super().__init__()
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(2)
        self.edit = QLineEdit()
        self.edit.setMinimumWidth(66)
        self.edit.setMaximumWidth(110)
        self.edit.editingFinished.connect(self._typed)
        row.addWidget(self.edit)
        for mark, sign in (("−", -1), ("+", 1)):
            b = QToolButton(text=mark, autoRepeat=True)
            b.setFocusPolicy(Qt.NoFocus)
            b.clicked.connect(lambda _=False, s=sign: self.step(s))
            row.addWidget(b)
        row.addStretch(1)
        self.show_node(node)

    def show_node(self, node: dict) -> None:
        self.shown = str(node.get("text", ""))
        self.value = node.get("value")
        if self.value is None:
            self.value = parse_number(self.shown, self.shown) or 0
        self.value = float(self.value)
        self.low, self.high = float(node.get("min", -1e9)), float(node.get("max", 1e9))
        self.inc = float(node.get("step") or 1)
        if self.edit.text() != self.shown:
            self.edit.setText(self.shown)

    def step(self, sign: int) -> None:
        self._send(self.value + sign * self.inc)

    def _typed(self) -> None:
        if self.edit.text() == self.shown:
            return
        value = parse_number(self.edit.text(), self.shown)
        if value is None:
            self.edit.setText(self.shown)
        else:
            self._send(value)

    def _send(self, value: float) -> None:
        self.value = max(self.low, min(self.high, value))
        text = f"{self.value:.4f}".rstrip("0").rstrip(".") or "0"
        unit = re.sub(r"[-+\d.,]", "", self.shown)
        self.shown = f"{self.value:g}{unit}" if abs(self.value) < 1e6 else text
        self.edit.setText(self.shown)
        self.changed.emit(text)

    def keyPressEvent(self, event) -> None:
        if event.key() in (Qt.Key_Up, Qt.Key_Down):
            self.step(1 if event.key() == Qt.Key_Up else -1)
        else:
            super().keyPressEvent(event)


class Picture(QLabel):
    """A drawing the engine made (a preview, a colour chart). Clicks go back as fractions."""

    clicked = Signal(str, str)

    def __init__(self, node: dict):
        super().__init__()
        self.setAlignment(Qt.AlignLeft | Qt.AlignTop)
        self.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Maximum)
        self.show_node(node)

    def show_node(self, node: dict) -> None:
        pm = pixmap(node.get("image", ""))
        if not pm.isNull():
            self.setPixmap(pm)
            self.setFixedSize(pm.size())
        else:
            self.setFixedSize(0, 0)

    def _where(self, event) -> str:
        p = event.position()
        return f"{p.x() / max(1, self.width()):.5f};{p.y() / max(1, self.height()):.5f}"

    def mousePressEvent(self, event) -> None:
        self.clicked.emit("mousedown", self._where(event))
        self.clicked.emit("click", self._where(event))

    def mouseMoveEvent(self, event) -> None:
        if event.buttons():
            self.clicked.emit("mousemove", self._where(event))

    def mouseReleaseEvent(self, event) -> None:
        self.clicked.emit("mouseup", self._where(event))

    def mouseDoubleClickEvent(self, event) -> None:
        self.clicked.emit("dblclick", self._where(event))


class Cell(QWidget):
    """Holds one control, so an updated one can take the old one's exact place."""

    def __init__(self, inner: QWidget, wide: bool = False):
        super().__init__()
        self.box = QVBoxLayout(self)
        self.box.setContentsMargins(0, 0, 0, 0)
        self.inner = inner
        self.box.addWidget(inner)

    def swap(self, inner: QWidget) -> None:
        self.box.removeWidget(self.inner)
        self.inner.hide()
        self.inner.deleteLater()
        self.inner = inner
        self.box.addWidget(inner)


class EngineDialog(QDialog):
    """One window the engine described. `send(window, args)` carries the answers back."""

    def __init__(self, message: dict, send, parent=None):
        super().__init__(parent)
        self.window_id = str(message["id"])
        self.kind = message.get("jsontype", "dialog")
        self.is_popup = self.kind in ("popup", "modalpopup")
        self.is_message = message.get("type") == "messagebox"
        self._send = send
        self._cells: dict[str, Cell] = {}
        self._nodes: dict[str, dict] = {}
        self._groups: dict[str, QButtonGroup] = {}
        self._quiet = False
        self._closed_by_engine = False
        self._responses = {r["id"]: r["response"] for r in message.get("responses", [])}
        if self.is_popup:
            self.setWindowFlags(Qt.Popup)
        self.setObjectName("engineDialog")
        self.setWindowTitle(message.get("title") or message.get("text") or "")
        self.setModal(message.get("type") == "dialog" and not self.is_popup)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(*((8,) * 4 if self.is_popup else (14, 12, 14, 12)))
        self._quiet = True
        for child in message.get("children", []):
            w = self._build(child)
            if w:
                outer.addWidget(w)
        self._quiet = False
        focus = self._cells.get(message.get("init_focus_id", ""))
        if focus:
            focus.inner.setFocus()

    # ---- talking to the engine ------------------------------------------------------

    def tell(self, control: str, kind: str, command: str, data="") -> None:
        if not self._quiet:
            self._send(self.window_id, {"id": control, "type": kind, "cmd": command, "data": data})

    def engine_closed(self) -> None:
        self._closed_by_engine = True
        self.close()

    _pages: QStackedWidget | None = None

    def showEvent(self, event) -> None:
        """Room for the largest page, as far as the screen allows, so nothing hides behind a bar."""
        if self._pages:
            # Measure with the stylesheet's padding in place, not before it.
            for w in self._pages.findChildren(QWidget):
                w.ensurePolished()
            for w in self._pages.findChildren(QWidget):
                if w.layout():
                    w.layout().invalidate()
            hints = [self._pages.widget(i).widget().sizeHint() for i in range(self._pages.count())]
            room = self.screen().availableSize()
            self._pages.setMinimumSize(max(420, min(room.width() - 320, 820, max(h.width() for h in hints) + 14)),
                                       max(300, min(room.height() - 180, 600, max(h.height() for h in hints) + 6)))
            self._pages = None
            self.adjustSize()
        super().showEvent(event)

    def reject(self) -> None:           # Escape
        self.close()

    def closeEvent(self, event) -> None:
        if not self._closed_by_engine:
            self._closed_by_engine = True
            self.tell("__POPOVER__" if self.is_popup else "__DIALOG__",
                      "popover" if self.is_popup else "dialog", "close")
        super().closeEvent(event)

    def update_control(self, node: dict) -> None:
        cell = self._cells.get(node.get("id", ""))
        if not cell:
            return
        self._nodes[node["id"]] = node
        self._quiet = True
        try:
            inner = cell.inner
            if hasattr(inner, "show_node") and node.get("type") != "tabcontrol":
                inner.show_node(node)
            else:
                focus = inner.hasFocus()
                at = inner.cursorPosition() if isinstance(inner, QLineEdit) else None
                if isinstance(inner, QLineEdit):
                    if inner.text() != node.get("text", ""):
                        inner.setText(node.get("text", ""))
                        inner.setCursorPosition(min(at, len(inner.text())))
                else:
                    new = self._make(node)
                    if new:
                        cell.swap(new)
                        if focus:
                            new.setFocus()
            cell.setEnabled(node.get("enabled", True))
            cell.setVisible(node.get("visible", True))
        finally:
            self._quiet = False

    def action(self, data: dict) -> None:
        """A small change to one control: show, hide, grey out, new text, new selection."""
        cell = self._cells.get(data.get("control_id", ""))
        what = data.get("action_type")
        if not cell or not what:
            return
        self._quiet = True
        try:
            inner = cell.inner
            if what in ("show", "hide"):
                cell.setVisible(what == "show")
            elif what in ("enable", "disable"):
                cell.setEnabled(what == "enable")
            elif what == "grab_focus":
                inner.setFocus()
            elif what == "setText":
                if isinstance(inner, NumberBox):
                    inner.show_node({**self._nodes[data["control_id"]], "text": data.get("text", ""), "value": None})
                elif isinstance(inner, QComboBox) and inner.isEditable():
                    inner.setEditText(data.get("text", ""))
                elif isinstance(inner, QPlainTextEdit):
                    if inner.toPlainText() != data.get("text", ""):
                        inner.setPlainText(data.get("text", ""))
                elif hasattr(inner, "setText") and inner.text() != data.get("text", ""):
                    inner.setText(data.get("text", ""))
            elif what == "select":
                pos = int(data.get("position", -1))
                if isinstance(inner, QComboBox):
                    inner.setCurrentIndex(pos)
                elif isinstance(inner, QListWidget):
                    inner.setCurrentRow(pos)
                elif isinstance(inner, QTreeWidget):
                    self._tree_select(inner, pos)
            elif what == "rendered_entry" and isinstance(inner, QListWidget):
                item = inner.item(int(data["pos"]))
                if item:
                    raw = data["image"]
                    item.setIcon(QIcon(pixmap(raw if raw.startswith("data:") else "data:image/png;base64," + raw)))
        finally:
            self._quiet = False

    # ---- building -------------------------------------------------------------------

    def _build(self, node: dict) -> QWidget | None:
        kind = node.get("type", "")
        if kind in _IGNORED:
            return None
        if kind == "borderwindow":      # LibreOffice's frame around a control
            real = [c for c in node.get("children", []) if c.get("type") not in _IGNORED]
            return self._build(real[0]) if real else None
        if node.get("id") in HIDE_BUTTONS and kind == "pushbutton":
            return None
        inner = self._make(node)
        if inner is None:
            return None
        cell = Cell(inner)
        if node.get("id"):
            self._cells[node["id"]] = cell
            self._nodes[node["id"]] = node
        tip = (node.get("aria") or {}).get("description")
        if tip:
            cell.setToolTip(tip)
        cell.setEnabled(node.get("enabled", True))
        if node.get("visible") is False and kind != "tabpage":
            cell.setVisible(False)
        return cell

    def _make(self, node: dict) -> QWidget | None:
        return getattr(self, "_make_" + node.get("type", ""), self._make_container)(node)

    def _fill(self, node: dict, layout) -> None:
        for child in node.get("children", []):
            w = self._build(child)
            if w:
                layout.addWidget(w)

    def _make_container(self, node: dict) -> QWidget:
        w = QWidget()
        box = QVBoxLayout(w) if node.get("vertical", True) else QHBoxLayout(w)
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(8)
        self._fill(node, box)
        if not node.get("vertical", True):
            box.addStretch(1)
        return w

    def _make_grid(self, node: dict) -> QWidget:
        w = QWidget()
        g = QGridLayout(w)
        g.setContentsMargins(0, 0, 0, 0)
        g.setHorizontalSpacing(12)
        g.setVerticalSpacing(8)
        row = 0
        for child in node.get("children", []):
            built = self._build(child)
            if not built:
                continue
            top, left = int(child.get("top", row) or 0), int(child.get("left", 0) or 0)
            g.addWidget(built, top, left, int(child.get("height", 1) or 1), int(child.get("width", 1) or 1), Qt.AlignTop if child.get("type") in ("grid", "frame", "container") else Qt.Alignment())
            row = top + 1
        g.setRowStretch(g.rowCount(), 1)
        return w

    def _make_frame(self, node: dict) -> QWidget:
        w = QWidget()
        box = QVBoxLayout(w)
        box.setContentsMargins(0, 2, 0, 6)
        box.setSpacing(6)
        children = [c for c in node.get("children", []) if c.get("type") not in _IGNORED]
        for i, child in enumerate(children):
            built = self._build(child)
            if not built:
                continue
            if i == 0 and child.get("type") == "fixedtext":
                built.inner.setObjectName("sectionTitle")
                box.addWidget(built)
            else:
                body = QWidget()
                pad = QVBoxLayout(body)
                pad.setContentsMargins(10, 0, 0, 0)
                pad.addWidget(built)
                box.addWidget(body)
        return w

    def _make_expander(self, node: dict) -> QWidget:
        w = QWidget()
        box = QVBoxLayout(w)
        box.setContentsMargins(0, 0, 0, 0)
        children = [c for c in node.get("children", []) if c.get("type") not in _IGNORED]
        title = next((c.get("text", "") for c in children if c.get("type") == "fixedtext"), "More")
        head = QToolButton(text=title.replace("~", ""), checkable=True, arrowType=Qt.RightArrow, toolButtonStyle=Qt.ToolButtonTextBesideIcon)
        box.addWidget(head)
        body = QWidget()
        inner = QVBoxLayout(body)
        inner.setContentsMargins(12, 0, 0, 0)
        for c in children:
            if c.get("type") != "fixedtext":
                built = self._build(c)
                if built:
                    inner.addWidget(built)
        body.setVisible(bool(node.get("expanded")))
        head.setChecked(bool(node.get("expanded")))

        def flip(on):
            body.setVisible(on)
            head.setArrowType(Qt.DownArrow if on else Qt.RightArrow)
            self.tell(node["id"], "expander", "toggle")
            QTimer.singleShot(0, self.adjustSize)
        head.toggled.connect(flip)
        box.addWidget(body)
        return w

    def _make_tabcontrol(self, node: dict) -> QWidget:
        shown = [(i, t) for i, t in enumerate(node.get("tabs", [])) if t.get("id") not in HIDE_TABS]
        children = [c for c in node.get("children", []) if c.get("type") not in _IGNORED]
        if len(shown) == 1 and shown[0][0] < len(children):     # a single tab is just a page
            return self._build({**children[shown[0][0]], "visible": True}) or QWidget()
        w = QWidget()
        row = QHBoxLayout(w)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(16)
        names, pages = QListWidget(), QStackedWidget()
        names.setObjectName("tabs")
        for n, (i, tab) in enumerate(shown):
            names.addItem(tab.get("text", "").replace("~", ""))
            page = self._build({**children[i], "visible": True}) if i < len(children) else QWidget()
            area = QScrollArea(widgetResizable=True, frameShape=QFrame.NoFrame)
            area.setWidget(page or QWidget())
            pages.addWidget(area)
            if tab.get("id") == node.get("selected"):
                names.setCurrentRow(n)
                pages.setCurrentIndex(n)
        names.setFixedWidth(max(110, names.sizeHintForColumn(0) + 28))

        def pick(n):
            if 0 <= n < len(shown):
                pages.setCurrentIndex(n)
                self.tell(node["id"], "tabcontrol", "selecttab", shown[n][0])
        names.currentRowChanged.connect(pick)
        self._pages = pages
        row.addWidget(names)
        row.addWidget(pages, 1)
        w.tab_names = names
        return w

    def _make_tabpage(self, node: dict) -> QWidget:
        w = QWidget()
        box = QVBoxLayout(w)
        box.setContentsMargins(0, 0, 8, 0)
        self._fill(node, box)
        box.addStretch(1)
        return w

    def _make_scrollwindow(self, node: dict) -> QWidget:
        if not node.get("user_managed_scrolling"):
            return self._make_container({**node, "vertical": True})
        # The engine draws only the part in view (the special characters chart), so the bar
        # moves the engine's view rather than ours.
        w = QWidget()
        row = QHBoxLayout(w)
        row.setContentsMargins(0, 0, 0, 0)
        self._fill(node, row)
        v = node.get("vertical") or {}
        bar = QScrollBar(Qt.Vertical)
        bar.setRange(int(v.get("lower", 0)), max(0, int(v.get("upper", 0) - v.get("page_size", 0))))
        bar.setPageStep(int(v.get("page_increment", 1) or 1))
        bar.setValue(int(v.get("value", 0)))
        bar.valueChanged.connect(lambda n: self.tell(node["id"], "scrolledwindow", "scrollv", n))
        row.addWidget(bar)
        row.addStretch(1)
        return w

    def _make_buttonbox(self, node: dict) -> QWidget:
        w = QWidget()
        row = QHBoxLayout(w)
        row.setContentsMargins(0, 8, 0, 0)
        built = []
        for child in node.get("children", []):
            b = self._build(child)
            if b:
                built.append((child.get("id"), b))
        first = [b for i, b in built if i not in ("ok", "cancel", "close", "apply")]
        last = [b for i, b in built if i in ("ok", "cancel", "close", "apply")]
        if node.get("layoutstyle") != "end":
            first, last = [b for _, b in built], []
        for b in first:
            row.addWidget(b)
        row.addStretch(1)
        for b in last:
            row.addWidget(b)
        return w

    def _make_fixedtext(self, node: dict) -> QWidget:
        t = QLabel(node.get("text", "").replace("~", ""))
        t.setWordWrap(len(t.text()) > 70)
        return t

    def _make_separator(self, node: dict) -> QWidget:
        f = QFrame()
        f.setObjectName("rule")
        f.setFixedHeight(1) if node.get("orientation") != "vertical" else f.setFixedWidth(1)
        return f

    def _make_image(self, node: dict) -> QWidget:
        t = QLabel()
        t.setPixmap(pixmap(node.get("image", "")))
        return t

    def _make_drawingarea(self, node: dict) -> QWidget:
        p = Picture(node)
        if node.get("id"):
            p.clicked.connect(lambda what, at: self.tell(node["id"], "drawingarea", what, at))
        return p

    def _make_pushbutton(self, node: dict) -> QWidget | None:
        control = node.get("id", "")
        if not control:                 # the arrows and drop marks inside other controls
            return None
        b = QPushButton(label(node.get("text", "")))
        if node.get("image") and not node.get("text"):
            b.setIcon(QIcon(pixmap(node["image"])))
        elif not node.get("text") and control in ("back", "next"):
            # Drawn arrows: a stock font set has no glyph for the characters that look like these.
            b.setIcon(qta.icon("ph.caret-left" if control == "back" else "ph.caret-right", color=theme.LABEL))
            b.setAccessibleName("Back" if control == "back" else "Next")
        if node.get("isToggle"):
            b.setCheckable(True)
            b.setChecked(bool(node.get("checked")))
        b.setDefault(control == "ok" or bool(node.get("has_default")))
        b.setAutoDefault(control == "ok")
        if control in self._responses:
            b.clicked.connect(lambda: self._respond(control))
        else:
            b.clicked.connect(lambda: self.tell(control, "pushbutton", "click"))
        return b

    def _respond(self, control: str) -> None:
        # A box still being typed in reports on leaving it; make sure that happens first.
        focus = self.focusWidget()
        if isinstance(focus, QLineEdit):
            focus.editingFinished.emit()
        self.tell(control, "responsebutton", "click", self._responses[control])

    def _make_responsebutton(self, node: dict) -> QWidget | None:
        return self._make_pushbutton(node)

    # A notice's own OK comes under a name of its own. Without these lines it wasn't drawn at
    # all, and "The spellcheck is complete." could only be closed from the window's corner.
    _make_okbutton = _make_cancelbutton = _make_closebutton = _make_responsebutton

    def _make_helpbutton(self, node: dict) -> QWidget | None:
        return None                     # opens LibreOffice's website

    def _make_linkbutton(self, node: dict) -> QWidget | None:
        return None                     # opens a web page

    def _make_checkbox(self, node: dict) -> QWidget:
        c = QCheckBox(label(node.get("text", "")))
        c.setChecked(node.get("checked") is True)
        c.clicked.connect(lambda on: self.tell(node["id"], "checkbox", "change", "true" if on else "false"))
        return c

    def _make_radiobutton(self, node: dict) -> QWidget:
        r = QRadioButton(label(node.get("text", "")))
        group = self._groups.setdefault(node.get("group") or node["id"], QButtonGroup(self))
        group.addButton(r)
        r.setChecked(bool(node.get("checked")))
        r.clicked.connect(lambda: self.tell(node["id"], "radiobutton", "change", "true"))
        return r

    def _make_formattedfield(self, node: dict) -> QWidget:
        n = NumberBox(node)
        n.changed.connect(lambda v: self.tell(node["id"], "spinfield", "change", v))
        return n

    _make_spinfield = _make_formattedfield

    def _make_time(self, node: dict) -> QWidget:
        e = QLineEdit(node.get("text", ""))
        e.setReadOnly(True)
        return e

    def _make_edit(self, node: dict) -> QWidget:
        e = QLineEdit(node.get("text", ""))
        e.setMinimumWidth(150)
        if node.get("password"):
            e.setEchoMode(QLineEdit.Password)
        e.textEdited.connect(lambda t: self.tell(node["id"], "edit", "change", t))
        e.returnPressed.connect(lambda: self.tell(node["id"], "edit", "activate"))
        return e

    def _make_multilineedit(self, node: dict) -> QWidget:
        if self.is_message:
            # A question or a notice: the engine sends its words as a text box. They are for
            # reading, so they are shown as plain words, wrapped.
            said = QLabel(node.get("text", ""))
            said.setWordWrap(True)
            said.setMinimumWidth(320)
            said.setTextInteractionFlags(Qt.TextSelectableByMouse)
            said.setVisible(bool(node.get("text")))
            return said
        e = QPlainTextEdit(node.get("text", ""))
        e.setMinimumHeight(70)
        e.textChanged.connect(lambda: self.tell(node["id"], "edit", "change", e.toPlainText()))
        return e

    def _make_listbox(self, node: dict) -> QWidget:
        c = QComboBox()
        entries = [str(e) for e in node.get("entries", [])]
        c.addItems(entries)
        c.setSizeAdjustPolicy(QComboBox.AdjustToContents)
        c.setMaximumWidth(280)
        chosen = node.get("selectedEntries") or []
        c.setCurrentIndex(int(chosen[0]) if chosen else -1)
        c.activated.connect(lambda i: self.tell(node["id"], "combobox", "selected", f"{i};{c.itemText(i)}"))
        if node.get("type") == "combobox":
            c.setEditable(True)
            c.setMinimumWidth(110)
            c.setEditText(node.get("text", ""))
            c.lineEdit().textEdited.connect(lambda t: self.tell(node["id"], "combobox", "change", t))
        return c

    _make_combobox = _make_listbox

    def _make_menubutton(self, node: dict) -> QWidget:
        b = QPushButton(label(node.get("text", "")))
        b.setObjectName("menuButton")       # its drop arrow is drawn by style(), not a character
        if node.get("image"):
            pm = pixmap(node["image"])
            b.setIcon(QIcon(pm))
            b.setIconSize(pm.size().boundedTo(QSize(140, 18)))
        b.setAutoDefault(False)
        b.clicked.connect(lambda: self.tell(node["id"], "menubutton", "toggle"))
        return b

    def _make_calendar(self, node: dict) -> QWidget:
        c = QCalendarWidget()
        c.setSelectedDate(QDate(node.get("year", 2000), node.get("month", 1), node.get("day", 1)))
        c.clicked.connect(lambda d: self.tell(node["id"], "calendar", "selectdate", d.toString("MM/dd/yyyy")))
        return c

    def _make_iconview(self, node: dict) -> QWidget:
        v = QListWidget()
        v.setViewMode(QListWidget.IconMode)
        v.setResizeMode(QListWidget.Adjust)
        v.setMovement(QListWidget.Static)
        v.setIconSize(QSize(72, 72))
        v.setSpacing(4)
        for e in node.get("entries", []):
            item = QListWidgetItem(str(e.get("text", "")) if node.get("textWithIconEnabled") else "")
            item.setToolTip(str(e.get("tooltip") or e.get("text") or ""))
            if e.get("image"):
                item.setIcon(QIcon(pixmap(e["image"])))
            v.addItem(item)
            if e.get("selected"):
                item.setSelected(True)
            if e.get("ondemand"):
                row = e.get("row", v.count() - 1)
                QTimer.singleShot(0, lambda r=row: self.tell(node["id"], "iconview", "render_entry", f"{r};100;100"))
        v.setMinimumHeight(96)
        v.itemClicked.connect(lambda i: self.tell(
            node["id"], "iconview", "activate" if node.get("singleclickactivate") else "select", v.row(i)))
        v.itemDoubleClicked.connect(lambda i: self.tell(node["id"], "iconview", "activate", v.row(i)))
        return v

    def _make_treelistbox(self, node: dict) -> QWidget:
        t = QTreeWidget()
        t.setHeaderHidden(not node.get("headers"))
        if node.get("headers"):
            t.setHeaderLabels([str(h.get("text", "")) for h in node["headers"]])
        t.setSelectionMode(QAbstractItemView.SingleSelection)
        t.setMinimumSize(150, 130)
        t.setUniformRowHeights(True)

        def add(parent, entries):
            for e in entries:
                cols = [c for c in e.get("columns", []) if "text" in c]
                texts = [str(c["text"]) for c in cols] or [str(e.get("text", ""))]
                item = QTreeWidgetItem(parent, texts)
                item.setData(0, Qt.UserRole, int(e.get("row", 0)))
                if "state" in e:
                    item.setCheckState(0, Qt.Checked if e["state"] in (True, "true", 1) else Qt.Unchecked)
                add(item, e.get("children", []))
                if e.get("selected"):
                    t.setCurrentItem(item)
        add(t, node.get("entries", []))
        t.setRootIsDecorated(any(e.get("children") for e in node.get("entries", [])))
        t.setColumnCount(max([1] + [t.topLevelItem(i).columnCount() for i in range(min(20, t.topLevelItemCount()))]))
        row = lambda i: i.data(0, Qt.UserRole)
        t.currentItemChanged.connect(lambda i, _: i and self.tell(node["id"], "treeview", "select", row(i)))
        t.itemDoubleClicked.connect(lambda i, _: self.tell(node["id"], "treeview", "activate", row(i)))

        def ticked(i, col):
            on = i.checkState(0) == Qt.Checked
            self.tell(node["id"], "treeview", "change",
                      percent(json.dumps({"row": str(row(i)), "value": "true" if on else "false"})))
        t.itemChanged.connect(ticked)
        if t.currentItem():
            QTimer.singleShot(0, lambda: t.currentItem() and t.scrollToItem(t.currentItem()))
        return t

    @staticmethod
    def _tree_select(tree: QTreeWidget, pos: int) -> None:
        for item in tree.findItems("", Qt.MatchContains | Qt.MatchRecursive):
            if item.data(0, Qt.UserRole) == pos:
                tree.setCurrentItem(item)
                return


class DialogHost:
    """Opens, updates and closes engine dialogs as the engine's messages come in."""

    def __init__(self, window, on_close=None):
        self.window = window
        self.open: dict[str, EngineDialog] = {}
        self.on_close = on_close
        self._early: dict[str, list[dict]] = {}    # changes that arrive before their window

    def send(self, window_id: str, args: dict) -> None:
        """Pass an answer to the engine without ever waiting on it for long.

        Most answers are dealt with in a millisecond. But some buttons make the engine ask a
        further question (Correct in the spelling window, at the end of the text: "continue at
        the beginning?") and it then doesn't return until that question is answered, which it
        can't be while this thread is the one waiting. So the answer travels on a thread of its
        own; this one waits a moment for the usual case and then gets on with showing the
        question. Found in 0.1.2's bug pass: before, the program froze for good.
        """
        doc = self.window.doc
        if not doc:
            return
        last = self._sending
        if last and last.is_alive():
            last.join(0.25)
        self._sending = threading.Thread(target=doc.dialog, args=(window_id, args), daemon=True)
        self._sending.start()
        self._sending.join(0.25)

    _sending: threading.Thread | None = None

    def handle(self, payload: str) -> None:
        try:
            m = json.loads(payload)
        except ValueError:
            return
        key = str(m.get("id", ""))
        kind, action = m.get("jsontype"), m.get("action")
        if kind not in WINDOW_KINDS:
            return
        if m.get("children") is not None and action not in ("update", "action"):
            self._show(key, m)
        elif action == "close":
            self._early.pop(key, None)
            d = self.open.pop(key, None)
            if d:
                d.engine_closed()
                d.deleteLater()
                if self.on_close and not self.open:
                    self.on_close()
        elif action in ("update", "action"):
            d = self.open.get(key)
            if not d:
                self._early.setdefault(key, []).append(m)
            elif action == "update" and m.get("control"):
                d.update_control(m["control"])
            elif action == "action" and m.get("data"):
                d.action(m["data"])

    def _show(self, key: str, m: dict) -> None:
        # The full description is newer than any change that came before it.
        self._early.pop(key, None)
        old = self.open.pop(key, None)
        above = next(reversed(self.open.values()), self.window) if self.open else self.window
        d = EngineDialog(m, self.send, above)
        if old:
            old._closed_by_engine = True
            old.close()
            old.deleteLater()
        self.open[key] = d
        if d.is_popup:
            from PySide6.QtGui import QCursor
            d.move(QCursor.pos())
        d.show()

    def close_all(self) -> None:
        """Close every engine window, newest first, and tell the engine about each.

        A question from the engine ("continue at the beginning?") holds the engine until it is
        answered. Closing only our drawing of it left the engine waiting, and the next thing
        asked of it ended the program. Found in 0.1.2's bug pass.
        """
        for d in reversed(list(self.open.values())):
            d.close()                   # tells the engine, unless the engine closed it
            d._closed_by_engine = True
            d.deleteLater()
        self.open.clear()
        self._early.clear()


_CHECK = (Path(__file__).resolve().parent.parent / "assets" / "check.svg").as_posix()


def style() -> str:
    return f"""
QLabel#sectionTitle {{ color: {theme.ACCENT}; background: transparent; font-weight: 600; }}
QFrame#rule {{ background: {theme.PANEL_EDGE}; }}
QListWidget, QTreeWidget, QPlainTextEdit, QTableWidget {{ background: {theme.INPUT_BG}; border: 1px solid {theme.BTN_EDGE}; border-radius: 5px; color: {theme.LABEL}; outline: 0; }}
QListWidget::item, QTreeWidget::item {{ padding: 3px 4px; border-radius: 4px; }}
QListWidget::item:selected, QTreeWidget::item:selected {{ background: {theme.SELECT_BG}; color: {theme.HOVER_FG}; }}
QListWidget#tabs {{ background: transparent; border: none; }}
QListWidget#tabs::item {{ padding: 7px 10px; }}
QHeaderView::section {{ background: {theme.PANEL_FACE}; color: {theme.DIM}; border: none; padding: 4px; }}
QDialog#engineDialog {{ border: 1px solid {theme.PANEL_EDGE}; }}
QPushButton#menuButton {{ background-image: url({theme._CHEVRON}); background-repeat: no-repeat; background-position: right center; background-origin: content; padding-right: 10px; text-align: left; }}
QCheckBox, QRadioButton, QLabel {{ background: transparent; }}
QCheckBox::indicator, QRadioButton::indicator {{ width: 13px; height: 13px; background: {theme.INPUT_BG}; border: 1px solid {theme.DIM}; border-radius: 3px; }}
QRadioButton::indicator {{ border-radius: 7px; }}
QCheckBox::indicator:checked, QRadioButton::indicator:checked {{ background: {theme.ACCENT}; border-color: {theme.ACCENT}; }}
QCheckBox::indicator:checked {{ image: url({_CHECK}); }}
QCheckBox:disabled, QRadioButton:disabled, QLabel:disabled {{ color: {theme.DISABLED}; }}
"""
