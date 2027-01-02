# Changelog

Until 0.1.2 this program was called Phosphor Doc-Docs. The entries below 0.1.3 use that name.

## Unreleased

**A correction to what 0.1.3 says about 0.1.2.** Text only. It is right here now; the copy inside the
package follows with the next version.

- The 0.1.3 package, its entry in the software stores and its release notes say that 0.1.2 was never
  published, and that 0.1.3 is the first published version with the bug pass. That is wrong. 0.1.2
  was published on 2027-01-01 under the old name, about forty minutes before 0.1.3. The program
  itself is as those notes describe it.

**No computer's own name in these pages.** Text and one new test; the program is unchanged.

- The notes here used to call the computer that builds the releases by its own name. They now say
  "the workstation" (the suite's rule of 2027-01-01, DECISIONS D67). A new test fails on a pasted
  terminal prompt, home folder or network name, so one can't come in unnoticed.

## 0.1.3 (2027-01-01), Phosphor Docs

**The program has a new name: Phosphor Docs.** "Doc-Docs" confused people. Nothing else about it
changed, and nothing of yours moves.

- **Updating:** if you have `phosphor-doc-doc` from the Phosphor repository, the next update installs
  `phosphor-docs` in its place by itself, in Software or with `sudo dnf upgrade`.
- **What stays:** your settings, recent files and safety copies (their folders keep the old name on
  purpose), the entry in your menu and anything you pinned, and the command `phosphor-doc-doc`, which
  other Phosphor apps use to open a document here. The new command is `phosphor-docs`.
- **What moved:** the project's page is now https://github.com/The-Cate-Tech/phosphor-docs. Old links
  are passed on by GitHub. The AppImage is now `Phosphor-Docs-x86_64.AppImage`; a 0.1.1 AppImage
  can't find it by itself, so download it once by hand.
- **If you have 0.1.2:** its Help > Check for Updates looks for the old package name, so it says you
  have the newest version while this one is waiting. Software, Discover and `sudo dnf upgrade` are
  not affected and bring 0.1.3 by themselves. From 0.1.3 on the button is right again.
- The package no longer carries the name of the computer it was built on.
- The store listing and the package description said "no update check". Since 0.1.2 there is one,
  when you click Help > Check for Updates, and now they say so.

## 0.1.2 (2026-12-30), the bug pass

Every menu entry, every key and the mouse were tried by machine, in seven kinds of place in a document.
What that found is fixed here. docs/TESTING.md has the detail, and what was not tested.

**Fixed: things that lost work**

- **Charts.** 0.1.1 removed every chart from a document as it opened, without a word. Saving as .docx then
  crashed the program, and saving as .odt wrote the file without the chart. Charts now stay, and save.
- **Keys that ended the program.** Ctrl+W, Ctrl+F4, Ctrl+Shift+M and Ctrl+Shift+O closed Doc-Docs on the
  spot, unsaved work and all. Ctrl+W now closes the window and asks first.
- **Keys that did things nobody asked for.** The engine had its own shortcuts behind ours: some opened
  windows of LibreOffice's, some put comments or formula objects into the text, some left the keyboard
  dead. Only typing, moving and deleting reach the engine now; every other shortcut is one of ours, and
  Help > Keyboard Shortcuts lists them all.
- **Damaged files froze the program for good.** A cut-off .docx, a .zip that isn't a document, or a file of
  raw bytes made the engine wait forever. Doc-Docs now looks a file over first and says in plain words why
  it can't be opened. If the engine still takes too long, a small window offers to stop.
- **The Spelling window froze the program** when you corrected the last mistake. It also had no OK button
  on its closing note; neither did any other notice from the engine.
- **The same file in two windows.** Each window saved over the other. Now the window that has the file
  comes forward instead, and a save says so if the file changed on disk since it was opened.
- **A failed save says why** (no room, no permission, no such place) instead of only "couldn't save".
  If only the folder has gone, it is made again and the work is saved.
- **Saving in another format** (.docx, .doc, .rtf, .txt) first writes a safety copy, so a crash in the
  engine's writer can't cost the work.

**Fixed: everyday things**

- Emoji and other characters outside the basic set typed as boxes. Input methods (accents by dead key,
  Chinese, Japanese, Korean) now reach the page as you compose them.
- Text files that aren't UTF-8 opened as garbage. They are now read as what they are, and Doc-Docs says so.
- Redo also answers to Ctrl+Shift+Z. Ctrl+1, 2 and 5 set line spacing; before, they turned the paragraph
  into a heading.
- In a narrow window the buttons that don't fit were behind a "more" button nobody could see. It shows now.
- Arrows and close marks in windows are drawn pictures. On Rocky's standard font some showed as boxes.
- The line after a heading had a different gap and line height from Body. A new document's Title and
  headings use one family of type, in sizes that step down evenly.
- American spelling throughout: Center, Color.

**Found by the first build on the workstation (2026-12-31)**

- The tests ended without a report on a fast machine. Closing a document could run at the same moment as
  an answer to one of its dialogs. Closing now waits for the answer (D62). A test run that ends badly now
  says which test was running and what the engine last said.

**New**

- **File > Open Recent,** the last twelve files. Settings can turn it off, which also empties it.
- **Several documents:** New and Open give each document its own window. One window in trouble does not
  take the others with it. Open can take several files at once, and you can drop files on the page.
- **Tools > Spelling** (F7) goes through the document mistake by mistake.
- **Insert > Footnote and Endnote, Layout > Columns, Edit > Go to Page** (Ctrl+G).
- **Help > Keyboard Shortcuts** (Ctrl+/), **Report a Problem**, and **Check for Updates**, which asks this
  computer's own update service (the one behind Software), only when you click it.
- The bottom bar says which version you have.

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
