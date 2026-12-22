# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
from __future__ import annotations

import sys


def main() -> int:
    from PySide6.QtGui import QFontDatabase
    from PySide6.QtWidgets import QApplication

    from .engine import lok
    from .ui import theme
    from .ui.main_window import APP_NAME, MainWindow

    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setDesktopFileName("phosphor-doc-doc")
    # The font list shows what the engine can use: Doc-Docs' fonts, the engine's, the system's.
    for folder in (lok.FONT_DIR, lok.engine_fonts()):
        for font in sorted(folder.glob("*.[to]tf")):
            QFontDatabase.addApplicationFont(str(font))
    app.setStyleSheet(theme.stylesheet())
    window = MainWindow()
    paths = [a for a in sys.argv[1:] if not a.startswith("-")]
    if paths:
        window.open_path(paths[0])
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
