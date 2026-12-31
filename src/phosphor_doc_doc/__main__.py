# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
from __future__ import annotations

import sys


HELP = """Usage: phosphor-doc-doc [FILE...]

Each file opens in a window of its own. A file that is already open is brought forward.

  --version    print the version
  --selftest   open, type, format, save and reopen in every format, then quit
  --help       this text"""


def main() -> int:
    options = [a for a in sys.argv[1:] if a.startswith("-")]
    if "--version" in options:
        from . import __version__

        print(f"Phosphor Doc-Docs {__version__}")
        return 0
    if "--help" in options or "-h" in options:
        print(HELP)
        return 0
    if "--selftest" in options:
        from .selftest import run

        return run()
    if "--stuck" in options:        # started by stuck.py: the window that offers a way out
        from .stuck import run_window

        rest = sys.argv[sys.argv.index("--stuck") + 1:]
        return run_window(int(rest[0]), rest[1] if len(rest) > 1 else "The file") if rest and rest[0].isdigit() else 2
    import os

    from . import instances

    paths = [os.path.abspath(a) for a in sys.argv[1:] if not a.startswith("-")]
    # A file another window already has open: show that window. Nothing else to start for it.
    waiting = [p for p in paths if not ((other := instances.holder(p)) and instances.bring_forward(other))]
    if paths and not waiting:
        return 0
    from PySide6.QtCore import QTimer
    from PySide6.QtGui import QFontDatabase
    from PySide6.QtWidgets import QApplication

    from .engine import lok
    from . import opening, settings
    from .ui import dialogs, theme
    from .ui.main_window import APP_NAME, MainWindow

    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setDesktopFileName("phosphor-doc-doc")
    # The font list shows what the engine can use: Doc-Docs' fonts, the engine's, the system's.
    for folder in (lok.FONT_DIR, lok.engine_fonts()):
        for font in sorted(folder.glob("*.[to]tf")):
            QFontDatabase.addApplicationFont(str(font))
    app.setStyleSheet(theme.stylesheet() + dialogs.style())
    chosen = settings.load()
    opening.sweep()
    lok.start(author=chosen["author"], spelling=chosen["spelling"])
    window = MainWindow()
    window.show()
    for extra in waiting[1:]:
        instances.new_window([extra])

    def begin() -> None:
        if waiting:
            window.open_path(waiting[0])
        window.offer_recovery()
    QTimer.singleShot(0, begin)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
