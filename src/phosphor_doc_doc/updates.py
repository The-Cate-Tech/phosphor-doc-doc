# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""Is there a newer Doc-Docs? Asked only when the person clicks, and it's dnf that asks.

Doc-Docs itself never goes online. When it was installed from the Phosphor repository, the
system's own package tool is asked whether that repository holds a newer version; installing is
left to Software, like every other app's updates. A copy that wasn't installed that way is told
where it came from instead. This is the Phosphor suite's standard for its RPM apps.
"""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

PACKAGE = "phosphor-doc-doc"
HOME_PAGE = "https://github.com/The-Cate-Tech/phosphor-doc-doc/releases"


class CheckError(RuntimeError):
    pass


def from_package() -> bool:
    """Installed by dnf or Software, which then also bring the updates."""
    return Path(__file__).resolve().is_relative_to("/usr") and shutil.which("dnf") is not None


def _env() -> dict:
    # The bundled program's own library path must not reach the system's tools, and the
    # messages are read below, so they have to be in English.
    env = {k: v for k, v in os.environ.items() if k not in ("LD_LIBRARY_PATH", "PYTHONHOME", "PYTHONPATH")}
    env["LC_ALL"] = "C"
    return env


def newer(run=subprocess.run) -> str | None:
    """The newer version in the Phosphor repository, or None. Installs nothing, needs no password."""
    ask = ["dnf", "-q", "--assumeno", "check-update", "--refresh", "--disablerepo=*", "--enablerepo=phosphor", PACKAGE]
    try:
        r = run(ask, capture_output=True, text=True, timeout=120, stdin=subprocess.DEVNULL, env=_env())
    except subprocess.TimeoutExpired:
        raise CheckError("The software source took too long to answer. Is this computer online?") from None
    except OSError as e:
        raise CheckError(str(e)) from None
    if r.returncode == 100:
        for line in r.stdout.splitlines():
            parts = line.split()
            if len(parts) >= 2 and parts[0].rpartition(".")[0] == PACKAGE:
                return parts[1].split(":")[-1].rpartition("-")[0]
        return "a newer version"
    said = (r.stderr or "") + (r.stdout or "")
    if r.returncode == 0:
        # An ordinary account has its own dnf cache without the repository's signing key. dnf
        # then skips the repository, says so only on the side, and reports "nothing to update".
        # That must never be shown as "you have the newest" (found with Phosphor Mic, 2026-12-30).
        if "GPG" in said or "Ignoring repositories" in said or "Failed to" in said:
            raise CheckError("This account can't ask the software source by itself.")
        return None
    last = said.strip().splitlines()
    raise CheckError(last[-1] if last else f"dnf stopped (exit {r.returncode}).")


def open_software() -> bool:
    """Software on its Updates page. The person installs from there."""
    exe = shutil.which("gnome-software")
    if exe:
        subprocess.Popen([exe, "--mode=updates"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, start_new_session=True, env=_env())
    return bool(exe)
