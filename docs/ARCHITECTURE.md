# How it fits together

    ┌───────────────────────────────────────────────────────────┐
    │ ui/main_window.py   menus, toolbar, status line, files    │
    │ ui/canvas.py        the page: paints tiles, sends input   │  Python, PySide6 (Qt 6)
    │ ui/theme.py         Phosphor Modern colours, page views   │
    ├───────────────────────────────────────────────────────────┤
    │ engine/lok.py       Document: open, paint, key, mouse,    │  Python, ctypes
    │                     command, save, events                 │
    ├───────────────────────────────────────────────────────────┤
    │ native/lokshim.c    flat C functions, event queue         │  C, built per machine
    ├───────────────────────────────────────────────────────────┤
    │ LibreOffice 26.2.7  official build, unmodified            │  fetched, SHA-256 pinned
    └───────────────────────────────────────────────────────────┘

## The engine layer (`engine/lok.py`, `native/lokshim.c`)

`lok.Document` is the only thing the interface knows about the engine. It has no Qt in it,
so the same layer can sit under a spreadsheet (handoff/SPREADSHEET.md).

- **Units.** The engine measures in twips (1/1440 inch). The canvas converts to pixels.
- **Painting.** `paint(px_w, px_h, x, y, w, h)` renders a twip rectangle into pixels. The
  engine only reports later changes inside areas that have been painted (DECISIONS D9).
- **Input.** `key`, `mouse`, `type_text`. Key codes are the engine's own (the table is in
  `ui/canvas.py`).
- **Commands.** `command(".uno:Bold")` and friends: everything in the toolbar and menus is
  one of these. Arguments are JSON.
- **Events.** The engine calls back on its own thread. The shim copies each callback into a
  locked queue; `Document.events()` drains it. The interface polls on a 15 ms timer.
  Python is never entered from the engine's thread.
- **One engine per process, started once.** It cannot be restarted, and the process must
  leave with `os._exit` (D16).

## The canvas (`ui/canvas.py`)

- The document is cut into 256-pixel tiles, rendered on demand and cached (160 tiles).
- An "invalidate" event drops the tiles it touches; the next paint re-renders them.
- The cursor and the selection are drawn by the canvas, from rectangles the engine sends.
- Only the page rectangles are drawn; everything else is window background.
- Page views (`theme.PAGE_MODES`) are applied here: Night sheet flips lightness per tile
  (`_flip_lightness`), then lifts black to the sheet colour; Soft paper multiplies a tint.

## The window (`ui/main_window.py`)

- Every formatting control sends a `.uno:` command and then follows the engine's
  `STATE_CHANGED` events, so the toolbar always shows what the engine says is true at the
  cursor rather than what was last clicked.
- Save uses `TakeOwnership` so the document becomes the saved file; Export does not.

## Adding a toolbar control

1. Find the `.uno:` command (LibreOffice's "dispatch commands" list).
2. Add an action in `_build_actions` with `uno=...`; if it has an on/off state, make it
   `checkable` and add it to `self._checks`.
3. Use a Phosphor icon name; `tests/test_window.py` fails if the name does not exist.

## Planned pieces, and where they will sit

- `ui/dialogs.py`: draws the engine's dialogs from the JSDialog messages it sends (event types 36
  and 46) and answers with `sendDialogEvent`, which the shim has to expose (DECISIONS D29).
- `ai/`: starts and stops the model runner, and turns its suggestions into tracked changes (D28,
  D30). Nothing else in the program may import it, so Doc-Docs stays complete without it.
- `screenplay/`: element rules, Fountain and Final Draft files, the scene builder. The rules know
  nothing about Qt, so they can be tested alone.

## The installed folder

    bin/phosphor-doc-doc    launcher: points PDD_ENGINE at engine/ and starts the private Python
    python/                 CPython, Qt, numpy, QtAwesome, Doc-Docs
    engine/                 LibreOffice, unmodified
    doc/                    licences and where every source is
