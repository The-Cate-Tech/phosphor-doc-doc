# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""A look at a file before the engine gets it.

The engine is good at documents and bad at everything else. Handed a Word file that was cut off
during a download, an ordinary .zip, or a file of raw bytes, it puts up a question in a window of
its own, which Phosphor Docs never shows, and waits for the answer for ever (measured; see TESTING.md).
So the cases that can be told apart cheaply are told apart here, in plain words, and the engine
only sees files it can open. What still gets stuck is caught by the watch in stuck.py.

Also here: plain text that isn't UTF-8. Notepad on Windows wrote "ANSI" text for decades; the
engine would show such a file with question marks for every accented letter. It is read in the
encoding it was most likely written in and handed to the engine as UTF-8.
"""

from __future__ import annotations

import codecs
import os
import shutil
import tempfile
import zipfile
from xml.parsers import expat
from dataclasses import dataclass
from pathlib import Path

from . import settings


class CannotOpen(Exception):
    """The reason, in words fit to show."""


@dataclass
class Ready:
    load: Path                  # what the engine should read: the file, or a UTF-8 copy of it
    encoding: str = ""          # set when a copy was made: what the file was read as
    copy_dir: Path | None = None

    def clean(self) -> None:
        if self.copy_dir:
            shutil.rmtree(self.copy_dir, ignore_errors=True)
            self.copy_dir = None


# OpenDocument and Office kinds that aren't text documents, by what the file says it is.
_NOT_TEXT = {
    "spreadsheet": "a spreadsheet", "presentation": "a presentation", "graphics": "a drawing",
    "chart": "a chart", "formula": "a formula", "database": "a database", "epub": "an e-book",
}
_PICTURE = "is a picture. To put it in a document, use Insert > Picture."
# What a file starts with -> the rest of the sentence. The ones spelled in plain letters only
# count in a file that also holds zero bytes, so a note that begins "BM" or "RIFF" stays a note.
_MAGIC = (
    (b"%PDF-", "is a PDF. Phosphor Read opens PDFs, and Phosphor Docs can make one with File > Export as PDF."),
    (b"\x89PNG\r\n\x1a\n", _PICTURE), (b"\xff\xd8\xff", _PICTURE), (b"GIF8", _PICTURE), (b"BM", _PICTURE),
    (b"II*\x00", _PICTURE), (b"MM\x00*", _PICTURE), (b"RIFF", "is a sound, video or picture file."),
    (b"\x7fELF", "is a program."), (b"\x1f\x8b", "is a compressed archive."), (b"7z\xbc\xaf", "is a compressed archive."),
    (b"Rar!", "is a compressed archive."), (b"SQLite format 3", "is a database."), (b"ID3", "is a sound file."),
    (b"OggS", "is a sound or video file."), (b"\x1aE\xdf\xa3", "is a video."), (b"fLaC", "is a sound file."),
)
# Old word processor formats the engine reads, which have no magic number worth checking here.
_LEGACY = {".doc", ".dot", ".wpd", ".wps", ".wri", ".sdw", ".sxw", ".lwp", ".abw", ".zabw", ".hwp", ".pages", ".mw", ".mcw", ".wn", ".602", ".pdb", ".psw", ".uot"}


def _well_formed(z: zipfile.ZipFile, member: str, name: str) -> None:
    """The part that holds the text must at least be whole XML; the engine waits for ever on less."""
    parser = expat.ParserCreate()

    class HasDoctype(Exception):
        pass

    def doctype(*_):
        raise HasDoctype        # documents don't carry one; whatever this is, the engine may judge it
    parser.StartDoctypeDeclHandler = doctype
    try:
        with z.open(member) as f:
            while chunk := f.read(1 << 16):
                parser.Parse(chunk, False)
            parser.Parse(b"", True)
    except HasDoctype:
        return
    except expat.ExpatError:
        raise CannotOpen(f"{name} is damaged: the part that holds its text is broken.") from None


def _zip_kind(path: Path) -> str | None:
    """What a zip-shaped file holds: None for a text document, else words for what it is."""
    try:
        with zipfile.ZipFile(path) as z:
            names = set(z.namelist())
            broken = z.testzip()
            if broken:
                raise CannotOpen(f"{path.name} is damaged: part of it can't be read. If it was downloaded or copied, try getting it again.")
            if "mimetype" in names:
                kind = z.read("mimetype").decode("ascii", "replace").strip()
                for word, said in _NOT_TEXT.items():
                    if word in kind:
                        return said
                if "content.xml" in names:
                    _well_formed(z, "content.xml", path.name)
                return None
            if "[Content_Types].xml" in names:
                if any(n.startswith("word/") for n in names):
                    if "word/document.xml" in names:
                        _well_formed(z, "word/document.xml", path.name)
                    return None
                if any(n.startswith("xl/") for n in names):
                    return "a spreadsheet"
                if any(n.startswith("ppt/") for n in names):
                    return "a presentation"
                return "an Office file that isn't a text document"
            if path.suffix.lower() in _LEGACY:      # .pages and friends are zips too
                return None
            raise CannotOpen(f"{path.name} is a compressed folder (a .zip), not a document.")
    except CannotOpen:
        raise
    except zipfile.BadZipFile:
        raise CannotOpen(f"{path.name} is damaged: it stops before its end. If it was downloaded or copied, try getting it again.") from None
    except (OSError, RuntimeError, NotImplementedError, EOFError) as e:
        raise CannotOpen(f"{path.name} can't be read: {e}.") from None


def _decode(data: bytes) -> tuple[str, str] | None:
    """(text, what it was read as) for text that isn't UTF-8, or None when it is."""
    if data.startswith(codecs.BOM_UTF8):
        return None
    if data.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
        try:
            return data.decode("utf-16"), "UTF-16"
        except UnicodeDecodeError:
            return data.decode("utf-16", "replace"), "UTF-16"
    try:
        data.decode("utf-8")
        return None
    except UnicodeDecodeError:
        pass
    try:
        return data.decode("cp1252"), "Windows-1252"
    except UnicodeDecodeError:
        return data.decode("latin-1"), "Latin-1"


