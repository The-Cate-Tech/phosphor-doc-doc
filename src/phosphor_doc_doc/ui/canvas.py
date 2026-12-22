# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""The page canvas: a Qt widget that shows and edits a document the engine holds.

The engine renders the document as square tiles of pixels and reports what changed; this
widget keeps those tiles, paints the ones in view, and passes keys and mouse input back.
The cursor and selection are drawn here, on top, from positions the engine sends.

This is the part LibreOffice's own toolkit does not provide for Qt, and the reason the
interface can look like Phosphor while the engine underneath stays LibreOffice.
"""

from __future__ import annotations

import json
from collections import OrderedDict

import numpy as np

from PySide6.QtCore import QPoint, QRect, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QContextMenuEvent, QGuiApplication, QImage, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QAbstractScrollArea, QMenu

from ..engine import lok
from . import theme

TILE = 256          # logical pixels per tile side
CACHE_TILES = 160   # about 40 MB at 1x
MARGIN = 28         # dark space around the pages, logical pixels

SHIFT, CTRL, ALT = 4096, 8192, 16384

# Qt key -> the engine's key code (com.sun.star.awt.Key)
_KEYS = {
    Qt.Key_Down: 1024, Qt.Key_Up: 1025, Qt.Key_Left: 1026, Qt.Key_Right: 1027,
    Qt.Key_Home: 1028, Qt.Key_End: 1029, Qt.Key_PageUp: 1030, Qt.Key_PageDown: 1031,
    Qt.Key_Return: 1280, Qt.Key_Enter: 1280, Qt.Key_Escape: 1281, Qt.Key_Tab: 1282,
    Qt.Key_Backtab: 1282, Qt.Key_Backspace: 1283, Qt.Key_Space: 1284,
    Qt.Key_Insert: 1285, Qt.Key_Delete: 1286,
}


def _flip_lightness(buf: bytearray) -> None:
    """Flip light and dark in place while keeping each colour's hue.

    out = c + 255 - max(r, g, b) - min(r, g, b). White becomes black, black becomes white,
    a red stays red. A plain colour inversion would turn that red into cyan.
    """
    px = np.frombuffer(buf, dtype=np.uint8).reshape(-1, 4)
    rgb = px[:, :3].astype(np.int16)
    shift = 255 - rgb.max(axis=1, keepdims=True) - rgb.min(axis=1, keepdims=True)
    px[:, :3] = np.clip(rgb + shift, 0, 255).astype(np.uint8)


def _ints(payload: str) -> list[int]:
    out = []
    for part in payload.replace(";", ",").split(","):
        part = part.strip()
        if part.lstrip("-").isdigit():
            out.append(int(part))
    return out


def _spelling(payload: str) -> tuple[list[tuple[str, str]], list[tuple[str, str]]]:
    """(suggestions, other spelling actions) from the engine's right-click menu.

    Each is (text, command). The engine's full menu is long and mostly opens LibreOffice
    dialogs, which Doc-Docs does not show, so only the spelling entries are taken from it.
    """
    try:
        items = json.loads(payload).get("menu", [])
    except (ValueError, AttributeError):
        return [], []
    suggestions, actions = [], []
    for item in items:
        command = item.get("command", "")
        text = item.get("text", "").replace("~", "")
        if command.startswith(".uno:SpellCheckApplySuggestion"):
            suggestions.append((text, command))
        elif command.startswith((".uno:SpellCheckIgnoreAll", ".uno:AddToWordbook")):
            actions.append((text, command))
    return suggestions[:6], actions


class Canvas(QAbstractScrollArea):
    state_changed = Signal(str, str)   # ".uno:Bold", "true"
    modified = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.doc: lok.Document | None = None
        self.zoom = 1.0
        self.page_mode = theme.DEFAULT_PAGE_MODE
        self._tiles: OrderedDict[tuple[int, int], QImage] = OrderedDict()
        self._pages: list[tuple[int, int, int, int]] = []
        self._cursor: tuple[int, int, int, int] | None = None
        self._cursor_on = True
        self._selection: list[tuple[int, int, int, int]] = []
        self._dragging = False
        self._menu_at: QPoint | None = None    # a right-click waiting for the engine's answer
        self._menu_wait = QTimer(self, interval=300, singleShot=True, timeout=self._show_menu)
        self._set_scale()
        self.setFocusPolicy(Qt.StrongFocus)
        self.setAttribute(Qt.WA_InputMethodEnabled, True)
        self.viewport().setMouseTracking(False)
        self.viewport().setCursor(Qt.IBeamCursor)
        self._pump = QTimer(self, interval=15, timeout=self._drain)
        self._blink = QTimer(self, interval=530, timeout=self._toggle_cursor)

    # ---- document -------------------------------------------------------------------

    def set_document(self, doc: lok.Document | None) -> None:
        self.doc = doc
        self._tiles.clear()
        self._cursor = None
        self._menu_at = None
        self._menu_wait.stop()
        self._selection = []
        self._pages = doc.page_rects() if doc else []
        self._layout()
        if doc:
            self._pump.start()
            self._blink.start()
        else:
            self._pump.stop()
            self._blink.stop()
        self.viewport().update()

    def set_zoom(self, zoom: float) -> None:
        zoom = max(0.3, min(4.0, zoom))
        if abs(zoom - self.zoom) < 1e-3:
            return
        centre = (self.verticalScrollBar().value() + self.viewport().height() / 2) / self.scale
        self.zoom = zoom
        self._set_scale()
        self._tiles.clear()
        self._layout()
        self.verticalScrollBar().setValue(int(centre * self.scale - self.viewport().height() / 2))
        self.viewport().update()

    def set_page_mode(self, mode: str) -> None:
        self.page_mode = mode
        self._tiles.clear()
        self.viewport().update()

    def _set_scale(self) -> None:
        # Whole twips per tile, so neighbouring tiles meet without a seam.
        self._tile_twips = max(1, round(TILE * 1440 / (96 * self.zoom)))
        self.scale = TILE / self._tile_twips     # logical pixels per twip

    def _layout(self) -> None:
        if not self.doc:
            return
        w, h = self.doc.size()
        vw, vh = self.viewport().width(), self.viewport().height()
        full_w, full_h = int(w * self.scale) + 2 * MARGIN, int(h * self.scale) + 2 * MARGIN
        self.horizontalScrollBar().setRange(0, max(0, full_w - vw))
        self.horizontalScrollBar().setPageStep(vw)
        self.verticalScrollBar().setRange(0, max(0, full_h - vh))
        self.verticalScrollBar().setPageStep(vh)
        self.verticalScrollBar().setSingleStep(40)
        self._full_w = full_w

    def _origin(self) -> QPoint:
        """Viewport position of the document's top-left corner."""
        vw = self.viewport().width()
        x = MARGIN + max(0, (vw - self._full_w) // 2) - self.horizontalScrollBar().value()
        return QPoint(x, MARGIN - self.verticalScrollBar().value())

    def _to_twips(self, pos: QPoint) -> tuple[int, int]:
        o = self._origin()
        return int((pos.x() - o.x()) / self.scale), int((pos.y() - o.y()) / self.scale)

    def _to_view(self, r: tuple[int, int, int, int]) -> QRectF:
        o = self._origin()
        return QRectF(o.x() + r[0] * self.scale, o.y() + r[1] * self.scale, r[2] * self.scale, r[3] * self.scale)

    # ---- engine events --------------------------------------------------------------

    def _drain(self) -> None:
        if not self.doc:
            return
        dirty = False
        menu = None
        for kind, payload in self.doc.events():
            if kind == lok.INVALIDATE_TILES:
                nums = _ints(payload)
                if len(nums) >= 4:
                    self._drop_tiles(nums[0], nums[1], nums[2], nums[3])
                else:
                    self._tiles.clear()
                dirty = True
                self.modified.emit()
            elif kind == lok.INVALIDATE_VISIBLE_CURSOR:
                nums = _ints(payload)
                if len(nums) >= 4:
                    self._cursor = tuple(nums[:4])
                    self._cursor_on = True
                    self._blink.start()
                    self._keep_visible(self._cursor)
                    dirty = True
            elif kind == lok.TEXT_SELECTION:
                nums = _ints(payload)
                self._selection = [tuple(nums[i:i + 4]) for i in range(0, len(nums) - 3, 4)]
                dirty = True
            elif kind == lok.DOCUMENT_SIZE_CHANGED:
                self._pages = self.doc.page_rects()
                self._layout()
                dirty = True
            elif kind == lok.CONTEXT_MENU:
                menu = payload
            elif kind == lok.STATE_CHANGED:
                name, sep, value = payload.partition("=")
                if sep:
                    self.state_changed.emit(name, value)
        if dirty:
            self.viewport().update()
        if menu is not None and self._menu_at is not None:
            self._show_menu(menu)

    def _drop_tiles(self, x: int, y: int, w: int, h: int) -> None:
        t = self._tile_twips
        for key in [k for k in self._tiles if k[0] * t < x + w and (k[0] + 1) * t > x and k[1] * t < y + h and (k[1] + 1) * t > y]:
            del self._tiles[key]

    def _keep_visible(self, r: tuple[int, int, int, int]) -> None:
        view = self._to_view(r)
        vh = self.viewport().height()
        bar = self.verticalScrollBar()
        if view.top() < 20:
            bar.setValue(bar.value() + int(view.top()) - 60)
        elif view.bottom() > vh - 20:
            bar.setValue(bar.value() + int(view.bottom()) - vh + 60)

    def _toggle_cursor(self) -> None:
        self._cursor_on = not self._cursor_on
        if self._cursor:
            self.viewport().update(self._to_view(self._cursor).toAlignedRect().adjusted(-3, -3, 3, 3))

    # ---- painting -------------------------------------------------------------------

    def _tile(self, i: int, j: int) -> QImage:
        key = (i, j)
        img = self._tiles.get(key)
        if img is not None:
            self._tiles.move_to_end(key)
            return img
        dpr = self.devicePixelRatioF()
        px = round(TILE * dpr)
        t = self._tile_twips
        buf = self.doc.paint(px, px, i * t, j * t, t, t)
        if theme.PAGE_MODES[self.page_mode]["invert"]:
            _flip_lightness(buf)
        img = QImage(buf, px, px, px * 4, QImage.Format_ARGB32_Premultiplied).copy()
        if not self.doc.bgra:
            img = img.rgbSwapped()
        img.setDevicePixelRatio(dpr)
        self._tiles[key] = img
        while len(self._tiles) > CACHE_TILES:
            self._tiles.popitem(last=False)
        return img

    def paintEvent(self, event) -> None:
        p = QPainter(self.viewport())
        p.fillRect(event.rect(), QColor(theme.VIEW_BG))
        if not self.doc:
            return
        mode = theme.PAGE_MODES[self.page_mode]
        o = self._origin()
        pages = [self._to_view(r) for r in self._pages] or [self._to_view((0, 0, *self.doc.size()))]
        clip = QPainterPath()
        for r in pages:
            if r.intersects(QRectF(event.rect())):
                clip.addRect(r)
        if clip.isEmpty():
            return
        p.save()
        p.setClipPath(clip)
        area = event.rect()
        i0, i1 = max(0, (area.left() - o.x()) // TILE), (area.right() - o.x()) // TILE
        j0, j1 = max(0, (area.top() - o.y()) // TILE), (area.bottom() - o.y()) // TILE
        for j in range(j0, j1 + 1):
            for i in range(i0, i1 + 1):
                p.drawImage(QPoint(o.x() + i * TILE, o.y() + j * TILE), self._tile(i, j))
        if mode["tint"]:
            p.setCompositionMode(QPainter.CompositionMode_Multiply)
            p.fillRect(area, QColor(mode["tint"]))
        if mode["paper"]:
            p.setCompositionMode(QPainter.CompositionMode_Lighten)
            p.fillRect(area, QColor(mode["paper"]))
        p.setCompositionMode(QPainter.CompositionMode_SourceOver)
        if self._selection:
            fill = QColor(theme.ACCENT)
            fill.setAlpha(80)
            for r in self._selection:
                p.fillRect(self._to_view(r), fill)
        if self._cursor and self._cursor_on and self.hasFocus():
            c = self._to_view(self._cursor)
            p.fillRect(QRectF(c.x(), c.y(), max(1.5, c.width()), c.height()), QColor(mode["ink"]))
        p.restore()
        p.setPen(QPen(QColor(theme.PAGE_EDGE), 1))
        for r in pages:
            p.drawRect(r.adjusted(-0.5, -0.5, 0.5, 0.5))

    def resizeEvent(self, event) -> None:
        self._layout()
        super().resizeEvent(event)

    def scrollContentsBy(self, dx: int, dy: int) -> None:
        self.viewport().update()

    # ---- input ----------------------------------------------------------------------

    @staticmethod
    def _mods(event) -> int:
        m, out = event.modifiers(), 0
        if m & Qt.ShiftModifier:
            out |= SHIFT
        if m & Qt.ControlModifier:
            out |= CTRL
        if m & Qt.AltModifier:
            out |= ALT
        return out

    def keyPressEvent(self, event) -> None:
        if not self.doc:
            return
        key, mods, text = event.key(), self._mods(event), event.text()
        if mods & CTRL and not mods & ALT:
            if key == Qt.Key_C:
                return self.copy()
            if key == Qt.Key_X:
                return self.cut()
            if key == Qt.Key_V:
                return self.paste_plain() if mods & SHIFT else self.paste()
            if key == Qt.Key_Insert:
                return self.copy()
        if mods == SHIFT and key == Qt.Key_Insert:
            return self.paste()
        if mods == SHIFT and key == Qt.Key_Delete:
            return self.cut()
        code = _KEYS.get(key, 0)
        if not code:
            if Qt.Key_A <= key <= Qt.Key_Z:
                code = 512 + key - Qt.Key_A
            elif Qt.Key_0 <= key <= Qt.Key_9:
                code = 256 + key - Qt.Key_0
            elif Qt.Key_F1 <= key <= Qt.Key_F12:
                code = 768 + key - Qt.Key_F1
        char = ord(text[0]) if text and text.isprintable() and not mods & CTRL else 0
        if key in (Qt.Key_Return, Qt.Key_Enter):
            char = 13
        elif key in (Qt.Key_Tab, Qt.Key_Backtab):
            char = 9
        if not code and not char:
            return super().keyPressEvent(event)
        self.doc.key(char, code | mods)

    def inputMethodEvent(self, event) -> None:
        if self.doc and event.commitString():
            self.doc.type_text(event.commitString())

    def mousePressEvent(self, event) -> None:
        if not self.doc:
            return
        self.setFocus()
        x, y = self._to_twips(event.position().toPoint())
        button = 1 if event.button() == Qt.LeftButton else 4 if event.button() == Qt.RightButton else 2
        self.doc.mouse(lok.MOUSE_DOWN, x, y, 1, button, self._mods(event))
        self._dragging = event.button() == Qt.LeftButton

    def mouseDoubleClickEvent(self, event) -> None:
        if not self.doc:
            return
        x, y = self._to_twips(event.position().toPoint())
        self.doc.mouse(lok.MOUSE_DOWN, x, y, 2, 1, self._mods(event))
        self.doc.mouse(lok.MOUSE_UP, x, y, 2, 1, self._mods(event))

    def mouseMoveEvent(self, event) -> None:
        if self.doc and self._dragging:
            x, y = self._to_twips(event.position().toPoint())
            self.doc.mouse(lok.MOUSE_MOVE, x, y, 1, 1, self._mods(event))

    def mouseReleaseEvent(self, event) -> None:
        if not self.doc:
            return
        x, y = self._to_twips(event.position().toPoint())
        button = 1 if event.button() == Qt.LeftButton else 4 if event.button() == Qt.RightButton else 2
        self.doc.mouse(lok.MOUSE_UP, x, y, 1, button, self._mods(event))
        self._dragging = False
        if event.button() == Qt.RightButton:
            # The engine answers with what is under the pointer (a misspelling, say). If it
            # says nothing, as it does off the page, the plain menu still opens.
            self._menu_at = event.position().toPoint()
            self._menu_wait.start()

    def wheelEvent(self, event) -> None:
        if event.modifiers() & Qt.ControlModifier:
            self.set_zoom(self.zoom * (1.1 if event.angleDelta().y() > 0 else 1 / 1.1))
            self.zoom_changed()
        else:
            super().wheelEvent(event)

    def zoom_changed(self) -> None:   # replaced by the window
        pass

    def focusInEvent(self, event) -> None:
        self.viewport().update()
        super().focusInEvent(event)

    def focusOutEvent(self, event) -> None:
        self.viewport().update()
        super().focusOutEvent(event)

    # ---- right-click menu -----------------------------------------------------------

    def contextMenuEvent(self, event) -> None:
        # Right-clicks are handled in mouseReleaseEvent; this is the Menu key and Shift+F10.
        if self.doc and event.reason() == QContextMenuEvent.Keyboard:
            r = self._to_view(self._cursor) if self._cursor else QRectF(MARGIN, MARGIN, 1, 1)
            self._menu_at = r.bottomLeft().toPoint()
            self._show_menu()
        event.accept()

    def _show_menu(self, payload: str = "") -> None:
        at, self._menu_at = self._menu_at, None
        self._menu_wait.stop()
        if at is None or not self.doc:
            return
        menu = self.build_menu(payload)
        menu.setAttribute(Qt.WA_DeleteOnClose)
        menu.popup(self.viewport().mapToGlobal(at))

    def build_menu(self, payload: str = "") -> QMenu:
        menu = QMenu(self)
        suggestions, actions = _spelling(payload)

        def spelling(entries, bold):
            for text, command in entries:
                a = menu.addAction(text.replace("&", "&&"))
                if bold:
                    f = a.font()
                    f.setBold(True)
                    a.setFont(f)
                a.triggered.connect(lambda _=False, c=command: self.doc and self.doc.command(c))

        if suggestions or actions:
            spelling(suggestions, True)
            if not suggestions:
                menu.addAction("No suggestions").setEnabled(False)
            menu.addSeparator()
            spelling(actions, False)
            menu.addSeparator()
        selected = bool(self._selection)
        can_paste = bool(QGuiApplication.clipboard().text())
        for text, slot, enabled in (
            ("Cut\tCtrl+X", self.cut, selected),
            ("Copy\tCtrl+C", self.copy, selected),
            ("Paste\tCtrl+V", self.paste, can_paste),
            ("Paste Without Formatting\tCtrl+Shift+V", self.paste_plain, can_paste),
            ("Delete", self.delete_selection, selected),
            (None, None, None),
            ("Select All\tCtrl+A", self.select_all, True),
        ):
            if text is None:
                menu.addSeparator()
                continue
            a = menu.addAction(text)
            a.setEnabled(enabled)
            a.triggered.connect(lambda _=False, s=slot: s())
        return menu

    # ---- clipboard ------------------------------------------------------------------

    # The engine keeps its own rich clipboard; the desktop's gets the plain text. Pasting
    # what was just copied here therefore keeps its formatting, and anything copied in
    # another program arrives as plain text. (Rich paste from other programs: ROADMAP.)

    _copied = None

    def copy(self) -> None:
        text = self.doc.selection() if self.doc else ""
        if text:
            self.doc.command(".uno:Copy")
            QGuiApplication.clipboard().setText(text)
            self._copied = text

    def cut(self) -> None:
        if self.doc and self.doc.selection():
            self.copy()
            self.delete_selection()

    def delete_selection(self) -> None:
        if self.doc and self.doc.selection():
            self.doc.key(0, 1286)

    def select_all(self) -> None:
        if self.doc:
            self.doc.command(".uno:SelectAll")

    def paste_plain(self) -> None:
        text = QGuiApplication.clipboard().text()
        if self.doc and text:
            self.doc.paste(text)

    def paste(self) -> None:
        text = QGuiApplication.clipboard().text()
        if not self.doc or not text:
            return
        if text == self._copied:
            self.doc.command(".uno:Paste")
        else:
            self.doc.paste(text)
