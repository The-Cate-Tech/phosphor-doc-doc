# Phosphor Doc-Docs

A word processor for the Phosphor suite, by Dennis Godowsky (Cate-Tech). It opens like any
traditional word processor, in the Phosphor Modern dark look, with the page you write on set
a gentle step apart from the window so it is easy on the eyes.

**Status: pre-alpha (0.0.2).** The foundation works and is tested: open, type, format, copy
and paste, spell check with suggestions, save and export. Templates, the screenplay tools and the optional local AI are not
built yet. See [docs/ROADMAP.md](docs/ROADMAP.md) for what is done and what is next.

![Phosphor Doc-Docs with the Night sheet](docs/img/night-sheet.png)

![The right-click menu with spelling suggestions](docs/img/right-click.png)

## What it is

- **A real word processor first.** Styles, fonts, lists, alignment, undo, spell check as you
  type, page and word count, zoom.
- **Opens and saves the formats people actually send you:** OpenDocument (.odt), Word
  (.docx and the older .doc), Rich Text (.rtf), plain text, and PDF export. It also opens
  older formats such as WordPerfect and Microsoft Works through the engine's import filters
  (see the honest list in [docs/FORMATS.md](docs/FORMATS.md)).
- **Built for RHEL, Rocky and Fedora, tested on Rocky Linux 10.** RHEL 10 and Rocky 10 no
  longer ship an office suite, so Doc-Docs brings its own engine. Debian and Arch are targets.
- **No telemetry. No network code. No update checks.** See [docs/PRIVACY.md](docs/PRIVACY.md).
- **Free software, GPL-3.0-or-later.**

## What makes it different

Doc-Docs does not reinvent document layout. Its engine is **LibreOffice**, official and
unmodified, which is why a 1997 Word file and a modern .docx both open correctly on day one.
What Doc-Docs adds is everything around the engine:

- A clean, single-toolbar Qt interface in the Phosphor Modern look, in place of
  LibreOffice's own.
- **Night sheet:** the page shown dark with light text while colours keep their hue. It is a
  view only; the file is never changed, and "True white" shows exactly what will print.
- An engine that is private to Doc-Docs: its own profile folder, no system-wide install, and
  the update-check module left out entirely.
- Planned: a template manager, a guided screenplay mode that teaches the format as you
  write, and an optional local AI plug-in that only exists if you load a model yourself.

[docs/FORK.md](docs/FORK.md) says exactly what is LibreOffice's work and what is ours.

## Install from source

    git clone https://github.com/The-Cate-Tech/phosphor-doc-doc
    cd phosphor-doc-doc
    ./install.sh

Needs Python 3.10 or newer and `gcc`. Nothing is installed system-wide and `sudo` is never
used. The installer downloads the engine (about 210 MB, checked against a pinned SHA-256)
and PySide6 from PyPI. `./install.sh --uninstall` removes it again.

AppImage, tarball and Flatpak packages are planned; see [packaging/README.md](packaging/README.md).

## Documentation

| | |
|---|---|
| [docs/DECISIONS.md](docs/DECISIONS.md) | Every design decision, and why |
| [docs/FORK.md](docs/FORK.md) | Our relationship to LibreOffice |
| [docs/LICENSING.md](docs/LICENSING.md), [THIRD-PARTY.md](THIRD-PARTY.md) | Licences of everything used |
| [docs/PRIVACY.md](docs/PRIVACY.md) | What the program does and does not do with your data |
| [docs/FORMATS.md](docs/FORMATS.md) | File formats: tested, untested, unsupported |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | How the parts fit together |
| [docs/ROADMAP.md](docs/ROADMAP.md) | Done, next, later |
| [docs/TESTING.md](docs/TESTING.md) | How it is tested, and what has not been tested |
| [docs/handoff/](docs/handoff/) | Notes for building the spreadsheet, calculator and other suite apps on the same base |

## Licence

Copyright (C) 2026 Dennis Godowsky. GPL-3.0-or-later; see [LICENSE](LICENSE). The names and
logo are covered by [TRADEMARKS.md](TRADEMARKS.md), not by the GPL.
