# File formats

The goal: every word-processing format in use since 1995 that free software is allowed to
read. All reading and writing is done by the engine's own filters. This page separates what
has been tested from what has not.

## Tested (automated, every run: `tests/test_engine.py`)

Each is opened, edited, saved, reopened and checked.

| format | open | save |
|---|---|---|
| OpenDocument Text (.odt) | yes | yes |
| Word 2007 and later (.docx) | yes | yes |
| Word 97-2003 (.doc) | yes | yes |
| Rich Text (.rtf) | yes | yes |
| Plain text (.txt) | yes | yes |
| PDF | no (see below) | export only |

The test documents are simple (text and basic formatting). Complex real-world files (tables,
tracked changes, footnotes, embedded objects) have not been tested yet.

## Present in the engine, not yet tested with real files

The import filter is included in Phosphor Docs' engine, the Open dialog offers the type, and
LibreOffice has read these for years. Nobody has yet opened real samples in Phosphor Docs.
Documents in these formats are saved as one of the tested formats above.

- Word 6.0 / Word 95 (.doc)
- Word templates (.dot, .dotx)
- WordPerfect (.wpd)
- Microsoft Works (.wps), Microsoft Write (.wri)
- Lotus WordPro (.lwp)
- StarOffice / OpenOffice.org 1.x (.sdw, .sxw)
- AbiWord (.abw), Apple Pages (.pages, older versions), Hangul (.hwp), T602
- Flat OpenDocument (.fodt), HTML (.html)

**Needed from Dennis:** real files from his own archive in as many of these as he has, to
turn this list into tested entries.

## Planned for 0.4, written by Phosphor Docs itself

- Fountain (.fountain): plain-text screenplay format.
- Final Draft (.fdx): import and export.

## Not supported, and why

- **Editing PDF as a document.** The engine's PDF import turns pages into drawings, not
  flowing text. Its module is left out; Phosphor Docs exports PDF only.
- **Formats that need a proprietary converter.** None is shipped (LICENSING.md).
- **Password-protected files.** The engine can open them, but Phosphor Docs has no password
  prompt yet (planned for 0.1), so they cannot be opened. What the user sees when one is tried has not been tested.

## What 0.1.2 learned

- **Charts** inside .docx and .odt files are kept, shown and saved again (tested with a chart the engine
  made itself; a chart from Microsoft Word has not been tried). Phosphor Docs can't make or edit one yet.
- **Plain text** that isn't UTF-8 is read as UTF-16 (by its mark) or Windows-1252 and saved as UTF-8.
- **Damaged files** of the zipped kinds (.docx, .odt) are refused with a reason instead of freezing.
- **Spreadsheets, presentations, PDFs, pictures and archives** are refused by name. The engine could
  open some of them, but into a window built for text.

