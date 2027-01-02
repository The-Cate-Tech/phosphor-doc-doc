# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""The document engine: LibreOffice, driven through LibreOfficeKit.

Phosphor Docs does not lay out or convert documents itself. LibreOffice's engine does both, and
this module is the only place that talks to it, through the small C shim in
native/lokshim.c. Everything above this module (the canvas, the window, screenplay mode)
sees a Document with plain Python methods and never a C pointer.
"""

from __future__ import annotations

import ctypes
import json
import os
import re
import tempfile
import threading
import time
from pathlib import Path
from xml.sax.saxutils import escape

# LibreOfficeKit event types (LibreOfficeKitEnums.h)
INVALIDATE_TILES = 0
INVALIDATE_VISIBLE_CURSOR = 1
TEXT_SELECTION = 2
CURSOR_VISIBLE = 5
STATE_CHANGED = 8
DOCUMENT_SIZE_CHANGED = 13
GRAPHIC_SELECTION = 6
SEARCH_NOT_FOUND = 12
SEARCH_RESULT = 15
COMMAND_RESULT = 16
HYPERLINK_CLICKED = 7
ERROR = 22
WINDOW = 36
CONTEXT_CHANGED = 39
TABLE_SELECTED = 44
JSDIALOG = 46
CONTEXT_MENU = 23

KEY_DOWN, KEY_UP = 0, 1
TEXT = 0            # getDocumentType: 1 spreadsheet, 2 presentation, 3 drawing, 4 other
MOUSE_DOWN, MOUSE_UP, MOUSE_MOVE = 0, 1, 2

# Where a LibreOffice "program" directory may be: Phosphor Docs' own engine first (put there by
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
    """The LibreOffice program directory Phosphor Docs will use.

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


class PasswordNeeded(EngineError):
    """The file is encrypted and the password was missing or wrong."""


_lib = None


def _shim() -> ctypes.CDLL:
    global _lib
    if _lib is not None:
        return _lib
    lib = ctypes.CDLL(str(Path(__file__).with_name("liblokshim.so")))
    vp, cp, ci = ctypes.c_void_p, ctypes.c_char_p, ctypes.c_int
    lib.pdd_init.argtypes, lib.pdd_init.restype = [cp, cp], ci
    lib.pdd_error.restype = cp
    lib.pdd_load.argtypes, lib.pdd_load.restype = [cp, cp, cp], vp
    lib.pdd_password_state.restype = ci
    lib.pdd_view.argtypes, lib.pdd_view.restype = [vp], ci
    lib.pdd_set_view.argtypes = [vp, ci]
    lib.pdd_settle.argtypes, lib.pdd_settle.restype = [vp], ci
    lib.pdd_dialog.argtypes = [vp, ctypes.c_ulonglong, cp]
    lib.pdd_graphic.argtypes = [vp, ci, ci, ci]
    lib.pdd_close.argtypes = [vp]
    lib.pdd_size.argtypes = [vp, ctypes.POINTER(ctypes.c_long), ctypes.POINTER(ctypes.c_long)]
    lib.pdd_tile_mode.argtypes, lib.pdd_tile_mode.restype = [vp], ci
    lib.pdd_type.argtypes, lib.pdd_type.restype = [vp], ci
    lib.pdd_text_input.argtypes = [vp, ci, cp]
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
    """A fontconfig file that adds Phosphor Docs' bundled fonts to the system's.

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


# Settings written into the engine's own profile at every start, so that a document, or pasted
# text, can never make the engine go online or run a macro. (path, name, value)
#
# DisableActiveContent is deliberately not in this list, and is switched back off below for
# profiles that 0.1.1 and earlier wrote. It sounds like a safety setting, but what it does is stop
# the engine loading embedded objects, and a chart is one: charts vanished from every file that
# was opened, and saving such a file as .docx crashed the engine (DECISIONS D49). Macros, links
# and web access are each switched off by their own settings here.
_SAFE = [
    ("org.openoffice.Office.Common/Security/Scripting", "DisableActiveContent", "false"),
    ("org.openoffice.Office.Common/Security/Scripting", "BlockUntrustedRefererLinks", "true"),
    ("org.openoffice.Office.Common/Security/Scripting", "DisableMacrosExecution", "true"),
    ("org.openoffice.Office.Common/Security/Scripting", "DisablePythonRuntime", "true"),
    ("org.openoffice.Office.Common/Security/Scripting", "MacroSecurityLevel", "3"),
    ("org.openoffice.Office.Writer/Content/Update", "Link", "2"),
    # Any web access the engine attempts anyway goes to a proxy that isn't there: port 9 of this
    # computer, where nothing listens. It fails at once and nothing leaves the machine.
    ("org.openoffice.Inet/Settings", "ooInetProxyType", "2"),
    ("org.openoffice.Inet/Settings", "ooInetHTTPProxyName", "127.0.0.1"),
    ("org.openoffice.Inet/Settings", "ooInetHTTPProxyPort", "9"),
    ("org.openoffice.Inet/Settings", "ooInetHTTPSProxyName", "127.0.0.1"),
    ("org.openoffice.Inet/Settings", "ooInetHTTPSProxyPort", "9"),
    ("org.openoffice.Inet/Settings", "ooInetNoProxy", ""),
]
_XCU_HEAD = ('<?xml version="1.0" encoding="UTF-8"?>\n<oor:items xmlns:oor="http://openoffice.org/2001/registry" '
             'xmlns:xs="http://www.w3.org/2001/XMLSchema" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">\n')


def _write_profile(profile_dir: str, author: str, spelling: bool) -> None:
    """Put our settings into the profile's registry file, keeping whatever else is in it."""
    path = Path(profile_dir, "user", "registrymodifications.xcu")
    path.parent.mkdir(parents=True, exist_ok=True)
    ours = [*_SAFE, ("org.openoffice.UserProfile/Data", "givenname", author),
            ("org.openoffice.Office.Linguistic/SpellChecking", "IsSpellAuto", str(spelling).lower())]
    lines = [f'<item oor:path="/{p}"><prop oor:name="{n}" oor:op="fuse"><value>{escape(v)}</value></prop></item>' for p, n, v in ours]
    try:
        old = path.read_text(encoding="utf-8")
    except OSError:
        old = ""
    if "<oor:items" not in old or "</oor:items>" not in old:
        old = _XCU_HEAD + "</oor:items>"
    for p, n, _ in ours:
        old = re.sub(rf'<item oor:path="/{re.escape(p)}"><prop oor:name="{n}"[^>]*>.*?</prop></item>\n?', "", old, flags=re.S)
    path.write_text(old.replace("</oor:items>", "\n".join(lines) + "\n</oor:items>"), encoding="utf-8")


