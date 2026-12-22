# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""The document engine: LibreOffice, driven through LibreOfficeKit.

Doc-Docs does not lay out or convert documents itself. LibreOffice's engine does both, and
this module is the only place that talks to it, through the small C shim in
native/lokshim.c. Everything above this module (the canvas, the window, screenplay mode)
sees a Document with plain Python methods and never a C pointer.
"""

from __future__ import annotations

import ctypes
import os
import tempfile
from pathlib import Path

# LibreOfficeKit event types (LibreOfficeKitEnums.h)
INVALIDATE_TILES = 0
INVALIDATE_VISIBLE_CURSOR = 1
TEXT_SELECTION = 2
CURSOR_VISIBLE = 5
STATE_CHANGED = 8
DOCUMENT_SIZE_CHANGED = 13
CONTEXT_MENU = 23

KEY_DOWN, KEY_UP = 0, 1
MOUSE_DOWN, MOUSE_UP, MOUSE_MOVE = 0, 1, 2

# Where a LibreOffice "program" directory may be: Doc-Docs' own engine first (put there by
# scripts/fetch_engine.py), then a system LibreOffice for development.
_CANDIDATES = (
    str(Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share") / "phosphor-doc-doc/engine/program"),
    "/usr/lib64/libreoffice/program",
    "/usr/lib/libreoffice/program",
    "/opt/libreoffice/program",
)

# What "Save as" offers: extension -> LibreOffice export filter name.
SAVE_FILTERS = {
    "odt": "odt",
    "docx": "docx",
    "doc": "doc",
    "rtf": "rtf",
    "txt": "txt",
    "pdf": "pdf",
    "html": "html",
}


class EngineError(RuntimeError):
    pass


def find_engine() -> str:
    """The LibreOffice program directory Doc-Docs will use.

    PDD_ENGINE wins (the AppImage, tarball and Flatpak set it to their bundled copy);
    otherwise the system's LibreOffice is used, which is how a development checkout runs.
    """
    env = os.environ.get("PDD_ENGINE")
    if env:
        return env
    for path in _CANDIDATES:
        if Path(path, "libmergedlo.so").exists() or Path(path, "libsofficeapp.so").exists():
            return path
    raise EngineError("No LibreOffice engine found. Set PDD_ENGINE to its 'program' directory.")


_lib = None


def _shim() -> ctypes.CDLL:
    global _lib
    if _lib is not None:
        return _lib
    lib = ctypes.CDLL(str(Path(__file__).with_name("liblokshim.so")))
    vp, cp, ci = ctypes.c_void_p, ctypes.c_char_p, ctypes.c_int
    lib.pdd_init.argtypes, lib.pdd_init.restype = [cp, cp], ci
    lib.pdd_error.restype = cp
    lib.pdd_load.argtypes, lib.pdd_load.restype = [cp], vp
    lib.pdd_close.argtypes = [vp]
    lib.pdd_size.argtypes = [vp, ctypes.POINTER(ctypes.c_long), ctypes.POINTER(ctypes.c_long)]
    lib.pdd_tile_mode.argtypes, lib.pdd_tile_mode.restype = [vp], ci
    lib.pdd_paint.argtypes = [vp, vp, ci, ci, ci, ci, ci, ci]
    lib.pdd_key.argtypes = [vp, ci, ci, ci]
    lib.pdd_mouse.argtypes = [vp, ci, ci, ci, ci, ci, ci]
    lib.pdd_uno.argtypes = [vp, cp, cp]
    lib.pdd_values.argtypes, lib.pdd_values.restype = [vp, cp], vp
    lib.pdd_page_rects.argtypes, lib.pdd_page_rects.restype = [vp], vp
    lib.pdd_free.argtypes = [vp]
    lib.pdd_selection.argtypes, lib.pdd_selection.restype = [vp, cp], vp
    lib.pdd_paste.argtypes, lib.pdd_paste.restype = [vp, cp, cp, ctypes.c_size_t], ci
    lib.pdd_save_as.argtypes, lib.pdd_save_as.restype = [vp, cp, cp, cp], ci
    lib.pdd_visible_area.argtypes = [vp, ci, ci, ci, ci]
    lib.pdd_drain.argtypes, lib.pdd_drain.restype = [ctypes.c_char_p, ci], ci
    _lib = lib
    return lib


_started = False

FONT_DIR = Path(__file__).resolve().parent.parent / "fontfiles"


def engine_fonts() -> Path:
    """The fonts that come with the engine (Carlito, Caladea, Liberation, DejaVu and more)."""
    return Path(find_engine()).parent / "share" / "fonts" / "truetype"


def _fontconfig(config_dir: Path) -> str:
    """A fontconfig file that adds Doc-Docs' bundled fonts to the system's.

    The engine finds fonts through fontconfig, so this is how the bundled metric-compatible
    fonts reach it on a machine that doesn't have them installed.
    """
    conf = config_dir / "fonts.conf"
    conf.write_text(
        '<?xml version="1.0"?>\n<!DOCTYPE fontconfig SYSTEM "fonts.dtd">\n<fontconfig>\n'
        '  <include ignore_missing="yes">/etc/fonts/fonts.conf</include>\n'
        f"  <dir>{FONT_DIR}</dir>\n  <dir>{engine_fonts()}</dir>\n</fontconfig>\n"
    )
    return str(conf)


def start(profile_dir: str | None = None) -> None:
    """Start the engine once per process, with a profile of Doc-Docs' own."""
    global _started
    if _started:
        return
    if profile_dir is None:
        base = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
        profile_dir = str(Path(base, "phosphor-doc-doc", "engine-profile"))
    Path(profile_dir).mkdir(parents=True, exist_ok=True)
    # Spelling runs in the engine (Hunspell); it only loads the languages named here.
    os.environ.setdefault("LOK_ALLOWLIST_LANGUAGES", "en-US en-GB")
    os.environ["FONTCONFIG_FILE"] = _fontconfig(Path(profile_dir).parent)
    ok = _shim().pdd_init(find_engine().encode(), Path(profile_dir).as_uri().encode())
    if not ok:
        raise EngineError("LibreOffice engine failed to start")
    _started = True


