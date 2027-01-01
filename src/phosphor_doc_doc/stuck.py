# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""A way out when the engine gets stuck opening a file.

The engine reads a file in one long step, and while it does, this program can't draw a window or
answer a click. Nearly always that step takes a second or two. But a file can be damaged in a way
opening.py doesn't catch, and then the engine waits for ever for an answer to a question nobody
was shown. Without this, the person would see nothing at all: no window, no message.

So a watch runs beside each opening. If it takes long, the watch starts a second, tiny program
that puts up a window saying so, with a Stop button. Stop ends the stuck Phosphor Docs. That is safe:
a file is only ever opened in a window that holds no unsaved work.
"""

from __future__ import annotations

import os
import signal
import subprocess
import sys
import threading

PATIENCE = 12.0      # seconds before the window appears; a 320-page document opens in under 4


class Watch:
    """Use as `with Watch(name):` around the engine call."""

    def __init__(self, name: str, patience: float | None = None):
        self.name = name
        self._helper: subprocess.Popen | None = None
        self._timer = threading.Timer(PATIENCE if patience is None else patience, self._late)
        self._timer.daemon = True
        self._done = threading.Lock()
        self._over = False

    def __enter__(self):
        self._timer.start()
        return self

    def _late(self) -> None:
        with self._done:
            if self._over:
                return
            from . import instances
            cmd = instances.command()
            try:
                self._helper = subprocess.Popen([*cmd, "--stuck", str(os.getpid()), self.name], stdin=subprocess.DEVNULL,
                                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except OSError:
                self._helper = None

    def __exit__(self, *exc):
        self._timer.cancel()
        with self._done:
            self._over = True
            if self._helper and self._helper.poll() is None:
                self._helper.terminate()
        return False


def run_window(pid: int, name: str) -> int:
    """The second program: one small window. Returns when the stuck one is gone or Stop is pressed."""
    from PySide6.QtCore import QTimer
    from PySide6.QtWidgets import QApplication, QDialog, QHBoxLayout, QLabel, QPushButton, QVBoxLayout

    from .ui import theme

    app = QApplication(sys.argv[:1])
    app.setApplicationName("Phosphor Docs")
    app.setDesktopFileName("phosphor-doc-doc")
    app.setStyleSheet(theme.stylesheet())
    box = QDialog()
    box.setWindowTitle("Phosphor Docs")
    rows = QVBoxLayout(box)
    rows.setContentsMargins(18, 16, 18, 14)
    rows.setSpacing(12)
    said = QLabel(f"<b>{name}</b> is taking a long time to open.")
    more = QLabel("A very large document can need a minute. If nothing happens, the file may be damaged in a way "
                  "Phosphor Docs couldn't tell beforehand. Stopping loses nothing: no other document is open in that window.")
    more.setWordWrap(True)
    more.setObjectName("dim")
    more.setMinimumWidth(380)
    rows.addWidget(said)
    rows.addWidget(more)
    row = QHBoxLayout()
    row.addStretch(1)
    wait, stop = QPushButton("Keep Waiting"), QPushButton("Stop Opening")
    wait.setDefault(True)
    row.addWidget(stop)
    row.addWidget(wait)
    rows.addLayout(row)

    def alive() -> bool:
        return os.path.exists(f"/proc/{pid}")

    def end() -> None:
        try:
            os.kill(pid, signal.SIGKILL)
        except OSError:
            pass
        app.quit()
    stop.clicked.connect(end)
    wait.clicked.connect(box.showMinimized)
    box.rejected.connect(app.quit)
    QTimer(box, interval=500, timeout=lambda: None if alive() else app.quit()).start()
    box.show()
    return app.exec()