def start(profile_dir: str | None = None, author: str = "", spelling: bool = True) -> None:
    """Start the engine once per process, with a profile of Phosphor Docs' own."""
    global _started
    if _started:
        return
    if profile_dir is None:
        base = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
        profile_dir = str(Path(base, "phosphor-doc-doc", "engine-profile"))
    Path(profile_dir).mkdir(parents=True, exist_ok=True)
    _write_profile(profile_dir, author, spelling)
    # Spelling runs in the engine (Hunspell); it only loads the languages named here.
    os.environ.setdefault("LOK_ALLOWLIST_LANGUAGES", "en-US en-GB")
    os.environ["FONTCONFIG_FILE"] = _fontconfig(Path(profile_dir).parent)
    # A NO_PROXY list on this computer would let the engine reach the sites on it past the dead proxy
    # in _SAFE: the engine's downloader reads that list itself. Phosphor Docs needs no web access at all.
    for name in ("no_proxy", "NO_PROXY"):
        os.environ.pop(name, None)
    ok = _shim().pdd_init(find_engine().encode(), Path(profile_dir).as_uri().encode())
    if not ok:
        raise EngineError("LibreOffice engine failed to start")
    _started = True


class Document:
    """One open document."""

    def __init__(self, path: str | os.PathLike, password: str | None = None, options: str | None = None):
        start()
        self._lib = _shim()
        self.path = Path(path).resolve()
        self._doc = self._lib.pdd_load(
            self.path.as_uri().encode(), (options or "").encode(), password.encode() if password else None)
        state = self._lib.pdd_password_state()
        self.read_only = bool(self._doc) and state == 2
        if not self._doc and state:
            raise PasswordNeeded(f"{self.path.name} is protected by a password.")
        if not self._doc:
            raise EngineError(f"Could not open {self.path.name}: {self._lib.pdd_error().decode()}")
        self._view = self._lib.pdd_view(self._doc)
        Document._current = self
        self.kind = self._lib.pdd_type(self._doc)       # TEXT, or something Phosphor Docs has no window for
        self.bgra = self._lib.pdd_tile_mode(self._doc) == 1
        self._drain_buf = ctypes.create_string_buffer(1 << 22)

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
    _current: "Document | None" = None      # the one the engine has as its current view

    def activate(self) -> None:
        self._here()

    def _here(self):
        """Make this document the engine's current one (see pdd_view in native/lokshim.c)."""
        if Document._current is not self:
            self._lib.pdd_set_view(self._doc, self._view)
            Document._current = self
        return self._doc

    # Answers to dialogs travel on a thread of their own (ui/dialogs.py, DECISIONS D56). The
    # document must not be closed under such a call: the engine would be handed memory that is
    # gone, and the program ends without a word. On a fast machine with many processors the two
    # really do run at the same moment; that stopped the 0.1.2 build on the workstation (D62).
    _calls = 0
    _calls_lock = threading.Lock()
    PATIENCE = 10.0         # seconds close() waits for an answer still inside the engine

    def close(self) -> None:
        if self._doc:
            end = time.monotonic() + self.PATIENCE
            while self._calls and time.monotonic() < end:
                time.sleep(0.005)
            doc, self._doc = self._doc, None
            Document._current = None
            if self._calls:
                return      # the engine still holds it (a question nobody answered): leave it be
            self._lib.pdd_close(doc)

    def size(self) -> tuple[int, int]:
        """Document size in twips (1/1440 inch)."""
        w, h = ctypes.c_long(), ctypes.c_long()
        self._lib.pdd_size(self._doc, ctypes.byref(w), ctypes.byref(h))
        return w.value, h.value

    def paint(self, px_w: int, px_h: int, x: int, y: int, w: int, h: int) -> bytearray:
        """Render the twip rectangle (x, y, w, h) into px_w x px_h premultiplied pixels."""
        buf = bytearray(px_w * px_h * 4)
        c_buf = (ctypes.c_ubyte * len(buf)).from_buffer(buf)
        self._lib.pdd_paint(self._here(), ctypes.addressof(c_buf), px_w, px_h, x, y, w, h)
        del c_buf
        return buf

    def key(self, char_code: int, key_code: int) -> None:
        self._lib.pdd_key(self._here(), KEY_DOWN, char_code, key_code)
        self._lib.pdd_key(self._here(), KEY_UP, char_code, key_code)

    def type_text(self, text: str) -> None:
        for ch in text:
            if ch == "\n":
                self.key(13, 1280)
            elif ch == "\t":
                self.key(9, 1282)
            else:
                self.key(ord(ch), 0)

    def compose(self, text: str) -> None:
        """Text an input method is still putting together; shown in the document as it grows."""
        self._lib.pdd_text_input(self._here(), 0, text.encode())

    def commit(self, text: str = "") -> None:
        """What an input method settled on: an emoji, an accented letter, a Chinese word.
        Empty text ends a composition and keeps what compose() last showed."""
        if text:
            self._lib.pdd_text_input(self._here(), 0, text.encode())
        self._lib.pdd_text_input(self._here(), 2, b"")

    def mouse(self, kind: int, x: int, y: int, count: int = 1, buttons: int = 1, modifier: int = 0) -> None:
        self._lib.pdd_mouse(self._here(), kind, x, y, count, buttons, modifier)

    def command(self, name: str, args_json: str | None = None) -> None:
        """Run a LibreOffice command such as '.uno:Bold'."""
        self._lib.pdd_uno(self._here(), name.encode(), args_json.encode() if args_json else None)

    def dialog(self, window: str, args: dict) -> None:
        """Answer a dialog the engine described. Every value is sent as text, as it expects."""
        with self._calls_lock:
            doc = self._doc and self._here()
            if not doc:
                return              # closed in the meantime: there is nobody left to answer
            self._calls += 1
        try:
            self._lib.pdd_dialog(doc, int(window), json.dumps({k: str(v) for k, v in args.items()}).encode())
        finally:
            with self._calls_lock:
                self._calls -= 1

    def graphic(self, kind: int, x: int, y: int) -> None:
        self._lib.pdd_graphic(self._here(), kind, x, y)

    def _take(self, ptr) -> str:
        if not ptr:
            return ""
        text = ctypes.string_at(ptr).decode("utf-8", "replace")
        self._lib.pdd_free(ptr)
        return text

    def values(self, command: str) -> str:
        return self._take(self._lib.pdd_values(self._here(), command.encode()))

    def selection(self, mime: str = "text/plain;charset=utf-8") -> str:
        return self._take(self._lib.pdd_selection(self._here(), mime.encode()))

    def paste(self, text: str | bytes, mime: str = "text/plain;charset=utf-8") -> bool:
        data = text.encode() if isinstance(text, str) else text
        return bool(self._lib.pdd_paste(self._here(), mime.encode(), data, len(data)))

    def page_rects(self) -> list[tuple[int, int, int, int]]:
        """Each page as (x, y, w, h) in twips."""
        out = []
        for part in self._take(self._lib.pdd_page_rects(self._doc)).split(";"):
            nums = [int(n) for n in part.replace(" ", "").split(",") if n.lstrip("-").isdigit()]
            if len(nums) == 4:
                out.append(tuple(nums))
        return out

    def set_visible_area(self, x: int, y: int, w: int, h: int) -> None:
        self._lib.pdd_visible_area(self._here(), x, y, w, h)

    def save_as(self, path: str | os.PathLike, fmt: str | None = None, take_ownership: bool = False,
                options: dict | None = None) -> bool:
        """Write the document. With take_ownership the document becomes that file (Save);
        without, a copy is written and the document stays what it was (Export)."""
        target = Path(path).resolve()
        ext = (fmt or target.suffix.lstrip(".")).lower()
        if ext not in SAVE_FILTERS:
            raise EngineError(f"Phosphor Docs cannot save as .{ext}")
        if ext == "pdf":
            self._lib.pdd_settle(self._here())      # or the engine's PDF writer can crash
        opts = b"TakeOwnership" if take_ownership else json.dumps(options).encode() if options else None
        return bool(self._lib.pdd_save_as(self._here(), target.as_uri().encode(), SAVE_FILTERS[ext].encode(), opts))

    def events(self) -> list[tuple[int, str]]:
        """Engine events queued since the last call, as (type, payload)."""
        n = self._lib.pdd_drain(self._drain_buf, len(self._drain_buf))
        out = []
        for line in self._drain_buf.raw[:n].decode("utf-8", "replace").splitlines():
            kind, _, payload = line.partition("\t")
            if kind.isdigit():
                out.append((int(kind), payload))
        return out


