# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""Is there a newer Phosphor Docs? Asked only when the person clicks, and it's the system that asks.

Phosphor Docs itself never goes online. When it was installed as a package, the system's own update
service (PackageKit, the one behind Software and Discover) is asked whether a newer version is
waiting, and dnf only where that service isn't there; installing is left to Software, like every
other app's updates. A copy that wasn't installed that way is told
where it came from instead. This is the Phosphor suite's standard for its RPM apps.
"""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

PACKAGE = "phosphor-docs"     # phosphor-doc-doc until 0.1.2 (DECISIONS D65)
HOME_PAGE = "https://github.com/The-Cate-Tech/phosphor-docs/releases"


REPOSITORY = "https://github.com/The-Cate-Tech/phosphor-packages#readme"


class CheckError(RuntimeError):
    pass


class NotFollowed(CheckError):
    """Installed from one downloaded file: no software source on this computer carries Phosphor Docs,
    so "nothing is waiting" would be true and mean nothing."""


def from_package() -> bool:
    """Installed by dnf or Software, which then also bring the updates."""
    return Path(__file__).resolve().is_relative_to("/usr") and bool(shutil.which("pkcon") or shutil.which("dnf"))


def _env() -> dict:
    # The bundled program's own library path must not reach the system's tools, and the
    # messages are read below, so they have to be in English.
    env = {k: v for k, v in os.environ.items() if k not in ("LD_LIBRARY_PATH", "PYTHONHOME", "PYTHONPATH")}
    env["LC_ALL"] = "C"
    return env


def _run(run, ask: list[str]):
    try:
        return run(ask, capture_output=True, text=True, timeout=120, stdin=subprocess.DEVNULL, env=_env())
    except subprocess.TimeoutExpired:
        raise CheckError("The software source took too long to answer. Is this computer online?") from None
    except OSError as e:
        raise CheckError(str(e)) from None


def _from_packagekit(run, which=shutil.which) -> tuple[bool, str | None]:
    """(answered, newer version). PackageKit is the service behind Software and Discover: it
    holds the repositories' keys, so it can answer for an ordinary account where dnf can't."""
    if not which("pkcon"):
        return False, None
    try:
        r = _run(run, ["pkcon", "-p", "get-updates"])
    except CheckError:
        return False, None
    if r.returncode == 5:               # "there are no updates available at this time"
        return True, None
    if r.returncode != 0:
        return False, None
    for word in (r.stdout or "").split():           # Kind  name-version-release.arch (repo)
        rest = word[len(PACKAGE) + 1:]
        if word.startswith(PACKAGE + "-") and rest[:1].isdigit():
            return True, rest.split("-")[0]
    return True, None


def _from_dnf(run) -> str | None:
    r = _run(run, ["dnf", "-q", "--assumeno", "check-update", "--refresh", PACKAGE])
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


def newer(run=subprocess.run, which=shutil.which) -> str | None:
    """The newer version waiting for this computer, or None. Installs nothing, accepts no key,
    forces no refresh and needs no password. PackageKit is asked first, dnf only where
    PackageKit is missing or fails (the suite's standard since 2026-12-30; Phosphor Mic is
    the reference)."""
    answered, version = _from_packagekit(run, which)
    if not answered:
        version = _from_dnf(run)
    if version is None and not _followed(run):
        raise NotFollowed("This copy was installed from a single downloaded file.")
    return version


def _followed(run) -> bool:
    """False only when dnf's own records say this copy came from a file given on the command
    line, not from a repository. Read from this computer's records; nothing is asked online."""
    try:
        r = _run(run, ["dnf", "-q", "-C", "repoquery", "--installed", "--qf", "%{from_repo}\n", PACKAGE])
    except CheckError:
        return True
    return "@commandline" not in (getattr(r, "stdout", "") or "")


def open_software(which=shutil.which, start=subprocess.Popen) -> bool:
    """The desktop's software app on its updates page. The person installs from there."""
    kde = "KDE" in os.environ.get("XDG_CURRENT_DESKTOP", "").upper()
    apps = [["plasma-discover", "--mode", "update"], ["gnome-software", "--mode=updates"]]
    for app in apps if kde else reversed(apps):
        exe = which(app[0])
        if exe:
            start([exe, *app[1:]], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                  stderr=subprocess.DEVNULL, start_new_session=True, env=_env())
            return True
    return False
