# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""Settings and folders. One small JSON file, readable by the user only."""

from __future__ import annotations

import json
import os
from pathlib import Path

DEFAULTS = {
    "author": "",
    "save_folder": "",          # empty: the Documents folder
    "safety_minutes": 2,        # 0 turns safety copies off
    "page_mode": "night",
    "spelling": True,
    "recent": True,             # keep the list for File > Open Recent
}


def _base(variable: str, fallback: str) -> Path:
    return Path(os.environ.get(variable) or Path.home() / fallback) / "phosphor-doc-doc"


def config_dir() -> Path:
    return _base("XDG_CONFIG_HOME", ".config")


def state_dir() -> Path:
    return _base("XDG_STATE_HOME", ".local/state")


def load() -> dict:
    values = dict(DEFAULTS)
    try:
        stored = json.loads((config_dir() / "settings.json").read_text())
        values.update({k: v for k, v in stored.items() if k in DEFAULTS and type(v) is type(DEFAULTS[k])})
    except (OSError, ValueError, AttributeError):
        pass
    return values


def save(values: dict) -> None:
    folder = config_dir()
    folder.mkdir(parents=True, exist_ok=True)
    target, fresh = folder / "settings.json", folder / "settings.json.new"
    fd = os.open(fresh, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        json.dump(values, f, indent=1)
    os.replace(fresh, target)
