# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
from __future__ import annotations

import sys


HELP = """Usage: phosphor-doc-doc [FILE]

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
    from PySide6.QtCore import QTimer
    from PySide6.QtGui import QFontDatabase
    from PySide6.QtWidgets import QApplication

    from .engine import lok
    from . import settings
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
    lok.start(author=chosen["author"], spelling=chosen["spelling"])
    window = MainWindow()
    paths = [a for a in sys.argv[1:] if not a.startswith("-")]
    if paths:
        window.open_path(paths[0])
    window.show()
    QTimer.singleShot(0, window.offer_recovery)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
