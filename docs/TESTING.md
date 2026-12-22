# Testing

    python -m pytest

Needs an engine: either run `./install.sh` once, or point `PDD_ENGINE` at a LibreOffice
`program` folder. The tests run headless (`QT_QPA_PLATFORM=offscreen`); no display is needed.

## What the tests cover

| file | what it proves |
|---|---|
| `tests/test_engine.py` | The engine layer: new document, painting, open → edit → save → reopen for .odt .docx .doc .rtf .txt, PDF export, errors |
| `tests/test_window.py` | The whole window: typing through the canvas changes the page on screen, the toolbar follows the engine, saving writes real bold into a real .docx, every icon name exists |
| `tests/test_clipboard_menu.py` | Cut, copy and paste by keys, toolbar and menu; formatting kept or dropped; the right-click menu on plain text, a selection, a misspelling and off the page; long selections |
| `tests/test_canvas.py` | Night sheet's lightness flip keeps hues; event parsing; page views are complete |
| `tests/test_no_network.py` | Doc-Docs' code and shim contain no networking |
| `tests/test_zz_exit.py` | The engine fetch script keeps and skips the right modules and cannot unpack outside its folder |

## Why the test run ends oddly

The engine crashes in its own exit handlers when its host process exits normally (DECISIONS
D16). `tests/conftest.py` lets pytest print its full report and then leaves with `os._exit`,
carrying pytest's exit code. A crash trace at the end of a run means that guard was bypassed.

## Engines the suite has passed against

| engine | where | result |
|---|---|---|
| LibreOffice 26.2.7 (the pinned one) | Ubuntu 24.04 container, 2026-12-18 | 19 passed |
| LibreOffice 26.2.7 (the pinned one) | Ubuntu 24.04 container, 2026-12-22, 0.0.2 | 30 passed |
| LibreOffice 24.2.7 (Ubuntu's package) | same | 19 passed |

## Not tested yet

- Any real desktop: Rocky 10 with GNOME or KDE, Wayland or X11.
- A real keyboard and mouse (tests send synthetic Qt events).
- Real legacy files (FORMATS.md).
- Large documents; performance.
- Network silence by measurement (PRIVACY.md).

## Manual check list for the first run on Rocky 10

1. `./install.sh` finishes; the menu entry and icon appear.
2. Type a paragraph; text appears as you type; the cursor blinks where expected.
3. Bold, a heading style, a bulleted list; the toolbar follows the cursor as you click around.
4. Misspell a word; it gets a red underline.
5. Save as .docx; open it in another program or on another machine.
6. Open an old .doc from the archive.
7. View → Soft paper, True white, Night sheet.
8. Ctrl + mouse wheel zooms; text stays sharp.
9. Select text, right-click, Copy; paste it into another program and back. Right-click a
   misspelled word and pick a suggestion.
10. Close with unsaved changes; the prompt appears; the program exits without a crash message.
