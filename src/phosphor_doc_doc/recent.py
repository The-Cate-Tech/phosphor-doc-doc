# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""The files opened or saved lately, for File > Open Recent.

One small list in ~/.local/state/phosphor-doc-doc, readable by its owner only. It holds file
names and nothing from inside the files. Settings has a switch to keep no list at all.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from . import settings

KEEP = 12


def _file() -> Path:
    return settings.state_dir() / "recent.json"


def load() -> list[str]:
    try:
        found = json.loads(_file().read_text())
        return [p for p in found if isinstance(p, str)][:KEEP] if isinstance(found, list) else []
    except (OSError, ValueError):
        return []


def _store(paths: list[str]) -> None:
    target = _file()
    try:
        target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        fresh = target.with_name(f"recent.json.{os.getpid()}")
        fd = os.open(fresh, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w") as f:
            json.dump(paths, f, indent=1)
        os.replace(fresh, target)
    except OSError:
        pass                        # a list that can't be kept is not worth an error window


def add(path) -> None:
    path = str(Path(path).resolve())
    _store([path, *[p for p in load() if p != path]][:KEEP])


def clear() -> None:
    try:
        _file().unlink()
    except OSError:
        pass
