#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""Fetch the document engine: an official, unmodified LibreOffice release.

    scripts/fetch_engine.py [DEST]     (default: ~/.local/share/phosphor-doc-doc/engine)

RHEL 10 and Rocky 10 ship no LibreOffice, so Phosphor Docs brings its own. This script downloads
The Document Foundation's own build, checks it against the SHA-256 pinned below, and unpacks
only the parts a word processor needs into DEST. Nothing is installed system-wide and no
root is needed. The AppImage, tarball and Flatpak builds call this same script, so every
package carries the same engine as a source checkout.

Left out on purpose: the online-update module (Phosphor Docs never checks for updates), desktop
integration, database drivers, Impress, Base and the Python bridge.

The .deb set is used on every distro, Rocky included: a .deb is an `ar` archive holding a
tar, which Python's standard library unpacks by itself, so this needs no rpm2cpio, cpio or
dpkg. The files inside are identical to the RPM set's.

Offline: pass the archive with PDD_ENGINE_ARCHIVE=/path/to/file.tar.gz.
--download-only DIR puts the checked archive into DIR and stops (scripts/fetch-vendor.sh uses it).
"""

from __future__ import annotations

import hashlib
import io
import os
import shutil
import sys
import tarfile
import urllib.request
from pathlib import Path

VERSION = "26.2.7"
SHA256 = "8cd04a88396a9230264ff784ec89cc090cbfd0960c192483ba2b80fa53939416"
NAME = f"LibreOffice_{VERSION}_Linux_x86-64_deb.tar.gz"
URL = f"https://download.documentfoundation.org/libreoffice/stable/{VERSION}/deb/x86_64/{NAME}"

# Package name endings to unpack. Everything else in the release is skipped.
WANTED = (
    "-ure", "-core", "-writer", "-math", "-draw", "-images", "-en-us", "-ooofonts",
    "-ooolinguistic", "-graphicfilter", "-xsltfilter", "-libreofficekit-data",
)
BRAND = tuple(f"libreoffice26.2{part}_" for part in ("", "-writer", "-math", "-draw", "-ure", "-en-us", "-dict-en"))
SKIP_PATHS = ("/share/xdg/", "/help/", "/readmes/", "/share/gallery/", "/share/template/", "/share/wizards/")


def say(msg: str) -> None:
    print(f"\033[1;32m==>\033[0m {msg}", flush=True)


def wanted(deb: str) -> bool:
    base = deb.rsplit("/", 1)[-1]
    if base.startswith(BRAND):
        return True
    stem = base.split("_", 1)[0]
    return base.startswith("libobasis") and stem.endswith(WANTED)


def strip_prefix(name: str) -> str | None:
    """'./opt/libreoffice26.2/program/x' -> 'program/x'; None for anything outside /opt."""
    parts = [p for p in Path(name).parts if p not in (".", "/")]
    if len(parts) < 3 or parts[0] != "opt":
        return None
    return str(Path(*parts[2:]))


def ar_members(data: bytes):
    """Yield (name, bytes) for each file in an `ar` archive."""
    if data[:8] != b"!<arch>\n":
        raise ValueError("not an ar archive")
    pos = 8
    while pos + 60 <= len(data):
        head = data[pos:pos + 60]
        name = head[:16].decode().strip().rstrip("/")
        size = int(head[48:58].decode().strip())
        pos += 60
        yield name, data[pos:pos + size]
        pos += size + (size & 1)


def checked(path: Path) -> bool:
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            digest.update(block)
    if digest.hexdigest() != SHA256:
        print(f"checksum mismatch for {path}\n  expected {SHA256}\n  got      {digest.hexdigest()}", file=sys.stderr)
        return False
    return True


def obtain(target: Path) -> bool:
    """Put the release archive at target, from PDD_ENGINE_ARCHIVE or the download server; check it."""
    target.parent.mkdir(parents=True, exist_ok=True)
    if not target.exists():
        part = target.with_name(target.name + ".part")
        given = os.environ.get("PDD_ENGINE_ARCHIVE")
        if given:
            shutil.copyfile(given, part)
        else:
            say(f"Downloading LibreOffice {VERSION} (about 210 MB) from The Document Foundation")
            urllib.request.urlretrieve(URL, part)
        os.replace(part, target)
    say("Checking SHA-256")
    return checked(target)


def main() -> int:
    if len(sys.argv) == 3 and sys.argv[1] == "--download-only":
        return 0 if obtain(Path(sys.argv[2]) / NAME) else 1
    dest = Path(sys.argv[1] if len(sys.argv) > 1 else Path.home() / ".local/share/phosphor-doc-doc/engine").resolve()
    archive = os.environ.get("PDD_ENGINE_ARCHIVE")
    if archive:
        say("Checking SHA-256")
        if not checked(Path(archive)):
            return 1
    else:
        cache = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "phosphor-doc-doc"
        archive = str(cache / NAME)
        if not obtain(Path(archive)):
            return 1

    say(f"Unpacking into {dest}")
    tmp = dest.with_name(dest.name + ".new")
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    count = 0
    with tarfile.open(archive) as outer:
        for member in outer:
            if not member.name.endswith(".deb") or not wanted(member.name):
                continue
            deb = outer.extractfile(member).read()
            for name, blob in ar_members(deb):
                if not name.startswith("data.tar"):
                    continue
                with tarfile.open(fileobj=io.BytesIO(blob)) as inner:
                    for item in inner:
                        # ./opt/libreoffice26.2/program/... -> program/...
                        rel = strip_prefix(item.name)
                        if rel is None or any(s in f"/{rel}/" for s in SKIP_PATHS):
                            continue
                        item.name = rel
                        if item.islnk():
                            item.linkname = strip_prefix(item.linkname) or item.linkname
                        inner.extract(item, tmp, filter="data")
                        count += 1
    if not (tmp / "program" / "libmergedlo.so").exists() and not (tmp / "program" / "libsofficeapp.so").exists():
        print("unpacked engine has no LibreOfficeKit library", file=sys.stderr)
        return 1
    (tmp / "PDD-ENGINE.txt").write_text(
        f"LibreOffice {VERSION}, official build from The Document Foundation, unmodified.\n"
        f"Source archive: {URL}\nSHA-256: {SHA256}\nLicence: MPL-2.0 (see LICENSE, NOTICE, license.txt here).\n"
        "Unpacked by Phosphor Docs' scripts/fetch_engine.py; modules Phosphor Docs does not use were left out.\n"
    )
    shutil.rmtree(dest, ignore_errors=True)
    os.replace(tmp, dest)
    say(f"Done: {count} files. Engine program folder: {dest / 'program'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
