# What every Phosphor app shares

Taken from Phosphor, Phosphor Photo, Phosphor Burn and Phosphor Docs as they stand in December 2026.

## Rules that do not bend

- **GPL-3.0-or-later**, copyright Dennis Godowsky personally. Names and logos are trademarks,
  not covered by the GPL (copy `TRADEMARKS.md`).
- **No telemetry, no network code, no update checks.** Add a test like
  `tests/test_no_network.py`.
- **AI is optional and user-loaded.** No model ships. The app is complete without one.
- **Built for RHEL/Rocky/Fedora first, tested on Rocky Linux 10;** Debian and Arch are targets.
- **Why, not only what.** Every decision goes in `docs/DECISIONS.md` with its reason and a
  number. Forks and borrowed engines are stated openly (`docs/FORK.md` here).
- **Licences are read before a dependency is added,** and listed in `THIRD-PARTY.md` with
  version, licence and source.
- **Never claim what was not tested.** `docs/TESTING.md` lists what has not been tested.

## Repository shape

    LICENSE  README.md  CHANGELOG.md  CONTRIBUTING.md  THIRD-PARTY.md  TRADEMARKS.md
    pyproject.toml  install.sh  pytest.ini
    data/        icon (.svg), .desktop file
    docs/        DECISIONS, LICENSING, PRIVACY, ROADMAP, TESTING, ...
    src/<pkg>/   the program;  ui/theme.py holds every colour
    tests/
    scripts/     build and fetch scripts
    packaging/   AppImage, tarball, Flatpak

Every source file starts with the SPDX line and the copyright line.

## Stack

Python 3.10+, PySide6-Essentials (Qt 6, LGPL), QtAwesome with Phosphor Icons (`ph.` names,
checked by a test). Per-user install into `~/.local/share/<app>/venv`, launcher in
`~/.local/bin`, never sudo.

## The Phosphor Modern look

All colours live in `ui/theme.py`; copy it. The tokens, unchanged across the suite:

| token | value | use |
|---|---|---|
| PANEL_BG | #0d0f13 | window |
| PANEL_FACE | #171a21 | menus, raised surfaces |
| PANEL_EDGE | #262b35 | hairlines |
| VIEW_BG | #111318 | the work area behind content |
| STATUS_BG | #0b0d10 | toolbar, menu bar, status line |
| LABEL / DIM / DISABLED | #c4c9d4 / #737b8a / #4b515d | text |
| ACCENT / SELECT_BG | #8ab4ff / #24314a | focus, selection, checked buttons |
| GREEN / AMBER / RED | #4ade80 / #f2b25c / #f26b6b | status only |

Interface font: Inter. Layout: one or two rows of buttons, one status line, no ribbons, no side panels
that cannot be closed. If a control is not needed most days, it lives in a menu.

Content that is naturally light (a page, a sheet of cells) gets Phosphor Docs' three views:
dark by default with the true view one click away, and the view never saved into the file
(DECISIONS D3, D4). `ui/canvas.py::_flip_lightness` is the hue-keeping flip.

## Icons

256×256 SVG, plain shapes only (no filters or patterns, so Qt, KDE, GNOME and browsers draw
it alike). Two letters in rounded stroked lettering, phosphor green `#33ff8a` with a soft
glow built from wider, fainter strokes underneath; an amber "power light" dot bottom right.
Photo and Burn use the CRT bezel; Phosphor Docs uses a dark sheet. Ship a simplified variant for
48 px and below.

## Other PC necessities

Dennis wants the suite to cover everyday PC needs. Not yet chosen or ordered; candidates
that fit the same base are a presentation app (same engine, Impress module), a PDF viewer,
a plain notes editor and an image viewer. Ask before starting any of them.

## Added 2026-12-22

- **Packages:** RPM and AppImage first, from one shared bundle (DECISIONS D32). The scripts here
  can be copied as they are by any app on the same engine.
- **Engine dialogs come as data** and can be drawn in the suite's look (D29). The spreadsheet and
  the presentation app need the same renderer, so it should be written to be shared.
- **The local model** follows Phosphor Notes: Load model, Eject, proposals only (D28).
