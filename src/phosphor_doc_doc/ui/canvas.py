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

from PySide6.QtCore import QBuffer, QMimeData, QPoint, QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QContextMenuEvent, QGuiApplication, QImage, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QAbstractScrollArea, QMenu

from .. import pasting
from ..engine import lok
from . import theme

TILE = 256          # logical pixels per tile side
CACHE_TILES = 160   # about 40 MB at 1x
MARGIN = 28         # dark space around the pages, logical pixels
GAP = 18            # between pages shown side by side
HANDLE = 8          # the squares on a selected picture
MARKER = "application/x-phosphor-doc-docs"   # on the clipboard: this text came from here

SHIFT, CTRL, ALT = 4096, 8192, 16384

# Qt key -> the engine's key code (com.sun.star.awt.Key)
_KEYS = {
    Qt.Key_Down: 1024, Qt.Key_Up: 1025, Qt.Key_Left: 1026, Qt.Key_Right: 1027,
    Qt.Key_Home: 1028, Qt.Key_End: 1029, Qt.Key_PageUp: 1030, Qt.Key_PageDown: 1031,
    Qt.Key_Return: 1280, Qt.Key_Enter: 1280, Qt.Key_Escape: 1281, Qt.Key_Tab: 1282,
    Qt.Key_Backtab: 1282, Qt.Key_Backspace: 1283, Qt.Key_Space: 1284,
    Qt.Key_Insert: 1285, Qt.Key_Delete: 1286,
}


# Keys that move, select or delete: these go to the engine with any of Shift, Ctrl and Alt held
# (Ctrl+Left by word, Ctrl+Shift+End to the end, Ctrl+Backspace a word back, Alt+arrows in tables).
_MOVING = {Qt.Key_Down, Qt.Key_Up, Qt.Key_Left, Qt.Key_Right, Qt.Key_Home, Qt.Key_End, Qt.Key_PageUp, Qt.Key_PageDown,
           Qt.Key_Return, Qt.Key_Enter, Qt.Key_Tab, Qt.Key_Backtab, Qt.Key_Backspace, Qt.Key_Delete, Qt.Key_Space}