# What a new document is written in (DECISIONS D5).
DEFAULT_FONT, DEFAULT_SIZE = "Carlito", 12

_BLANK_FODT = """<?xml version="1.0" encoding="UTF-8"?>
<office:document xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0"
 xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0"
 xmlns:style="urn:oasis:names:tc:opendocument:xmlns:style:1.0"
 xmlns:fo="urn:oasis:names:tc:opendocument:xmlns:xsl-fo-compatible:1.0"
 office:version="1.3" office:mimetype="application/vnd.oasis.opendocument.text">
 <office:styles>
  <style:default-style style:family="paragraph">
   <style:text-properties style:font-name="@FONT@" fo:font-family="@FONT@" fo:font-size="@SIZE@pt" fo:language="en" fo:country="US"/>
  </style:default-style>
  <style:style style:name="Standard" style:family="paragraph" style:class="text"/>
  <style:style style:name="Text_20_body" style:display-name="Text body" style:family="paragraph" style:parent-style-name="Standard" style:class="text">
   <style:paragraph-properties fo:margin-top="0in" fo:margin-bottom="0in" fo:line-height="100%"/>
  </style:style>
  <style:style style:name="Heading" style:family="paragraph" style:parent-style-name="Standard" style:next-style-name="Standard" style:class="text">
   <style:paragraph-properties fo:margin-top="0.17in" fo:margin-bottom="0.08in" fo:keep-with-next="always"/>
   <style:text-properties style:font-name="@FONT@" fo:font-family="@FONT@" fo:font-size="14pt"/>
  </style:style>
  <style:style style:name="Title" style:family="paragraph" style:parent-style-name="Heading" style:next-style-name="Standard" style:class="chapter">
   <style:paragraph-properties fo:text-align="center" fo:margin-top="0in" fo:margin-bottom="0.12in"/>
   <style:text-properties fo:font-size="26pt" fo:font-weight="bold"/>
  </style:style>
  <style:style style:name="Subtitle" style:family="paragraph" style:parent-style-name="Heading" style:next-style-name="Standard" style:class="chapter">
   <style:paragraph-properties fo:text-align="center" fo:margin-top="0in" fo:margin-bottom="0.2in"/>
   <style:text-properties fo:font-size="15pt"/>
  </style:style>
  <style:style style:name="Heading_20_1" style:display-name="Heading 1" style:family="paragraph" style:parent-style-name="Heading" style:next-style-name="Standard" style:default-outline-level="1" style:class="text">
   <style:paragraph-properties fo:margin-top="0.22in" fo:margin-bottom="0.08in"/>
   <style:text-properties fo:font-size="20pt" fo:font-weight="bold"/>
  </style:style>
  <style:style style:name="Heading_20_2" style:display-name="Heading 2" style:family="paragraph" style:parent-style-name="Heading" style:next-style-name="Standard" style:default-outline-level="2" style:class="text">
   <style:paragraph-properties fo:margin-top="0.17in" fo:margin-bottom="0.06in"/>
   <style:text-properties fo:font-size="16pt" fo:font-weight="bold"/>
  </style:style>
  <style:style style:name="Heading_20_3" style:display-name="Heading 3" style:family="paragraph" style:parent-style-name="Heading" style:next-style-name="Standard" style:default-outline-level="3" style:class="text">
   <style:paragraph-properties fo:margin-top="0.14in" fo:margin-bottom="0.05in"/>
   <style:text-properties fo:font-size="13pt" fo:font-weight="bold"/>
  </style:style>
 </office:styles>
 <office:body><office:text><text:p/></office:text></office:body>
</office:document>
""".replace("@FONT@", DEFAULT_FONT).replace("@SIZE@", str(DEFAULT_SIZE))
