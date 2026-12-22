# Capabilities

Dennis's inventory of what people really need from a word processor (2026-12-22), every item
kept in his words and numbered, with the release that brings it. The list names no other product
on purpose. [ROADMAP.md](ROADMAP.md) says what each release is for.

**Release** is when the item is finished; the note says what arrives sooner. **How** is one of:

- **works now, all or part:** in Doc-Docs today. If a release is given, that release adds the rest.
- **engine proven:** tried on 2026-12-22 through Doc-Docs' own engine layer and it worked; it needs
  a button or a panel.
- **engine dialog:** the engine describes its own dialog as data and Doc-Docs draws it (D29).
- **engine, to be tried:** the engine is known to do it; not yet tried from Doc-Docs.
- **ours to build:** the engine does not do it, or not well enough.

| release | items finished in it |
|---|---|
| done | 10 |
| 0.1 Everyday | 37 |
| 0.2 Layout | 28 |
| 0.3 Review and model | 9 |
| 0.4 Templates and screenplay | 1 |
| 0.5 Office and automation | 11 |
| 1.0 | 1 |
| **total** | **97** |

## Interface and Workspace

| # | what | release | how | note |
|---|---|---|---|---|
| 1 | Window title showing filename and basic status | done | works now, all or part | File name, and a dot when there are unsaved changes |
| 2 | Customizable quick-access bar for frequent actions (save, undo, redo, repeat) | 0.2 | ours to build | Starts as today's toolbar; you choose what is on it |
| 3 | Main command area that can be collapsed, expanded, rearranged, or extended with custom groups | 0.2 | ours to build | The single toolbar stays the default (D2). Extra groups are there to switch on, not in the way |
| 4 | Ability to hide unused command groups and create personal ones | 0.2 | ours to build | With 2 and 3 |
| 5 | Find and replace text; navigate by headings or pages | 0.1 | engine proven | Find and replace in 0.1; going to a heading or page arrives with the navigation pane (11) |
| 6 | Status bar showing page number, word/character count, language, proofing status, and zoom | 0.1 | works now, all or part | Page, words and zoom are done; character count, language and proofing status to add |
| 7 | Zoom slider and presets (page width, one page, multiple pages) | 0.1 | works now, all or part | Slider done; page width, one page and several pages to add |
| 8 | Visible page boundaries and working area | done | works now, all or part | Pages have visible edges on the dark window |
| 9 | Horizontal and vertical rulers with draggable markers for first-line indent, hanging indent, left/right indents, and tab stops | 0.2 | ours to build | Drawn by the canvas; the engine moves the text |
| 10 | Multiple document views: print layout, reading, web-style, outline, and draft | 0.2 | ours to build | Print layout is what exists today. Reading and draft in 0.2; outline comes with the navigation pane; web-style last |
| 11 | Navigation pane for headings and structure | 0.2 | ours to build | Headings from the engine, click to jump, drag to reorder later |
| 12 | Gridlines and formatting marks (paragraph marks, spaces, tabs) that can be toggled | 0.1 | engine, to be tried | Formatting marks in 0.1; gridlines in 0.2 |
| 13 | Ability to open multiple windows, arrange them, split a view, or view documents side-by-side with optional synchronized scrolling | 0.2 | engine, to be tried | Several windows first, then split view and side by side with linked scrolling |
| 14 | Reading aids such as immersive reader modes and text-to-speech | 0.3 | ours to build | Reading view in 0.2. Read aloud uses the suite's own offline voices, never an online one |

## File Creation, Opening, and Saving

