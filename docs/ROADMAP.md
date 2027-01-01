# Roadmap

The scope is Dennis's list of 97 capabilities, in [CAPABILITIES.md](CAPABILITIES.md), plus the
screenplay tools, templates and the local model. Numbers like (#65) point at that list.

**Target:** RHEL 10 and Rocky 10 and later, then Fedora, on GNOME, with SELinux enforcing
(DECISIONS D31). Every release must install and pass its self-test there before it goes out.

Releases are in the order people need them, and no dates are promised. A release is finished when
its list works, not when a day arrives.

## 0.1 Everyday: done (built 2026-12-22)

Write, format and print a normal document. All 37 items of the list that belong to it work and
have a test; CHANGELOG.md names them.

**0.1.2 (2026-12-30) was a bug pass** over all of it: every menu entry, key and mouse action tried by
machine, and what broke fixed (CHANGELOG.md). It brought forward a few small things from 0.2: several
windows, footnotes and endnotes, page columns, the Spelling window, recent files.

Still to do before anyone should call it settled: go through [TESTING.md](TESTING.md) on a real
GNOME desktop with SELinux enforcing, with a real printer.

## 0.2 Layout: long and carefully laid out documents

- Rulers, navigation pane, reading and outline views, split view and side by side (#9 to #13).
- Styles you can make, save and swap as sets; document themes (#45 to #47, #67, #68).
- Sections, columns, mirror margins, hyphenation (#49 to #57).
- Shapes, text boxes, object order and a list of objects (#58, #59, #63, #64). Equations (#66).
- Contents, footnotes and endnotes, captions and cross-references (#70, #71, #73).
- The deeper half of tables and pictures (#61, #62). Watermarks and page borders (#69).
- A toolbar and shortcuts you can change (#2 to #4, #89). Thesaurus and AutoCorrect (#79).

## 0.3 Review, and the local model

These belong together: the model's edits arrive as tracked changes (D30), so review comes first.

- Track changes, comments, comparing versions, restricting edits (#80 to #83).
- **Load model / Eject** (D28), built in and working as it does in Phosphor Notes:
  - Pick any GGUF. It runs on this computer, on the processor.
  - While it is loaded: fix grammar, change tone, shorten, summarise, suggest, explain. Always on
    text you selected, always as a proposal.
  - Ejected, every model feature is gone from the window. Phosphor Docs is complete without one.
- Grammar checking that needs no model (#79). Read aloud with offline voices (#14).
- Removing hidden information, accessibility and compatibility checks (#23, #24).

## 0.4 Templates and screenplay

**Templates:** letter, résumé, report, memo, minutes, cover pages, stage play, screenplay. They are
ordinary files in a folder, so you can add your own (#15, #60, #64).

**Screenplay mode** (decided 2026-12-18), all five parts:

- **Guided scene builder:** panels and drop-downs (INT./EXT., location, time of day, weather,
  appearance and the rest) that insert correctly formatted elements.
- **Tab and Enter formatting:** the usual typing flow through scene heading, action, character,
  parenthetical, dialogue and transition.
- **Teaching sidebar:** explains each element, and the rule behind it, as you use it.
- **Fountain and Final Draft (.fdx) files,** and an industry-standard PDF.
- **Highlighting** of what is missing, incomplete or wrongly formatted. Fixed rules always run (a
  scene heading without a time of day, a character with no dialogue, a name spelled two ways).
  With a model loaded it can also comment on weak action lines, stiff dialogue and pacing.

Screenplay text is always Courier Prime 12 pt: the format is defined around 12-point Courier,
where a page is roughly a minute on screen.

## 0.5 Office and automation

- Mail merge, envelopes and labels (#75 to #78).
- Citations and bibliographies, indexes (#72, #74).
- Fill-in controls and forms (#86).
- Macros and scripts, off until you allow them, and add-ins last (#84, #85, #87, #95).

## 1.0

- Old formats tested with real files: Word 95, WordPerfect, Works and the rest (#17, FORMATS.md).
- Keyboard and screen reader use checked from end to end.
- Nothing on the list above still marked "to be tried".

## After the Phosphor store exists

Flatpak (D34). Debian and Arch packages. The spreadsheet, from [handoff/](handoff/).

## Known limits in 0.1.2

- A protected file can be opened, but saving it writes it without the password. Phosphor Docs warns
  first (D40). Setting passwords is 0.3.
- Protected files get no safety copy, because the copy would hold their text in the open.
- One document per window, one window per process (D51). Each open document costs the memory of a
  whole engine.
- Input methods for Chinese, Japanese and similar are wired up and tested with made-up input events,
  not yet with a real input method on a real desktop.
- Charts are kept, shown and saved, but there is no chart editor: you can't make or change one.
- Old binary formats (.doc, WordPerfect, Works) are not looked over before opening, so a damaged one
  can still make the engine wait; the "stop opening" window is the way out (D54).
- Shortcuts can't be changed yet (#89).
- Night sheet flips the light and dark of photos (D3).
- A header or footer turned on from the Insert menu applies to the default page style.
- Your name, once set, goes into files from the next start on.
- A very heavy page can stutter while typing, because the engine draws on the interface thread.

## Done

- **0.1.3 (2027-01-01):** the name Phosphor Docs, and the first published version with the bug pass.
- **0.1.2 (2026-12-30):** the bug pass; built, not published. **0.1.1 (2026-12-22):** font drop-down, 12 points.
- **0.1.0 (2026-12-22):** everyday word processing. **0.0.3:** the first packages, replaced by 0.1.0
  before they were published.
- **0.0.2 (2026-12-22):** right-click menu with spelling suggestions, visible cut, copy and paste.
- **0.0.1 (2026-12-18):** the engine layer, the page, the window, five formats and PDF, spell
  check, three page views, installer from source.
