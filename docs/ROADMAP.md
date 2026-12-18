# Roadmap

## Done (0.0.1, 2026-12-18)

- Engine layer over LibreOfficeKit; Qt page canvas; main window.
- Open/save .odt .docx .doc .rtf .txt; PDF export; spell check; three page views.
- Per-user installer from source; engine fetch with pinned checksum.
- Icon, licence set, decision log, 19 automated tests.

## Known limits in 0.0.1

Stated so nobody finds them by surprise.

- **Not yet run on Rocky Linux 10.** Everything was built and tested headless in an Ubuntu
  24.04 development container. First job on the workstation: `./install.sh`, then use it.
- No tables, images, headers/footers, page setup, find and replace, or printing in the
  interface yet. The engine does all of them; the controls are not built. Documents that
  contain them display and save correctly.
- No right-click menu, so no spelling suggestions yet (misspellings are underlined).
- No dialogs from the engine: anything that would open a LibreOffice dialog does nothing.
- Copy and paste from other programs is plain text (DECISIONS D17).
- One document per window, one window per process.
- No password prompt for protected files.
- Input methods (CJK and similar) commit text but show no in-progress composition.
- HiDPI is coded for but untested on a real HiDPI screen.
- Night sheet flips photos' light and dark (D3).
- The engine renders on the interface thread: a very heavy page can stutter while typing.

## Next: finish the word processor (D1)

In order. Each lands with tests.

1. Run on Rocky 10; fix whatever a real desktop shows.
2. Find and replace; print; page setup (size, margins, orientation).
3. Right-click menu with spelling suggestions; "add to dictionary".
4. Tables, images, headers and footers, page numbers, page breaks.
5. Rich copy and paste with other programs.
6. Recent files; autosave and crash recovery; several windows.
7. Real-file testing of the legacy formats (FORMATS.md).
8. Measure network silence under a monitor (PRIVACY.md).

## Then: packages (D19, D20)

AppImage, tarball, Flatpak manifest. See packaging/README.md.

## Then: templates

A template manager with document types to fill in: letter, résumé, report, memo, minutes,
stage play, screenplay (manual template). Templates are ordinary .ott/.odt files in a
folder, so users can add their own.

## Then: screenplay mode

Decided 2026-12-18. All five parts:

- **Guided scene builder:** panels and drop-downs (INT./EXT., location, time of day,
  weather, appearance, and the rest) that insert correctly formatted elements.
- **Tab/Enter auto-format:** the industry typing flow through scene heading, action,
  character, parenthetical, dialogue, transition.
- **Teaching sidebar:** explains each element and the rule behind it as it is used, so the
  writer learns the format.
- **Fountain and Final Draft (.fdx) files,** and industry-standard PDF.
- **Highlighting** of sections that are missing, incomplete or wrongly formatted. Two layers:
  rule-based checks that always run (a scene heading without INT./EXT. or time of day, a
  character cue with no dialogue, inconsistent character names), and AI checks only when a
  model is loaded (weak action lines, on-the-nose dialogue, pacing).

Screenplay text is locked to Courier Prime 12 pt: the format is defined around 12-point
Courier, where a page is roughly a minute of screen time.

## Then: local AI plug-in (D7)

Optional, loaded by the user. Grammar, tone, ideas and feedback on what is being written.
Either its own small llama.cpp engine in a separate package, or a running Phosphor.

## Later: the rest of the suite

See docs/handoff/. A spreadsheet and a calculator are specified there; other PC
necessities follow the same pattern.