| # | what | release | how | note |
|---|---|---|---|---|
| 15 | Create blank documents or start from templates (built-in or custom) | 0.4 | ours to build | Blank documents work now; templates are ordinary files in a folder, so you can add your own |
| 16 | Open documents from local drives, network locations, and removable media | done | works now, all or part | Anything the desktop has mounted, network drives included |
| 17 | Support for modern document formats, older legacy formats, macro-enabled documents, templates, rich-text, plain text, and open standard formats | 1.0 | works now, all or part | Everyday formats done and tested. Older ones open but need real files to test. Macro files open with macros off |
| 18 | Export to PDF and other fixed or interchange formats | 0.1 | works now, all or part | PDF done; PDF options (pages, PDF/A, tagged) to add. HTML after that |
| 19 | Save As with choice of local folder, drive, and format | done | works now, all or part |  |
| 20 | Configure default save location and auto-recovery interval | 0.1 | ours to build | In a small Settings window |
| 21 | Recover unsaved or crashed documents | 0.1 | ours to build | A safety copy is written while you work and offered back after a crash |
| 22 | Document properties (author, title, dates, statistics) | 0.1 | engine dialog |  |
| 23 | Inspect document to locate and remove hidden information | 0.3 | ours to build | Lists author, comments, tracked changes and hidden text, and removes what you tick |
| 24 | Compatibility and accessibility checkers | 0.3 | engine, to be tried | The engine has an accessibility check; the compatibility check is ours |
| 25 | Password protection and editing/formatting restrictions | 0.1 | engine, to be tried | Opening protected files in 0.1; setting a password and restricting edits in 0.3 |

## Printing

| # | what | release | how | note |
|---|---|---|---|---|
| 26 | Print preview | 0.1 | ours to build | The preview is the exact PDF that will be printed |
| 27 | Select printer and number of copies | 0.1 | ours to build |  |
| 28 | Print entire document, current page, selected pages, or custom ranges | 0.1 | ours to build |  |
| 29 | Single-sided or double-sided, collated or uncollated | 0.1 | ours to build |  |
| 30 | Paper size, orientation (portrait/landscape), and pages-per-sheet | 0.1 | ours to build |  |
| 31 | Scaling options and access to printer-specific properties | 0.1 | ours to build | Through the desktop's own print window |

## Text and Paragraph Formatting

| # | what | release | how | note |
|---|---|---|---|---|
| 32 | Cut, copy, paste with options to keep source formatting, merge formatting, or paste as plain text | 0.1 | works now, all or part | Works inside Doc-Docs today; keeping the look of text from other programs is new work (replaces D17) |
| 33 | Format painter to copy formatting | 0.1 | engine, to be tried |  |
| 34 | Font family, size, bold, italic, underline (with styles and colors), strikethrough, subscript, superscript | 0.1 | works now, all or part | Font, size, bold, italic, underline done; the rest are buttons and one dialog |
| 35 | Change case, small caps, all caps, hidden text, character spacing (expanded/condensed), scaling | 0.1 | engine dialog |  |
| 36 | Text effects, highlighting, font color, clear formatting | 0.1 | engine proven | Highlight proven; the rest through the Character dialog |
| 37 | Paragraph alignment (left, center, right, justify) | done | works now, all or part |  |
| 38 | Bulleted, numbered, and multilevel lists | 0.1 | works now, all or part | Bullets and numbers done; multilevel lists to add |
| 39 | Increase/decrease indent | 0.1 | engine, to be tried |  |
| 40 | Line spacing and paragraph spacing (before/after), including exact and multiple values | 0.1 | engine proven |  |
| 41 | Shading and borders with detailed settings | 0.1 | engine dialog |  |
| 42 | Widow/orphan control, keep with next, keep lines together, page break before | 0.1 | engine dialog | All four are in the Paragraph dialog |
| 43 | Sort paragraphs or lists | 0.2 | engine dialog |  |

## Styles

| # | what | release | how | note |
|---|---|---|---|---|
| 44 | Built-in styles for normal text, multiple heading levels, title, subtitle, quotes, and lists | done | works now, all or part |  |
| 45 | Create, modify, and save custom styles | 0.2 | engine dialog |  |
| 46 | Apply style sets for consistent document appearance | 0.2 | ours to build | The engine has no style sets of its own; ours are small style files |
| 47 | Update styles based on selected text | 0.2 | engine, to be tried |  |

## Page Geometry and Layout

