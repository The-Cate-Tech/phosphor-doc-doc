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
  `ui/canvas.py`). The canvas passes on only typing, moving and deleting keys (D50). Text longer than
  one 16-bit unit, and input methods, go through `compose` and `commit` (D57).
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

## Around the window (0.1.2)

- `opening.py` looks a file over before the engine gets it and refuses what would hang it (D53).
- `stuck.py` is the small second program that offers to stop an engine that hangs anyway (D54).
- `instances.py`: one process per window. Each window writes `<pid>.json` (which file it has) and
  listens on `<pid>.pipe` in `$XDG_RUNTIME_DIR/phosphor-doc-doc`. Opening a file that a window has
  writes "raise" to that pipe (D51, D52). No sockets.
- `recent.py` keeps the list for Open Recent. `updates.py` asks PackageKit, then dnf, on a thread, when clicked (D58).
- `ui/dialogs.py` sends each answer to an engine dialog on its own thread (D56).

## Adding a toolbar control

1. Find the `.uno:` command (LibreOffice's "dispatch commands" list).
2. Add an action in `_build_actions` with `uno=...`; if it has an on/off state, make it
   `checkable` and add it to `self._checks`. A shortcut must be given here: keys never reach the
   engine's own shortcuts (D50).
3. Use a Phosphor icon name; `tests/test_window.py` fails if the name does not exist.

## Planned pieces, and where they will sit

- `ai/`: starts and stops the model runner, and turns its suggestions into tracked changes (D28,
  D30). Nothing else in the program may import it, so Phosphor Docs stays complete without it.
- `screenplay/`: element rules, Fountain and Final Draft files, the scene builder. The rules know
  nothing about Qt, so they can be tested alone.

## The installed folder

    bin/phosphor-docs       launcher: points PDD_ENGINE at engine/ and starts the private Python
    python/                 CPython, Qt, numpy, QtAwesome, Phosphor Docs
    engine/                 LibreOffice, unmodified
    doc/                    licences and where every source is