def check(path: str | os.PathLike) -> Ready:
    """Raises CannotOpen, or says what to hand the engine."""
    p = Path(path)
    name = p.name or str(p)
    try:
        if p.is_dir():
            raise CannotOpen(f"{name} is a folder.")
        if not p.exists():
            raise CannotOpen(f"{name} isn't there any more. It may have been moved, renamed or deleted.")
        with open(p, "rb") as f:
            head = f.read(8192)
    except PermissionError:
        raise CannotOpen(f"You don't have permission to read {name}.") from None
    except OSError as e:
        raise CannotOpen(f"{name} can't be read: {e.strerror or e}.") from None
    ext = p.suffix.lower()
    if head.startswith((b"PK\x03\x04", b"PK\x05\x06", b"PK\x07\x08")):
        said = _zip_kind(p)
        if said:
            raise CannotOpen(f"{name} is {said}. Phosphor Docs opens text documents.")
        return Ready(p)
    binary = b"\x00" in head
    for magic, said in _MAGIC:
        if head.startswith(magic) and (binary or magic == b"%PDF-" or not magic.isascii()):
            raise CannotOpen(f"{name} {said}")
    if head.startswith((b"\xd0\xcf\x11\xe0", b"{\\rtf", b"\xffWPC")) or ext in _LEGACY:
        return Ready(p)
    if ext in (".csv", ".tsv"):
        raise CannotOpen(f"{name} is a table of values, which a spreadsheet opens. Phosphor Docs opens text documents.")
    start = head.lstrip(b"\xef\xbb\xbf \t\r\n")[:400].lower()
    if start.startswith(b"<"):
        for word, said in _NOT_TEXT.items():
            if b"opendocument." + word.encode() in head.lower():
                raise CannotOpen(f"{name} is {said}. Phosphor Docs opens text documents.")
        return Ready(p)             # HTML, flat OpenDocument, AbiWord and other XML
    if binary and not head.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
        raise CannotOpen(f"{name} isn't a kind of document Phosphor Docs can open.")
    try:
        data = p.read_bytes() if p.stat().st_size <= 64 * 1024 * 1024 else None
    except OSError as e:
        raise CannotOpen(f"{name} can't be read: {e.strerror or e}.") from None
    found = _decode(data) if data is not None else None
    if not found:
        return Ready(p)
    text, encoding = found
    folder = settings.state_dir() / "opened"
    folder.mkdir(parents=True, exist_ok=True, mode=0o700)
    copy_dir = Path(tempfile.mkdtemp(prefix=f"text-{os.getpid()}-", dir=folder))
    copy = copy_dir / (p.stem + ".txt")
    copy.write_bytes(text.encode("utf-8"))
    os.chmod(copy, 0o600)
    return Ready(copy, encoding, copy_dir)


def sweep() -> None:
    """Remove UTF-8 copies that a session which ended badly left behind: they hold people's text."""
    folder = settings.state_dir() / "opened"
    try:
        for d in folder.iterdir():
            pid = d.name.split("-")[1] if d.name.count("-") >= 2 else ""
            if d.is_dir() and not (pid.isdigit() and Path(f"/proc/{pid}").exists()):
                shutil.rmtree(d, ignore_errors=True)
    except OSError:
        pass
