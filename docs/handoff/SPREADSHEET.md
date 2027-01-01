# Handoff: a spreadsheet on the same base

**Goal (Dennis, 2026-12-18):** a spreadsheet variant of Phosphor Docs with the same abilities,
the same optional local AI, and the same themes. Not started.

## What carries over unchanged

- `native/lokshim.c` and `engine/lok.py`. The engine layer has no word-processor
  assumptions: `Document` opens .ods/.xlsx/.xls/.csv as readily as .odt.
- `scripts/fetch_engine.py`, with one change: add `"-calc"` to `WANTED` and
  `"-calc"` to the `BRAND` list. Phosphor Docs leaves Calc out (DECISIONS D14).
- `ui/theme.py`, the page views, the installer, the test harness (including the
  `os._exit` rule, D16), every document in `docs/` as a template.
- Everything learned in D9: paint with `paintPartTile`, turn on part-in-invalidation.
  In a spreadsheet the "part" is the sheet, so `pdd_paint` must paint the *current sheet*
  (it already asks the engine for the current part) and invalidations for other sheets
  must be ignored (the 5th number in the payload is the part).

## What is new work

- **The grid canvas.** Start from `ui/canvas.py`. Differences:
  - Row and column headers are not in the tiles. The engine supplies their positions
    (`.uno:ViewRowColumnHeaders` through `getCommandValues`); the canvas draws them.
  - There are no page rectangles; the whole sheet area is content.
  - The cell cursor arrives as its own event (`LOK_CALLBACK_CELL_CURSOR`, type 17) and
    the selection as `LOK_CALLBACK_CELL_SELECTION_AREA`; draw both.
  - The sheet is effectively unbounded: size scrollbars from the used area, grow on demand.
- **Formula bar.** The engine reports the current cell's formula
  (`LOK_CALLBACK_CELL_FORMULA`, type 19) and its address (`LOK_CALLBACK_CELL_ADDRESS`).
  Typing in the bar is sent as key events while the cell is in edit mode.
- **Sheet tabs.** `getParts`, `getPartName`, `setPart`; add these to the shim.
- **Toolbar.** Number formats, borders, merge, sort, filter, sum: all `.uno:` commands.
- **Charts and pivot tables** open and display; editing them needs the engine's dialogs,
  which a LibreOfficeKit host does not get for free. Decide early whether to build own
  dialogs or leave them view-only at first.

## Local AI, same rules as Phosphor Docs (D6, D7)

Optional, user-loaded, absent until then. Sensible jobs for a small model in a
spreadsheet: explain a formula in plain words, suggest a formula from a description,
describe what a column of data shows. **The model must never be the calculator:** every
number comes from the engine. A suggested formula is inserted as a formula, so the engine
computes it and the user can read it.

## Name and icon

Not decided. Follow SUITE-PATTERNS.md: two letters, same lettering, a dark sheet variant
(a grid instead of ruled lines would be the obvious sibling of Phosphor Docs' icon).

## First milestone

Open an .xlsx, see the grid with headers, click a cell, type a number and a formula, save.
That is the equivalent of Phosphor Docs 0.0.1 and proves the grid canvas, the only real risk.

## What Phosphor Docs 0.1.2 learned about the engine (2026-12-30)

Every one of these applies to anything built on LibreOfficeKit, the spreadsheet included.

- **Don't set `DisableActiveContent`.** It deletes charts on opening and the .docx (and likely .xlsx)
  writer then crashes. Use the macro settings instead (DECISIONS D49).
- **Don't pass keys through.** The engine has LibreOffice's full keyboard behind your menus, and some
  combinations end the process (Ctrl+W, Ctrl+F4, Ctrl+Shift+M, Ctrl+Shift+O in Writer). Forward typing,
  moving and deleting only, and make every shortcut a menu entry of your own (D50). Calc will have its
  own list of bad keys; don't hunt for them, allow-list.
- **Damaged files make `documentLoad` wait forever** and it can't be interrupted. Check the archive and
  its main XML before loading, and keep a second small process that can offer to stop (D53, D54).
  `opening.py` and `stuck.py` have no Qt-window dependencies beyond the helper's own and can be copied.
- **`sendDialogEvent` doesn't return while its handler has a second dialog open.** Send answers on a
  thread (D56). When closing dialogs yourself, tell the engine about each, newest first, or its modal
  question stays open and the next call ends the process.
- **A notice's buttons come as `okbutton`, `cancelbutton`, `closebutton`,** not `pushbutton`.
- **Typed text longer than one UTF-16 unit** (emoji) must go through `postWindowExtTextInputEvent` (D57).
- **One process per document** keeps a crash to one file (D51). Two processes on one profile work.
- **Run the three sweeps** on every release: all menu entries in each kind of place, all key
  combinations, random mouse. They found everything above in a day.