class Document:
    """One open document."""

    def __init__(self, path: str | os.PathLike):
        start()
        self._lib = _shim()
        self.path = Path(path).resolve()
        self._doc = self._lib.pdd_load(self.path.as_uri().encode())
        if not self._doc:
            raise EngineError(f"Could not open {self.path.name}: {self._lib.pdd_error().decode()}")
        self.bgra = self._lib.pdd_tile_mode(self._doc) == 1
        self._drain_buf = ctypes.create_string_buffer(1 << 18)

    @classmethod
    def new(cls) -> "Document":
        """A blank document: LibreOffice opens an empty .odt as an untitled text document."""
        fd, name = tempfile.mkstemp(suffix=".fodt", prefix="pdd-new-")
        os.write(fd, _BLANK_FODT.encode())
        os.close(fd)
        doc = cls(name)
        doc.untitled = True
        return doc

    untitled = False

    def close(self) -> None:
        if self._doc:
            self._lib.pdd_close(self._doc)
            self._doc = None

    def size(self) -> tuple[int, int]:
        """Document size in twips (1/1440 inch)."""
        w, h = ctypes.c_long(), ctypes.c_long()
        self._lib.pdd_size(self._doc, ctypes.byref(w), ctypes.byref(h))
        return w.value, h.value

    def paint(self, px_w: int, px_h: int, x: int, y: int, w: int, h: int) -> bytearray:
        """Render the twip rectangle (x, y, w, h) into px_w x px_h premultiplied pixels."""
        buf = bytearray(px_w * px_h * 4)
        c_buf = (ctypes.c_ubyte * len(buf)).from_buffer(buf)
        self._lib.pdd_paint(self._doc, ctypes.addressof(c_buf), px_w, px_h, x, y, w, h)
        del c_buf
        return buf

    def key(self, char_code: int, key_code: int) -> None:
        self._lib.pdd_key(self._doc, KEY_DOWN, char_code, key_code)
        self._lib.pdd_key(self._doc, KEY_UP, char_code, key_code)

    def type_text(self, text: str) -> None:
        for ch in text:
            if ch == "\n":
                self.key(13, 1280)
            elif ch == "\t":
                self.key(9, 1282)
            else:
                self.key(ord(ch), 0)

    def mouse(self, kind: int, x: int, y: int, count: int = 1, buttons: int = 1, modifier: int = 0) -> None:
        self._lib.pdd_mouse(self._doc, kind, x, y, count, buttons, modifier)

    def command(self, name: str, args_json: str | None = None) -> None:
        """Run a LibreOffice command such as '.uno:Bold'."""
        self._lib.pdd_uno(self._doc, name.encode(), args_json.encode() if args_json else None)

    def _take(self, ptr) -> str:
        if not ptr:
            return ""
        text = ctypes.string_at(ptr).decode("utf-8", "replace")
        self._lib.pdd_free(ptr)
        return text

    def values(self, command: str) -> str:
        return self._take(self._lib.pdd_values(self._doc, command.encode()))

    def selection(self, mime: str = "text/plain;charset=utf-8") -> str:
        return self._take(self._lib.pdd_selection(self._doc, mime.encode()))

    def paste(self, text: str, mime: str = "text/plain;charset=utf-8") -> bool:
        data = text.encode()
        return bool(self._lib.pdd_paste(self._doc, mime.encode(), data, len(data)))

    def page_rects(self) -> list[tuple[int, int, int, int]]:
        """Each page as (x, y, w, h) in twips."""
        out = []
        for part in self._take(self._lib.pdd_page_rects(self._doc)).split(";"):
            nums = [int(n) for n in part.replace(" ", "").split(",") if n.lstrip("-").isdigit()]
            if len(nums) == 4:
                out.append(tuple(nums))
        return out

    def set_visible_area(self, x: int, y: int, w: int, h: int) -> None:
        self._lib.pdd_visible_area(self._doc, x, y, w, h)

    def save_as(self, path: str | os.PathLike, fmt: str | None = None, take_ownership: bool = False) -> bool:
        """Write the document. With take_ownership the document becomes that file (Save);
        without, a copy is written and the document stays what it was (Export)."""
        target = Path(path).resolve()
        ext = (fmt or target.suffix.lstrip(".")).lower()
        if ext not in SAVE_FILTERS:
            raise EngineError(f"Doc-Docs cannot save as .{ext}")
        options = b"TakeOwnership" if take_ownership else None
        return bool(self._lib.pdd_save_as(self._doc, target.as_uri().encode(), SAVE_FILTERS[ext].encode(), options))

    def events(self) -> list[tuple[int, str]]:
        """Engine events queued since the last call, as (type, payload)."""
        n = self._lib.pdd_drain(self._drain_buf, len(self._drain_buf))
        out = []
        for line in self._drain_buf.raw[:n].decode("utf-8", "replace").splitlines():
            kind, _, payload = line.partition("\t")
            if kind.isdigit():
                out.append((int(kind), payload))
        return out


_BLANK_FODT = """<?xml version="1.0" encoding="UTF-8"?>
<office:document xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0"
 xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0"
 xmlns:style="urn:oasis:names:tc:opendocument:xmlns:style:1.0"
 xmlns:fo="urn:oasis:names:tc:opendocument:xmlns:xsl-fo-compatible:1.0"
 office:version="1.3" office:mimetype="application/vnd.oasis.opendocument.text">
 <office:styles>
  <style:default-style style:family="paragraph">
   <style:text-properties style:font-name="Carlito" fo:font-family="Carlito" fo:font-size="11pt" fo:language="en" fo:country="US"/>
  </style:default-style>
 </office:styles>
 <office:body><office:text><text:p/></office:text></office:body>
</office:document>
"""
