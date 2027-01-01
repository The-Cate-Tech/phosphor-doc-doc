# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""Several Phosphor Docs windows at once, each its own program.

Every window is a separate process with its own engine, so a document that brings the engine down
takes one window with it and not the others. What the windows have to agree on is small: which
file each has open. Opening a file that another window already holds brings that window forward
instead of making a second, competing copy of the document (where the last one to save would
silently undo the other's work).

Each window keeps two small things in a folder only its user can read ($XDG_RUNTIME_DIR, which
the system empties at logout): a note naming its file, and a pipe through which it can be asked to
come forward. A pipe is a file on this computer; there is no network code here or anywhere else
in Phosphor Docs (tests/test_no_network.py holds that line).
"""

from __future__ import annotations

import json
import errno
import os
import subprocess
import sys
from pathlib import Path


def folder() -> Path | None:
    """The private folder, or None when there is no safe place for one."""
    base = os.environ.get("XDG_RUNTIME_DIR")
    path = Path(base, "phosphor-doc-doc") if base and os.path.isdir(base) else Path(f"/tmp/phosphor-doc-doc-{os.getuid()}")
    try:
        path.mkdir(mode=0o700, exist_ok=True)
        st = path.lstat()
        if st.st_uid != os.getuid() or (st.st_mode & 0o077) or not path.is_dir() or path.is_symlink():
            return None
    except OSError:
        return None
    return path


def _same(a: str, b: str) -> bool:
    try:
        return os.path.samefile(a, b)
    except OSError:
        return os.path.abspath(a) == os.path.abspath(b)


def _tell(pipe: Path, line: str) -> bool:
    """Write one line into a window's pipe. False when nobody is reading it any more."""
    try:
        fd = os.open(pipe, os.O_WRONLY | os.O_NONBLOCK)
    except OSError:
        return False
    try:
        os.write(fd, line.encode() + b"\n")
        return True
    except OSError as e:
        return e.errno == errno.EAGAIN      # full: it is there, and has plenty to read
    finally:
        os.close(fd)


def _forget(d: Path, pid: str) -> None:
    for name in (f"{pid}.json", f"{pid}.pipe"):
        try:
            (d / name).unlink()
        except OSError:
            pass


def holder(path: str | os.PathLike) -> int | None:
    """The other Phosphor Docs window that has this file open, as a process number."""
    d = folder()
    if not d:
        return None
    for note in sorted(d.glob("*.json")):
        pid = note.stem
        if not pid.isdigit() or int(pid) == os.getpid():
            continue
        try:
            held = json.loads(note.read_text()).get("path") or ""
        except (OSError, ValueError, AttributeError):
            continue
        if not Path(f"/proc/{pid}").exists():
            _forget(d, pid)                 # that window is gone; it didn't get to tidy up
            continue
        if held and _same(held, str(path)):
            return int(pid)
    return None


def bring_forward(pid: int) -> bool:
    """Ask that window to show itself. The desktop only lets a window come forward when asked by
    whoever the person just clicked, and hands that right over in XDG_ACTIVATION_TOKEN."""
    d = folder()
    if not d:
        return False
    token = os.environ.get("XDG_ACTIVATION_TOKEN", "")
    return _tell(d / f"{pid}.pipe", f"raise {token}".strip())


class Presence:
    """This window's note and pipe. `raised` is called with the desktop's token (or "")."""

    def __init__(self, raised):
        self._raised = raised
        self._dir = folder()
        self._fd: int | None = None
        self._notifier = None
        self._path = ""
        self._rest = b""
        if not self._dir:
            return
        from PySide6.QtCore import QSocketNotifier
        me = self._dir / f"{os.getpid()}.pipe"
        try:
            me.unlink(missing_ok=True)
            os.mkfifo(me, 0o600)
            # Read and write: with a writer always present (this one), the pipe never reports
            # "everyone hung up", which would otherwise fire for ever after the first caller.
            self._fd = os.open(me, os.O_RDWR | os.O_NONBLOCK)
        except OSError:
            self._fd = None
            return
        self._notifier = QSocketNotifier(self._fd, QSocketNotifier.Read)
        self._notifier.activated.connect(self._called)
        self.set_path(None)

    def _called(self, *_):
        try:
            self._rest += os.read(self._fd, 4096)
        except OSError:
            return
        *lines, self._rest = self._rest.split(b"\n")
        self._rest = self._rest[-1024:]
        for line in lines:
            words = line.decode("utf-8", "replace").strip().split(" ", 1)
            if words[0] == "raise":
                self._raised(words[1].strip() if len(words) > 1 else "")

    def set_path(self, path) -> None:
        self._path = str(path) if path else ""
        if not self._dir or self._fd is None:
            return
        note, fresh = self._dir / f"{os.getpid()}.json", self._dir / f"{os.getpid()}.json.new"
        try:
            fd = os.open(fresh, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
            with os.fdopen(fd, "w") as f:
                json.dump({"path": self._path}, f)
            os.replace(fresh, note)
        except OSError:
            pass

    def close(self) -> None:
        if self._notifier:
            self._notifier.setEnabled(False)
            self._notifier = None
        if self._fd is not None:
            os.close(self._fd)
            self._fd = None
        if self._dir:
            _forget(self._dir, str(os.getpid()))


def command(paths=()) -> list[str]:
    """How to start another Phosphor Docs the way this one was started."""
    isolated = ["-I"] if sys.flags.isolated else []
    return [sys.executable, *isolated, "-m", "phosphor_doc_doc", *[str(p) for p in paths]]


def new_window(paths=()) -> bool:
    """Open another window, with these files or a blank document."""
    env = {k: v for k, v in os.environ.items() if k not in ("XDG_ACTIVATION_TOKEN", "DESKTOP_STARTUP_ID")}
    try:
        subprocess.Popen(command(paths), env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, start_new_session=True)
        return True
    except OSError:
        return False
