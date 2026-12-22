# Changelog

## 0.0.3 (2026-12-22), pre-alpha

- **RPM for RHEL 10, Rocky 10 and Fedora.** One file for both, with its own engine; no extra
  repository needed.
- **AppImage,** one file, nothing to install.
- `phosphor-doc-doc --selftest` checks that an installed copy opens, types, formats, saves and
  reopens every format. `--version` and `--help` work too.
- The plan is published: 97 capabilities, each with a release (docs/CAPABILITIES.md), and a new
  roadmap.

## 0.0.2 (2026-12-22), pre-alpha

- **Right-click menu:** Cut, Copy, Paste, Paste Without Formatting, Delete, Select All. On a
  misspelled word it starts with the suggested spellings, Ignore All and Add to Dictionary.
  The Menu key and Shift+F10 open it too.
- **Cut, Copy and Paste are visible:** toolbar buttons, and shortcuts shown in the Edit menu.
  They now also work while a toolbar box has the focus. Shift+Delete, Ctrl+Insert,
  Shift+Insert and Ctrl+Shift+V work as well.
- Fixed: selecting more than about 20 lines highlighted only some of them. Engine events were
  cut off at 512 bytes.
- The name shown is now Phosphor Doc-Docs, with a new "Docs" icon (DECISIONS D25).
  The command is still `phosphor-doc-doc`.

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
