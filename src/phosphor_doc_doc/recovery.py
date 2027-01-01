# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""Safety copies: a crash or a power cut costs minutes of work, not the document.

While a document has unsaved changes, a copy is written every few minutes into a private folder
(~/.local/state/phosphor-doc-doc/recovery, readable by the user only). Saving or closing the
document removes its copy, so what is found at the next start belongs to a session that ended
badly, and is offered back. The user's own file is never touched by any of this.
"""

from __future__ import annotations

import json
import os
import shutil
import time
import uuid
from pathlib import Path

from . import settings


def folder() -> Path:
    path = settings.state_dir() / "recovery"
    path.mkdir(parents=True, exist_ok=True, mode=0o700)
    return path


def _started(pid: int) -> str:
    """When a process started, in kernel ticks: tells a live Phosphor Docs from a reused number."""
    try:
        return Path(f"/proc/{pid}/stat").read_text().rpartition(")")[2].split()[19]
    except (OSError, IndexError):
        return ""


class SafetyCopy:
    """The safety copy of one open document."""

    def __init__(self, original: Path | None):
        self.dir = folder() / uuid.uuid4().hex
        self.original = str(original) if original else ""

    def write(self, doc) -> bool:
        self.dir.mkdir(mode=0o700, exist_ok=True)
        fresh, target = self.dir / "copy.new.odt", self.dir / "copy.odt"
        if not doc.save_as(fresh, "odt"):
            fresh.unlink(missing_ok=True)
            return False
        os.chmod(fresh, 0o600)
        os.replace(fresh, target)       # a crash while writing leaves the previous copy whole
        (self.dir / "info.json").write_text(json.dumps({
            "original": self.original, "time": time.time(),
            "pid": os.getpid(), "started": _started(os.getpid())}))
        return True

    def remove(self) -> None:
        shutil.rmtree(self.dir, ignore_errors=True)


def leftovers() -> list[dict]:
    """Safety copies whose Phosphor Docs is no longer running, newest first."""
    found = []
    for d in folder().iterdir():
        try:
            info = json.loads((d / "info.json").read_text())
            if not (d / "copy.odt").is_file():
                continue
            if info.get("started") and _started(int(info["pid"])) == info["started"]:
                continue
            found.append({**info, "dir": d, "copy": d / "copy.odt"})
        except (OSError, ValueError, KeyError):
            continue
    return sorted(found, key=lambda i: -i["time"])
