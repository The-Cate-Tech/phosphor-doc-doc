# Phosphor Docs and LibreOffice

Plainly: **Phosphor Docs is not a fork of LibreOffice's source code.** It is a new
interface that uses LibreOffice's engine, official and unmodified, as a library. This page
says exactly whose work is whose.

## What is LibreOffice's

Everything that understands documents:

- reading and writing every file format (.odt, .docx, .doc, .rtf, WordPerfect, Works, PDF export)
- laying out text into lines and pages
- fonts, styles, lists, tables, images
- undo and redo
- spell checking (Hunspell and its dictionaries)
- drawing the page into pixels

Phosphor Docs uses the build published by The Document Foundation, checks it against a pinned
SHA-256, and changes none of its files. LibreOffice is free software under the MPL-2.0.
Its source is at https://www.libreoffice.org/download/source-code/ and the exact release
Phosphor Docs uses is named in [THIRD-PARTY.md](../THIRD-PARTY.md).

## What is Phosphor Docs'

- The window, menus, toolbar and status line (`src/phosphor_doc_doc/ui/`).
- The page canvas: a Qt widget that shows the engine's output and passes input back.
  LibreOffice provides one of these for GTK 3; there is none for Qt, so this one is new.
- The C shim (`native/lokshim.c`) between Python and the engine's interface.
- Night sheet and Soft paper: views applied on screen, never to the file.
- The choice of which engine modules to include, the private profile, and the fetch script.
- Planned: the dialogs drawn in our own look from the engine's descriptions (D29), the template
  manager, the screenplay tools, the built-in local model.

## What we do not do

- **We do not patch the engine.** If the engine has a bug, we report it or fix it upstream
  in LibreOffice, where it helps everyone, and we pick it up in a later pinned release.
  We work around it in our own code only when a fix cannot wait, and we say so in
  DECISIONS.md with a link to the upstream report.
- **We do not use LibreOffice's name or logo as our own.** We say "the engine is
  LibreOffice" because it is true and users deserve to know. Phosphor Docs is not affiliated
  with, sponsored by or endorsed by The Document Foundation.
- **We do not hide it.** The About box, the README and this page all say it.

## Why not just use LibreOffice?

If LibreOffice Writer suits you, use it. It is excellent, and Phosphor Docs exists because of it.
Phosphor Docs is for people who want:

- a word processor that installs on RHEL 10 or Rocky 10 without Flatpak or extra repositories, as one download
- the Phosphor suite's dark look and a single uncluttered toolbar
- a guarantee, by construction, that the program never goes online
- (planned) guided screenwriting, and an optional local model that runs on their own computer

## Keeping up with the engine

One release is pinned at a time (DECISIONS D12). Moving to a newer one means: change the
version and SHA-256 in `scripts/fetch_engine.py`, fetch the matching headers into
`native/include/LibreOfficeKit/`, rebuild the shim, run the tests. The move from 24.2 to
26.2 during development is the cautionary tale: the engine changed how it reports changed
areas, and only the on-screen test caught it (D9).
