# Changelog

## 0.1.1 (2026-12-22)

- The font box is now a real drop-down: click anywhere on it to see the fonts, each in its own letters.
- New documents start at 12 points instead of 11.
- The font and size boxes show the right values about a second after a file opens, not only
  after the first key.
- The engine stays offline on computers with a `NO_PROXY` setting too. Before, opening or pasting a web
  page there could fetch its pictures from the addresses on that list.
- The listing in software stores has a shorter summary, brand colours and a clearer caption.
- If you ever installed with `install.sh`, remove that copy first: `./install.sh --uninstall`. It
  hides the packaged one.

This is the first published version of 0.1. It includes everything under 0.1.0 below.

## 0.1.0 (2026-12-22), Everyday

The first version meant for daily work. All 37 capabilities planned for 0.1 are in.

- **Real settings windows.** Character, Paragraph, Page Setup, Table and Picture Properties, Lists,
  Special Characters, Links, Properties, Word Count and Thesaurus, drawn in the Phosphor look.
- **Find and replace,** in a strip under the toolbar: match case, whole words, find all.
- **Printing** with a preview of the exact PDF the printer gets: page ranges, copies, both sides,
  paper, pages per sheet, scaling, and your printer's own options.
- **Tables:** pick a size on a grid; rows, columns, merge, split; drag borders; repeat the heading row.
- **Pictures:** insert, drag to move or resize, wrap text around them, describe them for screen readers.
- **Pages:** margins, paper size, orientation, page breaks, headers, footers and page numbers.
- **Text:** colour, highlight, strikethrough, superscript, subscript, case, line spacing, indents,
  list levels, copy formatting, clear formatting, formatting marks.
- **Safety copies** every two minutes while you work, offered back after a crash.
- **Pasting** keeps the look from other programs, matches this document, or drops everything; your choice.
- **Password-protected files** open. PDF export can set a password, pick pages, and make PDF/A.
- Page width, whole page, and several pages side by side.
- A Settings window: your name, where new files go, safety copies, page view, spelling.
- **Privacy, measured.** The engine used to fetch web pictures when you pasted from a page, and a
  web page's stylesheet when you opened an .html file. Both are blocked, and every way we tried now
  stays on this computer (docs/PRIVACY.md).
- Fixed: the licence overview inside the 0.0.3 packages named another Phosphor app. 0.0.3 was never
  published; this release replaces it.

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
