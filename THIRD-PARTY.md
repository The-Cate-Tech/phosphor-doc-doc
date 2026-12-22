# Third-party software and fonts

Phosphor Doc-Docs is GPL-3.0-or-later ([LICENSE](LICENSE)). It stands on the work below. Each
part keeps its own licence, and each is compatible with Doc-Docs'.
[docs/LICENSING.md](docs/LICENSING.md) explains the reasoning. This is a careful reading,
not legal advice.

## The document engine (fetched, never committed to this repository)

| part | version | licence | source |
|---|---|---|---|
| LibreOffice, official build by The Document Foundation, unmodified | 26.2.7 (build 26.2.7.3) | MPL-2.0, with third-party parts under their own licences | https://download.documentfoundation.org/libreoffice/stable/26.2.7/ ; source https://download.documentfoundation.org/libreoffice/src/26.2.7/ |

`scripts/fetch_engine.py` downloads it, checks the SHA-256 pinned in the script, and unpacks
the modules Doc-Docs uses. The engine's own `LICENSE`, `LICENSE.html`, `NOTICE` and
`CREDITS.fodt` are kept beside it; they list every library and font inside it. That includes
the fonts it carries (Carlito, Caladea, Liberation, DejaVu, Noto and others) and its English
spelling dictionaries (`share/extensions/dict-en`, licences in the README files there).

## In this repository

| part | version | licence | source |
|---|---|---|---|
| LibreOfficeKit headers (`native/include/LibreOfficeKit/`), unmodified | tag libreoffice-26.2.7.3 | MPL-2.0 | https://github.com/LibreOffice/core/tree/libreoffice-26.2.7.3/include/LibreOfficeKit |
| Inter (`src/phosphor_doc_doc/fontfiles/Inter-*.ttf`): Regular, Italic, Bold, Bold Italic, SemiBold | 4.1 | SIL OFL 1.1 (`Inter-OFL.txt`) | https://github.com/rsms/inter/releases/tag/v4.1 |
| Courier Prime (`fontfiles/CourierPrime-*.ttf`): Regular, Italic, Bold, Bold Italic | 3.018 | SIL OFL 1.1 (`CourierPrime-OFL.txt`) | https://github.com/google/fonts/tree/main/ofl/courierprime |

## Installed with Doc-Docs (Python packages, from PyPI)

Versions are the ones 0.0.1 was tested with.

| package | version | licence | source |
|---|---|---|---|
| PySide6-Essentials (Qt for Python) and shiboken6 | 6.8.3 | LGPL-3.0-only (or GPL-2.0/3.0) | https://code.qt.io/cgit/pyside/pyside-setup.git/ |
| Qt 6 (inside the PySide6 wheels) | 6.8 | LGPL-3.0-only | https://download.qt.io/official_releases/qt/ |
| numpy | 2.5.3 | BSD-3-Clause (with bundled parts under their own permissive licences) | https://github.com/numpy/numpy |
| QtAwesome | 1.4.2 | MIT | https://github.com/spyder-ide/qtawesome |
| Phosphor Icons font (inside QtAwesome) | 1.3.0 charmap | MIT | https://github.com/phosphor-icons |
| QtPy (pulled in by QtAwesome) | 2.4.3 | MIT | https://github.com/spyder-ide/qtpy |

## Open items before a public release

- When packages are built (AppImage, tarball, Flatpak), generate the notices for exactly
  what is inside each, as Phosphor Burn's build does, and publish the corresponding source
  archive beside them: Doc-Docs' source plus pointers to the engine's and Qt's.
- Add a licence test that fails when a dependency's licence is not on an allow-list
  (Phosphor has `tests/test_licences.py`; port it).
- Re-read The Document Foundation's trademark policy against the final README and package
  descriptions.