# Nothing else held with Ctrl or Alt reaches the engine. It has a shortcut of its own on nearly
# every key, made for LibreOffice's interface, and several of them end Phosphor Docs on the spot:
# Ctrl+W and Ctrl+F4 close the document under it, Ctrl+Shift+O and Ctrl+Shift+M switch to views
# that don't exist here (measured, DECISIONS D50). Phosphor Docs' own shortcuts are the window's menu
# entries, which get the key before the page does.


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
    dialogs, which Phosphor Docs does not show, so only the spelling entries are taken from it.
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
    dialog_message = Signal(str)       # a dialog the engine described (ui/dialogs.py)
    engine_event = Signal(int, str)    # search results, tables, context and the rest
    picture_opened = Signal()          # a picture was double-clicked
    files_dropped = Signal(list)       # files dragged onto the page from the file manager
    menu_extra = None                  # set by the window: more entries for the right-click menu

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
        self._graphic: tuple[int, int, int, int] | None = None     # the selected picture
        self._grab: dict | None = None         # a picture being moved or resized
        self._table: dict | None = None        # where the current table's borders are
        self._border: dict | None = None       # a border being dragged
        self.columns = 1                       # pages side by side
        self.fit: str | None = None            # "width", "page" or "many": follow the window's size
        self._places: list[tuple[tuple[int, int, int, int], QPoint]] = []
        self._full_w = 0
        self._dragging = False
        self._menu_at: QPoint | None = None    # a right-click waiting for the engine's answer
        self._menu_wait = QTimer(self, interval=300, singleShot=True, timeout=self._show_menu)
        self._set_scale()
        self.setFocusPolicy(Qt.StrongFocus)
        self.setAttribute(Qt.WA_InputMethodEnabled, True)
        self.setAcceptDrops(True)
        self._composing = False                # an input method is putting text together
        self.viewport().setMouseTracking(True)     # the pointer changes over table borders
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
        self._graphic = self._grab = self._table = self._border = None
        self._composing = False
        self._pages = doc.page_rects() if doc else []
        self._layout()
        if doc:
            self._pump.start()
            self._blink.start()
        else:
            self._pump.stop()
            self._blink.stop()
        self.viewport().update()

    def set_zoom(self, zoom: float, fit: str | None = None) -> None:
        self.fit = fit
        zoom = max(0.1, min(4.0, zoom))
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

    def fit_to(self, how: str) -> None:
        """Page width, one whole page, or several pages at once."""
        if not self._places:
            return
        self.columns = 1
        page = self._pages[0] if self._pages else (0, 0, *self.doc.size())
        w, h = page[2] * 96 / 1440, page[3] * 96 / 1440
        room = self.viewport().width() - 2 * MARGIN
        zoom = room / w
        if how != "width":
            zoom = min(zoom, (self.viewport().height() - 2 * MARGIN) / h)
        if how == "many":
            zoom = max(0.18, min(zoom, 0.45))
            self.columns = max(1, int((room + GAP) // (w * zoom + GAP)))
        self._tiles.clear()
        self.set_zoom(zoom, how)
        self._layout()
        if self._cursor:
            self._keep_visible(self._cursor)
        self.viewport().update()

    def _layout(self) -> None:
        """Where each page sits, in logical pixels from the top-left of everything."""
        if not self.doc:
            self._places = []
            return
        w, h = self.doc.size()
        pages = self._pages or [(0, 0, w, h)]
        self._places = []
        if self.columns == 1:
            self._places = [(r, QPoint(MARGIN + round(r[0] * self.scale), MARGIN + round(r[1] * self.scale))) for r in pages]
        else:
            y = MARGIN
            for i in range(0, len(pages), self.columns):
                x = MARGIN
                for r in pages[i:i + self.columns]:
                    self._places.append((r, QPoint(x, y)))
                    x += round(r[2] * self.scale) + GAP
                y += round(max(r[3] for r in pages[i:i + self.columns]) * self.scale) + GAP
        full_w = max(at.x() + int(r[2] * self.scale) for r, at in self._places) + MARGIN
        full_h = max(at.y() + int(r[3] * self.scale) for r, at in self._places) + MARGIN
        vw, vh = self.viewport().width(), self.viewport().height()
        self._full_w = full_w
        self.horizontalScrollBar().setRange(0, max(0, full_w - vw))
        self.horizontalScrollBar().setPageStep(vw)
        self.verticalScrollBar().setRange(0, max(0, full_h - vh))
        self.verticalScrollBar().setPageStep(vh)
        self.verticalScrollBar().setSingleStep(40)

    def _shift(self) -> QPoint:
        x = max(0, (self.viewport().width() - self._full_w) // 2) - self.horizontalScrollBar().value()
        return QPoint(x, -self.verticalScrollBar().value())

    def _origin(self, place: int = 0) -> QPoint:
        """Viewport position the document's own (0, 0) would have, going by one page's place."""
        if not self._places:
            return QPoint(MARGIN, MARGIN)
        r, at = self._places[place]
        return at + self._shift() - QPoint(round(r[0] * self.scale), round(r[1] * self.scale))

    def _page_view(self, place: int) -> QRectF:
        r, at = self._places[place]
        return QRectF(QPointF(at + self._shift()), QRectF(0, 0, r[2] * self.scale, r[3] * self.scale).size())

    def _to_twips(self, pos: QPoint) -> tuple[int, int]:
        def distance(i):
            v = self._page_view(i)
            dx = max(v.left() - pos.x(), 0, pos.x() - v.right())
            dy = max(v.top() - pos.y(), 0, pos.y() - v.bottom())
            return dx + dy
        o = self._origin(min(range(len(self._places)), key=distance) if self._places else 0)
        return int((pos.x() - o.x()) / self.scale), int((pos.y() - o.y()) / self.scale)

    def _to_view(self, r: tuple[int, int, int, int]) -> QRectF:
        middle, place = r[1] + r[3] / 2, 0
        if self.columns > 1:
            for i, (page, _) in enumerate(self._places):
                if page[1] <= middle:
                    place = i
        o = self._origin(place)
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
            elif kind == lok.GRAPHIC_SELECTION:
                nums = _ints(payload.partition("{")[0])
                self._graphic = tuple(nums[:4]) if len(nums) >= 4 else None
                self._grab = None
                dirty = True
                self.engine_event.emit(kind, payload)
            elif kind == lok.TABLE_SELECTED:
                try:
                    self._table = json.loads(payload) if payload.strip().startswith("{") else None
                    if not (self._table and self._table.get("columns")):
                        self._table = None
                except ValueError:
                    self._table = None
            elif kind == lok.DOCUMENT_SIZE_CHANGED:
                self._pages = self.doc.page_rects()
                self._layout()
                dirty = True
            elif kind == lok.JSDIALOG:
                self.dialog_message.emit(payload)
            elif kind == lok.CONTEXT_MENU:
                menu = payload
            elif kind == lok.STATE_CHANGED:
                name, sep, value = payload.partition("=")
                if sep:
                    self.state_changed.emit(name, value)
            else:
                self.engine_event.emit(kind, payload)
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
        views = [self._page_view(i) for i in range(len(self._places))]
        near = [i for i, v in enumerate(views) if v.intersects(QRectF(event.rect()))]
        if not near:
            return
        clip = QPainterPath()
        for i in near:
            clip.addRect(views[i])
        p.save()
        p.setClipPath(clip)
        for i in near:
            o, area = self._origin(i), views[i].toAlignedRect() & event.rect()
            if self.columns > 1:
                p.save()
                p.setClipRect(views[i])
            for j in range(max(0, (area.top() - o.y()) // TILE), (area.bottom() - o.y()) // TILE + 1):
                for k in range(max(0, (area.left() - o.x()) // TILE), (area.right() - o.x()) // TILE + 1):
                    p.drawImage(QPoint(o.x() + k * TILE, o.y() + j * TILE), self._tile(k, j))
            if self.columns > 1:
                p.restore()
        area = event.rect()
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
        for i in near:
            p.drawRect(views[i].adjusted(-0.5, -0.5, 0.5, 0.5))
        if self._border:
            b = self._border
            p.setPen(QPen(QColor(theme.ACCENT), 1.5))
            if b["upright"]:
                p.drawLine(QPointF(b["now"], b["box"].top()), QPointF(b["now"], b["box"].bottom()))
            else:
                p.drawLine(QPointF(b["box"].left(), b["now"]), QPointF(b["box"].right(), b["now"]))
        if self._graphic:
            box = self._grab["now"] if self._grab else self._to_view(self._graphic)
            p.setPen(QPen(QColor(theme.ACCENT), 1.4))
            p.drawRect(box)
            p.setBrush(QColor(theme.ACCENT))
            for h in self._handles(box):
                p.drawRect(h)

    def _handles(self, box: QRectF) -> list[QRectF]:
        xs, ys = (box.left(), box.center().x(), box.right()), (box.top(), box.center().y(), box.bottom())
        points = [(xs[i], ys[j]) for j in range(3) for i in range(3) if (i, j) != (1, 1)]
        return [QRectF(x - HANDLE / 2, y - HANDLE / 2, HANDLE, HANDLE) for x, y in points]

    def resizeEvent(self, event) -> None:
        self._layout()
        if self.fit:
            self.fit_to(self.fit)
            self.zoom_changed()
        super().resizeEvent(event)

    def scrollContentsBy(self, dx: int, dy: int) -> None:
        self.viewport().update()

    # ---- table borders --------------------------------------------------------------

    def _border_at(self, pos: QPointF) -> dict | None:
        """The column or row border under the pointer, as the engine wants it named."""
        if not self._table:
            return None
        cols, rows = self._table["columns"], self._table.get("rows") or {}
        x0, y0 = cols.get("tableOffset", 0), rows.get("tableOffset", 0)
        box = self._to_view((x0 + cols["left"], y0 + rows.get("left", 0), cols["right"] - cols["left"], rows.get("right", 0) - rows.get("left", 0)))
        if not box.adjusted(-4, -4, 4, 4).contains(pos):
            return None
        for i, e in enumerate(cols.get("entries", [])):
            if not e.get("hidden") and abs(box.left() + (e["position"] - cols["left"]) * self.scale - pos.x()) <= 3:
                return {"kind": "column-middle", "index": i, "upright": True, "box": box, "from": pos.x(), "now": pos.x()}
        if abs(box.right() - pos.x()) <= 3:
            return {"kind": "column-right", "index": 0, "upright": True, "box": box, "from": pos.x(), "now": pos.x()}
        for i, e in enumerate(rows.get("entries", [])):
            if not e.get("hidden") and abs(box.top() + (e["position"] - rows.get("left", 0)) * self.scale - pos.y()) <= 2:
                return {"kind": "row-middle", "index": i, "upright": False, "box": box, "from": pos.y(), "now": pos.y()}
        return None

    def _drop_border(self) -> None:
        b, self._border = self._border, None
        offset = round((b["now"] - b["from"]) / self.scale)
        if abs(offset) > 20:
            self.doc.command(".uno:TableChangeCurrentBorderPosition", json.dumps({
                "BorderType": {"type": "string", "value": b["kind"]},
                "Index": {"type": "uint16", "value": str(b["index"])},
                "Offset": {"type": "int32", "value": str(offset)}}))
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
            if key in (Qt.Key_PageUp, Qt.Key_PageDown):
                return self.doc.command(".uno:GoToStartOfNextPage" if key == Qt.Key_PageDown else ".uno:GoToStartOfPrevPage")
        if mods == SHIFT and key == Qt.Key_Insert:
            return self.paste()
        if mods == SHIFT and key == Qt.Key_Delete:
            return self.cut()
        held = mods & (CTRL | ALT)
        if key == Qt.Key_Escape and not held:
            code = _KEYS[key]
        elif key in _MOVING:
            code = _KEYS[key]
        elif held:
            # A shortcut. The window's own (Ctrl+B, Ctrl+S...) never get here, and the engine's
            # are not wanted.
            return event.ignore()
        elif Qt.Key_A <= key <= Qt.Key_Z:
            code = 512 + key - Qt.Key_A
        elif Qt.Key_0 <= key <= Qt.Key_9:
            code = 256 + key - Qt.Key_0
        else:
            code = 0            # F keys and Insert too: the engine's meanings for them fit LibreOffice, not this window
        char = ord(text[0]) if text and text.isprintable() and not mods & CTRL else 0
        if key in (Qt.Key_Return, Qt.Key_Enter):
            char = 13
        elif key in (Qt.Key_Tab, Qt.Key_Backtab):
            char = 9
        if not code and not char:
            return super().keyPressEvent(event)
        if char > 0xFFFF or len(text) > 1:
            return self.doc.commit(text)        # one key event holds one 16-bit unit; an emoji is two
        self.doc.key(char, code | mods)

    # Input methods: the emoji picker, a compose key, Chinese, Japanese and Korean typing. The
    # text being put together shows in the document, underlined by the engine, until it is final.

    def inputMethodEvent(self, event) -> None:
        if not self.doc:
            return
        commit, draft = event.commitString(), event.preeditString()
        if commit:
            self.doc.commit(commit)
            self._composing = False
        elif self._composing and not draft:
            self.doc.compose("")
            self.doc.commit()
            self._composing = False
        if draft:
            self.doc.compose(draft)
            self._composing = True
        event.accept()

    def inputMethodQuery(self, query):
        # Where the cursor is, so the input method's own window (candidates, the emoji picker)
        # opens next to the text instead of in a corner of the screen.
        if query == Qt.ImCursorRectangle and self._cursor:
            return self._to_view(self._cursor).toAlignedRect()
        if query == Qt.ImEnabled:
            return bool(self.doc)
        return super().inputMethodQuery(query)

    # Files dragged in from the file manager open; anything else dragged here is left alone.

    @staticmethod
    def _dropped_files(event) -> list[str]:
        data = event.mimeData()
        return [u.toLocalFile() for u in data.urls() if u.isLocalFile()] if data and data.hasUrls() else []

    def dragEnterEvent(self, event) -> None:
        event.acceptProposedAction() if self._dropped_files(event) else event.ignore()

    def dragMoveEvent(self, event) -> None:
        event.acceptProposedAction() if self._dropped_files(event) else event.ignore()

    def dropEvent(self, event) -> None:
        files = self._dropped_files(event)
        if files:
            event.acceptProposedAction()
            self.files_dropped.emit(files)

    def mousePressEvent(self, event) -> None:
        if not self.doc:
            return
        self.setFocus()
        if self._graphic and event.button() == Qt.LeftButton and self._grab_picture(event.position()):
            return
        if event.button() == Qt.LeftButton:
            self._border = self._border_at(event.position())
            if self._border:
                return
        x, y = self._to_twips(event.position().toPoint())
        button = 1 if event.button() == Qt.LeftButton else 4 if event.button() == Qt.RightButton else 2
        self.doc.mouse(lok.MOUSE_DOWN, x, y, 1, button, self._mods(event))
        self._dragging = event.button() == Qt.LeftButton

    def mouseDoubleClickEvent(self, event) -> None:
        if not self.doc:
            return
        if self._graphic and self._to_view(self._graphic).contains(event.position()):
            self._grab = None
            self.picture_opened.emit()
            return
        x, y = self._to_twips(event.position().toPoint())
        self.doc.mouse(lok.MOUSE_DOWN, x, y, 2, 1, self._mods(event))
        self.doc.mouse(lok.MOUSE_UP, x, y, 2, 1, self._mods(event))

    def _grab_picture(self, at: QPointF) -> bool:
        box = self._to_view(self._graphic)
        reach = 4
        for i, h in enumerate(self._handles(box)):
            if h.adjusted(-reach, -reach, reach, reach).contains(at):
                self._grab = {"handle": i, "from": h.center(), "press": at, "box": box, "now": QRectF(box), "to": h.center()}
                return True
        if box.contains(at):
            self._grab = {"handle": None, "from": at, "press": at, "box": box, "now": QRectF(box), "to": at}
            return True
        return False

    def _drag_picture(self, at: QPointF, free: bool) -> None:
        g, box = self._grab, self._grab["box"]
        d = at - g["press"]
        if g["handle"] is None:
            g["now"], g["to"] = box.translated(d), g["from"] + d
            return
        i = g["handle"] if g["handle"] < 4 else g["handle"] + 1    # 3 x 3 without the middle
        col, row = i % 3 - 1, i // 3 - 1
        w, h = max(8.0, box.width() + col * d.x()), max(8.0, box.height() + row * d.y())
        if col and row and not free:            # a corner keeps the picture's shape; Shift frees it
            k = max(w / box.width(), h / box.height())
            w, h = box.width() * k, box.height() * k
        now = QRectF(box.left() if col >= 0 else box.right() - w, box.top() if row >= 0 else box.bottom() - h, w, h)
        g["now"] = now
        g["to"] = QPointF((now.left(), now.center().x(), now.right())[col + 1], (now.top(), now.center().y(), now.bottom())[row + 1])

    def mouseMoveEvent(self, event) -> None:
        if self._grab:
            self._drag_picture(event.position(), bool(event.modifiers() & Qt.ShiftModifier))
            self.viewport().update()
            return
        if self._border:
            self._border["now"] = event.position().x() if self._border["upright"] else event.position().y()
            self.viewport().update()
            return
        if not event.buttons():
            over = self._border_at(event.position()) if self.doc else None
            self.viewport().setCursor(Qt.IBeamCursor if not over else Qt.SplitHCursor if over["upright"] else Qt.SplitVCursor)
            return
        if self.doc and self._dragging:
            x, y = self._to_twips(event.position().toPoint())
            self.doc.mouse(lok.MOUSE_MOVE, x, y, 1, 1, self._mods(event))

    def mouseReleaseEvent(self, event) -> None:
        if not self.doc:
            return
        if self._grab:
            g, self._grab = self._grab, None
            if (g["to"] - g["from"]).manhattanLength() > 2:
                self.doc.graphic(0, *self._to_twips(g["from"].toPoint()))
                self.doc.graphic(1, *self._to_twips(g["to"].toPoint()))
            self.viewport().update()
            return
        if self._border:
            return self._drop_border()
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
        held = QGuiApplication.clipboard().mimeData()
        can_paste = bool(held and (held.hasText() or held.hasHtml() or held.hasImage()))
        selected = selected or bool(self._graphic)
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
        if self.menu_extra:
            self.menu_extra(menu)
        return menu

    # ---- clipboard ------------------------------------------------------------------

    # Copying puts three forms on the desktop's clipboard (formatted text, RTF, plain text), so
    # other programs get what they can use, plus a marker. Pasting something that carries the
    # current marker uses the engine's own copy, which keeps everything, pictures included.

    _copies = 0

    def _stamp(self) -> bytes:
        return f"{id(self)}-{self._copies}".encode()

    def copy(self) -> None:
        text = self.doc.selection() if self.doc else ""
        if not self.doc or not (text or self._graphic):
            return
        data = QMimeData()
        if text:
            for mime in ("text/html", "text/rtf"):
                rich = self.doc.selection(mime)
                if rich and mime == "text/html":
                    data.setHtml(rich)
                elif rich:
                    data.setData(mime, rich.encode())
            data.setText(text)
        self.doc.command(".uno:Copy")
        self._copies += 1
        data.setData(MARKER, self._stamp())
        QGuiApplication.clipboard().setMimeData(data)

    def cut(self) -> None:
        if self.doc and (self._graphic or self.doc.selection()):
            self.copy()
            self.delete_selection()

    def delete_selection(self) -> None:
        if self.doc and (self._graphic or self.doc.selection()):
            self.doc.key(0, 1286)

    def select_all(self) -> None:
        if self.doc:
            self.doc.command(".uno:SelectAll")

    def paste_plain(self) -> None:
        text = QGuiApplication.clipboard().text()
        if self.doc and text:
            self.doc.paste(text)

    def paste(self) -> None:
        """Keep the look the text had where it was copied."""
        data = QGuiApplication.clipboard().mimeData()
        if not self.doc or not data:
            return
        if data.hasFormat(MARKER) and bytes(data.data(MARKER)) == self._stamp():
            self.doc.command(".uno:Paste")
        elif data.hasHtml() and data.html().strip():
            self.doc.paste(pasting.clean(data.html()), "text/html")
        elif data.hasImage():
            self._paste_image(data)
        else:
            self.paste_plain()

    def paste_matching(self) -> None:
        """Keep headings, lists, links, bold and italic; take this document's font and colours."""
        data = QGuiApplication.clipboard().mimeData()
        if self.doc and data and data.hasHtml() and data.html().strip():
            self.doc.paste(pasting.clean(data.html(), match=True), "text/html")
        else:
            self.paste_plain()

    def _paste_image(self, data) -> None:
        image = QImage(data.imageData())
        if not image.isNull():
            buf = QBuffer()
            buf.open(QBuffer.WriteOnly)
            image.save(buf, "PNG")
            self.doc.paste(bytes(buf.data()), "image/png")
