# Licensing

Phosphor Docs is **GPL-3.0-or-later**, copyright Dennis Godowsky. Every part it uses is
listed in [THIRD-PARTY.md](../THIRD-PARTY.md). This is a careful reading, not legal advice.

- **Why GPL-3.0-or-later:** the same licence as the rest of the Phosphor suite, compatible
  with everything below, and it keeps Phosphor Docs and its descendants free software.
- **LibreOffice (MPL-2.0).** The MPL-2.0 is compatible with the GPL-3.0: MPL-covered code may
  be combined with GPL code in a larger work, and LibreOffice does not carry the
  "Incompatible With Secondary Licenses" notice. Phosphor Docs goes further than it needs to: it
  does not modify LibreOffice's files at all and loads the engine as a separate library at
  run time. LibreOffice's own licence files travel with the engine, and its source is public.
  When we distribute the engine inside a package, the MPL requires us to say where its
  source is; THIRD-PARTY.md and the engine folder's `PDD-ENGINE.txt` do.
- **LibreOfficeKit headers (MPL-2.0)** are copied into `native/include` unmodified, with
  their licence headers intact. MPL is a per-file licence: those files stay MPL-2.0, and
  our shim, which includes them, is GPL-3.0-or-later.
- **Qt / PySide6** is offered as LGPL-3.0, GPL-2.0 or GPL-3.0. We use it under LGPL-3.0.
- **pypdfium2 and PDFium** (BSD-3-Clause or Apache-2.0) draw the print preview. Apache-2.0 and
  GPL-3.0 are compatible, which is one more reason Phosphor Docs is GPL-3.0-or-later and not GPL-2.0-only.
- **numpy** (BSD-3-Clause) and **QtAwesome / QtPy / Phosphor Icons** (MIT) are permissive.
- **Fonts.** Inter and Courier Prime are under the SIL Open Font License 1.1, which allows
  bundling with software as long as the fonts are not sold on their own; each licence text
  sits beside the font files. The fonts inside the engine are covered by the engine's own
  licence files. No Microsoft, Adobe or Apple font is shipped: Carlito, Caladea and
  Liberation stand in for Calibri, Cambria, Arial, Times New Roman and Courier New with the
  same letter widths.
- **Spelling dictionaries** come inside the engine (`share/extensions/dict-en`) under the
  licences stated in the README files there.
- **File formats.** Reading and writing .doc, .docx, .rtf and the rest is done by
  LibreOffice's own filters, which are free software. Phosphor Docs ships no proprietary
  converter. Formats that would need one (see FORMATS.md) are not supported.
- **Names and logo** are not covered by the GPL: see [TRADEMARKS.md](../TRADEMARKS.md).
- **Phosphor Icons** is an unrelated MIT project that happens to share a word with our brand.
- **The RPM and the AppImage are collections.** Each part keeps its own licence, the RPM's
  `License:` line names them all, and the notices for exactly what is inside are written by the
  build (`scripts/bundle_notices.py`). Qt stays in separate library files, so anyone can replace
  it, which is what the LGPL asks.
- **AI models** (planned feature) are the user's to supply and are never shipped.

Open items before a public release are at the bottom of THIRD-PARTY.md.
