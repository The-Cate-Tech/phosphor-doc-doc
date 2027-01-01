# Phosphor Docs

A word processor for the Phosphor suite, by Dennis Godowsky (Cate-Tech). It opens like any
traditional word processor, in the Phosphor Modern dark look, with the page you write on set
a gentle step apart from the window so it is easy on the eyes.

**Status: 0.1.3, everyday use.** Write, format, find and replace, tables, pictures, charts kept as they
are, headers and page numbers, footnotes, columns, spelling, printing with an exact preview, safety
copies, several documents at once. Every menu entry, key and mouse action was tried by machine and
what broke was fixed ([CHANGELOG](CHANGELOG.md)). Tested in clean Rocky 10 and Fedora installs, and
0.1.1 on a real Rocky 10 desktop with SELinux enforcing.

**It was called Phosphor Doc-Docs until 0.1.2.** Same program, same settings and files. If you have
`phosphor-doc-doc` installed from the Phosphor repository, your next update puts `phosphor-docs` in
its place by itself, and the old command still works. The full plan is public:
[97 capabilities](docs/CAPABILITIES.md), each with a release, and the [roadmap](docs/ROADMAP.md).

![Phosphor Docs with a table and a picture on the Night sheet](docs/img/night-sheet.png)

![Page Setup](docs/img/page-setup.png)

![The print window, showing the exact PDF that will be printed](docs/img/print.png)

![The right-click menu with spelling suggestions](docs/img/right-click.png)

## What it is

- **A real word processor first.** Styles, fonts, lists, tables, pictures, headers, page setup,
  find and replace, printing, spell check and thesaurus.
- **Opens and saves the formats people actually send you:** OpenDocument (.odt), Word
  (.docx and the older .doc), Rich Text (.rtf), plain text, and PDF export. It also opens
  older formats such as WordPerfect and Microsoft Works through the engine's import filters
  (see the honest list in [docs/FORMATS.md](docs/FORMATS.md)).
- **Built for RHEL 10, Rocky 10 and Fedora, on GNOME, with SELinux enforcing.** RHEL 10 and
  Rocky 10 no longer ship an office suite, so Phosphor Docs brings its own engine.
- **No telemetry, and no update check unless you click one. Nothing leaves your computer,** and we measured it. See [docs/PRIVACY.md](docs/PRIVACY.md).
- **Free software, GPL-3.0-or-later.**

## What makes it different

Phosphor Docs does not reinvent document layout. Its engine is **LibreOffice**, official and
unmodified, which is why a 1997 Word file and a modern .docx both open correctly on day one.
What Phosphor Docs adds is everything around the engine:

- A clean Qt interface in the Phosphor Modern look, in place of
  LibreOffice's own.
- **Night sheet:** the page shown dark with light text while colours keep their hue. It is a
  view only; the file is never changed, and "True white" shows exactly what will print.
- An engine that is private to Phosphor Docs: its own profile folder, no system-wide install, and
  the update-check module left out entirely.
- Planned: a template manager, a guided screenplay mode that teaches the format as you write,
  and a built-in local model that you load and eject yourself, whose edits arrive as tracked
  changes you accept or refuse.

[docs/FORK.md](docs/FORK.md) says exactly what is LibreOffice's work and what is ours.

## Install

**RHEL 10, Rocky 10, AlmaLinux 10.** Add the Phosphor repository once
([how](https://github.com/The-Cate-Tech/phosphor-packages#readme)), then:

    sudo dnf install phosphor-docs

After that it is in Software with the other Phosphor apps, and updates arrive there.

**Fedora, or without the repository.** One file, once 0.1.3 is on the releases page:

    sudo dnf install https://github.com/The-Cate-Tech/phosphor-docs/releases/download/v0.1.3/phosphor-docs-0.1.3-1.el10.x86_64.rpm

If you installed an earlier version with `install.sh`, run `./install.sh --uninstall` in that folder
first. That copy lives in your home folder and would keep opening instead of this one.

The same file serves all of them, and nothing outside the distribution's own repositories is
needed. Remove it with `sudo dnf remove phosphor-docs`.

**AppImage.** Download `Phosphor-Docs-x86_64.AppImage` from the
[releases page](https://github.com/The-Cate-Tech/phosphor-docs/releases), allow it to run
(`chmod +x`), and open it.

Both are large (the engine is a whole office suite's) and complete: nothing is downloaded later.
To check that an install works: `phosphor-docs --selftest`.

**From source,** for yourself only, without `sudo`:

    git clone https://github.com/The-Cate-Tech/phosphor-docs
    cd phosphor-docs
    ./install.sh

Needs Python 3.10 or newer and `gcc`. `./install.sh --uninstall` removes it again. Building the
packages yourself is in [packaging/README.md](packaging/README.md).

## AI assistance

The code, documents, designs and icon of Phosphor Docs were written with Claude (Anthropic), to Dennis
Godowsky's design and decisions. The bug pass of 0.1.2 and the renaming in 0.1.3 were done with Claude Fable 5.2;
earlier commits did not record which Claude model. The tests in [docs/TESTING.md](docs/TESTING.md) were run by Claude in containers
unless that page says a person ran them. Phosphor Docs contains no AI model.

## Documentation

| | |
|---|---|
| [docs/CAPABILITIES.md](docs/CAPABILITIES.md) | Everything it will do, item by item, and when |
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