| # | what | release | how | note |
|---|---|---|---|---|
| 48 | Margin presets and exact custom margins (top, bottom, left, right) | 0.1 | engine dialog |  |
| 49 | Gutter margins and mirror margins for bound documents | 0.2 | engine dialog |  |
| 50 | Different margins per section | 0.2 | engine, to be tried | Sections are built on page styles |
| 51 | Page orientation and mixed orientations via sections | 0.2 | engine proven | Landscape proven for a whole document |
| 52 | Standard and custom paper sizes | 0.1 | engine proven |  |
| 53 | Columns: one, two, three, or more; unequal widths; spacing; optional lines; column breaks | 0.2 | engine dialog |  |
| 54 | Manual and automatic page breaks | 0.1 | engine proven |  |
| 55 | Section breaks (next page, continuous, even page, odd page) | 0.2 | engine, to be tried |  |
| 56 | Precise indentation via dialog or ruler | 0.1 | engine dialog | Dialog in 0.1, ruler in 0.2 |
| 57 | Automatic and manual hyphenation with exception lists | 0.2 | engine dialog |  |
| 58 | Object positioning, text wrapping, layering (bring forward/send backward), alignment, grouping, and rotation | 0.2 | engine, to be tried |  |
| 59 | Selection pane to manage objects | 0.2 | ours to build |  |

## Insertion of Content

