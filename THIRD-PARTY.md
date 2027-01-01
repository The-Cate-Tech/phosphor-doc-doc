# Third-party software and fonts

Phosphor Docs is GPL-3.0-or-later ([LICENSE](LICENSE)). It stands on the work below. Each
part keeps its own licence, and each is compatible with Phosphor Docs'.
[docs/LICENSING.md](docs/LICENSING.md) explains the reasoning. This is a careful reading,
not legal advice.

## The document engine (fetched, never committed to this repository)

| part | version | licence | source |
|---|---|---|---|
| LibreOffice, official build by The Document Foundation, unmodified | 26.2.7 (build 26.2.7.3) | MPL-2.0, with third-party parts under their own licences | https://download.documentfoundation.org/libreoffice/stable/26.2.7/ ; source https://download.documentfoundation.org/libreoffice/src/26.2.7/ |

`scripts/fetch_engine.py` downloads it, checks the SHA-256 pinned in the script, and unpacks
the modules Phosphor Docs uses. The engine's own `LICENSE`, `LICENSE.html`, `NOTICE` and
`CREDITS.fodt` are kept beside it; they list every library and font inside it. That includes
the fonts it carries (Carlito, Caladea, Liberation, DejaVu, Noto and others) and its English
spelling dictionaries (`share/extensions/dict-en`, licences in the README files there).

## In this repository

| part | version | licence | source |
|---|---|---|---|
| LibreOfficeKit headers (`native/include/LibreOfficeKit/`), unmodified | tag libreoffice-26.2.7.3 | MPL-2.0 | https://github.com/LibreOffice/core/tree/libreoffice-26.2.7.3/include/LibreOfficeKit |
| Inter (`src/phosphor_doc_doc/fontfiles/Inter-*.ttf`): Regular, Italic, Bold, Bold Italic, SemiBold | 4.1 | SIL OFL 1.1 (`Inter-OFL.txt`) | https://github.com/rsms/inter/releases/tag/v4.1 |
| Courier Prime (`fontfiles/CourierPrime-*.ttf`): Regular, Italic, Bold, Bold Italic | 3.018 | SIL OFL 1.1 (`CourierPrime-OFL.txt`) | https://github.com/google/fonts/tree/main/ofl/courierprime |

## Inside the RPM and the AppImage

Pinned by SHA-256 in `packaging/bundle-requirements.txt` and `scripts/pins.sh`. An install from
source takes the Python packages from PyPI instead, at the newest compatible version.

| part | version | licence | source |
|---|---|---|---|
| CPython, from python-build-standalone | 3.12.16 (release 20261211) | PSF-2.0; the libraries built into it have their own permissive licences, listed in the package | https://github.com/astral-sh/python-build-standalone |
| Qt 6 (qtbase, qtsvg), inside the PySide6 wheel | 6.12.1 | LGPL-3.0-only | https://download.qt.io/archive/qt/ |
| PySide6-Essentials and shiboken6 | 6.12.1 | LGPL-3.0-only | https://code.qt.io/cgit/pyside/pyside-setup.git/ |
| ICU, inside the PySide6 wheel | 73 | Unicode-3.0 | https://github.com/unicode-org/icu |
| numpy | 2.5.5 | BSD-3-Clause, with bundled parts under their own licences | https://github.com/numpy/numpy |
| QtAwesome, with the Phosphor Icons and Material Design Icons fonts | 1.4.2 | MIT; the Material Design Icons font is Apache-2.0 | https://github.com/spyder-ide/qtawesome |
| pypdfium2, with PDFium (the print preview) | 5.16.0 (PDFium 161.0.8216) | BSD-3-Clause or Apache-2.0; PDFium BSD-3-Clause with parts under MIT, Zlib, FTL, IJG, Unicode and Apache-2.0 | https://github.com/pypdfium2-team/pypdfium2 |
| QtPy | 2.4.3 | MIT | https://github.com/spyder-ide/qtpy |
| packaging (needed by QtPy) | 26.4 | Apache-2.0 OR BSD-2-Clause | https://github.com/pypa/packaging |
| libxcb-cursor (AppImage only, from the machine it is built on) | the distribution's | MIT | https://gitlab.freedesktop.org/xorg/lib/libxcb-cursor |

The build writes every licence text into the package (`doc/licenses/`) and stops if one is
missing. `doc/SOURCES.txt` says where all the source is and carries the written offer.

## Considered for later, not included

Nothing here is used yet, and each needs its licence read first: llama.cpp (the local model, D28),
an offline grammar checker, a citation processor.

## Open items before a public release

- Add a licence test that fails when a dependency's licence is not on an allow-list
  (Phosphor has `tests/test_licences.py`; port it).
- Re-read The Document Foundation's trademark policy against the final README and package
  descriptions.
