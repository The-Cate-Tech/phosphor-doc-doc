# Changelog

## 0.0.1 (2026-12-18), pre-alpha, not released

The foundation, built and tested in a development workspace. Not yet run on Rocky Linux 10.

- The document engine is LibreOffice 26.2.7, official and unmodified, driven through
  LibreOfficeKit by a small C shim (`native/lokshim.c`).
- A Qt page canvas that paints the engine's output and passes typing and mouse input back.
- One window: menu bar, one toolbar (undo/redo, paragraph style, font, size, bold, italic,
  underline, alignment, lists), status line (page, word count, zoom).
- Open and save .odt, .docx, .doc, .rtf, .txt; export PDF. Other formats open through the
  engine's import filters and are saved as one of the above.
- Spell check as you type (Hunspell, inside the engine), on by default.
- Three page views: Night sheet (default), Soft paper, True white. None changes the file.
- Bundled fonts: Inter and Courier Prime, added to the fonts the engine carries.
- `install.sh`: per-user install from source, no sudo; `scripts/fetch_engine.py` fetches and
  verifies the engine.
- Icon: a Phosphor Modern dark sheet with ruled lines and "Pd".

Known limits are listed in docs/ROADMAP.md under "Known limits in 0.0.1".