| # | what | release | how | note |
|---|---|---|---|---|
| 60 | Cover pages, blank pages, and page breaks | 0.1 | engine proven | Breaks and blank pages in 0.1; cover pages are templates, so 0.4 |
| 61 | Tables: specify rows and columns or draw; merge/split cells; insert/delete rows and columns; adjust sizes; AutoFit; cell alignment and margins; text direction; borders, shading, and styles; repeating header rows; sorting; convert text to table and vice versa; simple formulas; embed external table data | 0.1 | engine proven | Insert, rows and columns, merge and split, borders and header rows in 0.1. Drawing a table, styles, sorting, conversion and formulas in 0.2. Outside data needs the engine's Calc module, decided with the spreadsheet app |
| 62 | Pictures: insert from local files, resize, crop, rotate, wrap text, basic corrections and effects, borders, styles, compress, alternative text | 0.1 | engine, to be tried | Insert, resize, wrap and alternative text in 0.1; crop, corrections, borders and compress in 0.2 |
| 63 | Shapes, icons, diagrams, charts, and screenshots/screen clippings | 0.2 | engine, to be tried | Shapes in 0.2. Charts need the Calc module. Screenshots come from Phosphor Shot. Diagrams last |
| 64 | Text boxes, decorative text, drop caps, reusable content blocks, fields (date, document properties, etc.), signature lines, and date/time | 0.2 | engine, to be tried | Date and time in 0.1; reusable blocks with templates in 0.4 |
| 65 | Headers and footers with options for different first page and different odd/even pages; link or unlink across sections; custom page numbering and restarts | 0.1 | engine proven | Header, footer and page numbers in 0.1; first page, odd and even, and per section in 0.2 |
| 66 | Special characters, mathematical symbols, and equations | 0.1 | engine, to be tried | Special characters in 0.1; equations in 0.2 (the engine's Math module is already inside) |

## Document Appearance

| # | what | release | how | note |
|---|---|---|---|---|
| 67 | Coordinated themes (fonts, colors, effects) | 0.2 | ours to build | The document's own theme. The Phosphor look of the window is separate and never saved into the file (D4) |
| 68 | Style sets and paragraph-spacing presets | 0.2 | ours to build | With 46 |
| 69 | Watermarks (text or picture), page color, and page borders | 0.2 | engine dialog |  |

## Reference Tools

| # | what | release | how | note |
|---|---|---|---|---|
| 70 | Automatic or manual tables of contents with heading-level control and update options | 0.2 | engine dialog |  |
| 71 | Footnotes and endnotes with numbering, restart, and conversion options | 0.2 | engine proven | Footnotes proven; endnotes and options through the engine's dialog |
| 72 | Citations, source management, bibliographies, and common citation styles | 0.5 | ours to build | The engine's own bibliography is basic. A separate, free citation processor is to be evaluated |
| 73 | Captions for figures and tables; cross-references | 0.2 | engine dialog |  |
| 74 | Indexes and tables of authorities | 0.5 | engine dialog | Indexes are in the engine. It has no true table of authorities; a custom index is the nearest, and we will say so |

## Mailings and Personalization

| # | what | release | how | note |
|---|---|---|---|---|
| 75 | Mail merge for letters, labels, envelopes, and bulk messages | 0.5 | ours to build | Letters, labels and envelopes as files or print. Bulk e-mail would need network code, so Doc-Docs makes the messages and your mail program sends them |
| 76 | Data sources from spreadsheets, databases, or contact lists | 0.5 | ours to build | Spreadsheet and CSV files and contact cards (.vcf) first; databases later if anyone needs them |
| 77 | Address blocks, greeting lines, filtering, sorting, and preview | 0.5 | ours to build |  |
| 78 | Envelope and label tools with vendor product codes and custom sizes | 0.5 | engine dialog |  |

## Review and Collaboration (Local)

| # | what | release | how | note |
|---|---|---|---|---|
| 79 | Spelling, grammar, thesaurus, word count, custom dictionaries, and AutoCorrect | 0.3 | works now, all or part | Spelling, word count and your own words done. Thesaurus and AutoCorrect in 0.2. Grammar in 0.3: the engine has none for English, so this is a free offline checker (to be evaluated) plus the model |
| 80 | Track changes: enable/disable, view insertions/deletions, accept or reject individually or all, navigate by author | 0.3 | engine proven | Turning on, inserting, deleting and accept all proven |
| 81 | Comments: insert, reply, resolve, delete, navigate | 0.3 | engine proven |  |
| 82 | Compare and combine document versions | 0.3 | engine, to be tried |  |
| 83 | Restrict editing and formatting with permissions or passwords | 0.3 | engine, to be tried | With 25 |

## Automation

| # | what | release | how | note |
|---|---|---|---|---|
| 84 | Record and run macros | 0.5 | engine, to be tried | Off until you turn it on |
| 85 | Scripting for custom automation and user forms | 0.5 | engine, to be tried | Scripts run only from places you have trusted |
| 86 | Content controls (check boxes, drop-downs, date pickers, text controls) | 0.5 | engine, to be tried |  |
| 87 | Add-ins and custom templates | 0.5 | ours to build | Templates in 0.4. Add-ins last: each one is somebody else's code inside your documents |

## Keyboard Productivity

| # | what | release | how | note |
|---|---|---|---|---|
| 88 | Standard shortcuts for new, open, save, print, cut/copy/paste, undo/redo, select all, bold/italic/underline, find/replace, alignment, page break, and more | 0.1 | works now, all or part | New, open, save, cut, copy, paste, undo, select all, bold, italic, underline and alignment done |
| 89 | Customizable shortcuts | 0.2 | ours to build |  |
| 90 | Predictable keyboard-driven workflow without browser interference | done | works now, all or part | It is a desktop program, not a web page |

## Local Control, Security, and Offline Use

| # | what | release | how | note |
|---|---|---|---|---|
| 91 | Save exclusively to local or network drives under the user’s control | done | works now, all or part |  |
| 92 | No requirement to store documents online to edit them | done | works now, all or part |  |
| 93 | File-system permissions, encryption of drives, and local backup systems | done | works now, all or part | Your files are ordinary files. SELinux, disk encryption and your backups cover them like any others |
| 94 | Password protection and editing restrictions | 0.3 | engine, to be tried | Same as 25 and 83 |
| 95 | Control over macro security | 0.5 | ours to build | Macros never run by themselves, at any version |
| 96 | Full create/edit/format/print/save capability without an internet connection | 0.1 | works now, all or part | Everything but printing works offline today |
| 97 | Auto-recovery of local work | 0.1 | ours to build | Same as 21 |

## Beyond the list

Already decided for Doc-Docs, in addition to the above:

- **Night sheet, Soft paper and True white** views in the Phosphor Modern look: done (D3).
- **A local model built in,** loaded and ejected by you: 0.3 (D28).
- **Template manager,** from letters and résumés to stage plays: 0.4.
- **Screenplay mode** with a guided scene builder, automatic formatting, a teaching sidebar,
  Fountain and Final Draft files, and highlighting of missing or incomplete parts: 0.4.
- **Notes hands over to Doc-Docs:** "Open as a document" in Phosphor Notes sends an .odt here.
