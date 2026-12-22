# Roadmap

The scope is Dennis's list of 97 capabilities, in [CAPABILITIES.md](CAPABILITIES.md), plus the
screenplay tools, templates and the local model. Numbers like (#65) point at that list.

**Target:** RHEL 10 and Rocky 10 and later, then Fedora, on GNOME, with SELinux enforcing
(DECISIONS D31). Every release must install and pass its self-test there before it goes out.

Releases are in the order people need them, and no dates are promised. A release is finished when
its list works, not when a day arrives.

## 0.0.3: installable (released 2026-12-22 as a pre-release)

- One RPM for EL 10 and Fedora, and one AppImage, each complete in itself.
- `phosphor-doc-doc --selftest` proves an installed copy works.
- The plan: this file, CAPABILITIES.md, decisions D27 to D35.

Still to do: go through [TESTING.md](TESTING.md) on a real GNOME desktop with SELinux enforcing.
It stays marked as a pre-release until that is done.

## 0.1 Everyday: write, format and print a normal document

The first release meant for daily use.

1. **The dialog renderer** (D29). First, because font, paragraph, page and properties dialogs all
   come through it.
2. Find and replace (#5).
3. Printing with an exact preview (#26 to #31).
4. Page setup: margins, paper, orientation (#48, #52). Page breaks (#54, #60).
5. The rest of character and paragraph formatting, and the format painter (#33 to #42).
6. Tables: insert, rows and columns, merge and split, borders, repeated header rows (#61).
7. Pictures: insert, resize, wrap, alternative text (#62).
8. Headers, footers and page numbers (#65). Date and time (#64), special characters (#66).
9. Safety copies while you work, and recovery after a crash (#20, #21, #97).
10. Pasting with formatting from other programs (#32).
11. Password prompt for protected files (#25), document properties (#22), PDF options (#18).
12. The remaining standard shortcuts (#88); formatting marks (#12); zoom presets (#7).

Also in 0.1: measure that the running program opens no connection, including for documents that
link to pictures on the web (PRIVACY.md).

## 0.2 Layout: long and carefully laid out documents

- Rulers, navigation pane, reading and outline views, several windows and split view (#9 to #13).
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
  - Ejected, every model feature is gone from the window. Doc-Docs is complete without one.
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

## Known limits in 0.0.3

- Tables, pictures, headers, page setup, find and replace, and printing have no controls yet.
  Documents that contain them display and save.
- The engine's dialogs are not drawn yet, so nothing in the menus opens one.
- Text pasted from other programs arrives plain (D17).
- One document per window, one window per process.
- Password-protected files cannot be opened.
- Input methods for Chinese, Japanese and similar commit text but show nothing while composing.
- Night sheet flips the light and dark of photos (D3).
- A very heavy page can stutter while typing, because the engine draws on the interface thread.

## Done

- **0.0.2 (2026-12-22):** right-click menu with spelling suggestions, visible cut, copy and paste.
- **0.0.1 (2026-12-18):** the engine layer, the page, the window, five formats and PDF, spell
  check, three page views, installer from source.
