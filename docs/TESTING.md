# Testing

    make test

This uses the exact Python, Qt and engine that ship (downloaded once into `vendor/`). To use your
own instead: `python -m pytest`, with an engine from `./install.sh` or `PDD_ENGINE` pointing at a
LibreOffice `program` folder. The tests run headless; no display is needed.

An installed copy checks itself with `phosphor-doc-doc --selftest`, in a throwaway folder.

For now testing covers Rocky 10 and Fedora only (DECISIONS D35).

## What the tests cover

| file | what it proves |
|---|---|
| `tests/test_engine.py` | The engine layer: new document, painting, open → edit → save → reopen for .odt .docx .doc .rtf .txt, PDF export, errors |
| `tests/test_window.py` | The whole window: typing through the canvas changes the page on screen, the toolbar follows the engine, saving writes real bold into a real .docx, every icon name exists |
| `tests/test_clipboard_menu.py` | Cut, copy and paste by keys, toolbar and menu; formatting kept or dropped; the right-click menu on plain text, a selection, a misspelling and off the page; long selections |
| `tests/test_canvas.py` | Night sheet's lightness flip keeps hues; event parsing; page views are complete |
| `tests/test_no_network.py` | Doc-Docs' code and shim contain no networking |
| `tests/test_zz_exit.py` | The engine fetch script keeps and skips the right modules and cannot unpack outside its folder; the version is the same everywhere; every one of the 97 capabilities has a release |

## Why the test run ends oddly

The engine crashes in its own exit handlers when its host process exits normally (DECISIONS
D16). `tests/conftest.py` lets pytest print its full report and then leaves with `os._exit`,
carrying pytest's exit code. A crash trace at the end of a run means that guard was bypassed.

## Engines the suite has passed against

| engine | where | result |
|---|---|---|
| LibreOffice 26.2.7 (the pinned one) | Ubuntu 24.04 container, 2026-12-18 | 19 passed |
| LibreOffice 26.2.7 (the pinned one) | Ubuntu 24.04 container, 2026-12-22, 0.0.2 | 30 passed |
| LibreOffice 24.2.7 (Ubuntu's package) | same | 19 passed |

## 0.0.3, tested 2026-12-22

In clean containers, not on a real desktop:

| what | Rocky Linux 10.3 | Fedora 45 |
|---|---|---|
| Test suite with the parts that ship | 32 passed | not run |
| RPM builds with the network off | yes | not tried (one RPM serves both) |
| `dnf install` of the RPM from a web address, default repositories only | yes | yes |
| Installed RPM: self-test | passed | passed |
| Self-test as an ordinary user | passed | not run |
| Running it changed no installed file (`rpm -V`) | yes | yes |
| Uninstall leaves nothing in `/usr` | yes | yes |
| AppImage: self-test, headless and in a Wayland session | passed | passed |
| Installed RPM: self-test in a Wayland session | not run | passed |

`scripts/check-libs.sh` finds no text relocations and no executable stacks in the bundle, the two
things SELinux stops in libraries.

On 2026-12-18 the 19 tests of 0.0.1 passed on Petra, a real Rocky 10 workstation.

## Engine probes for the plan, 2026-12-22

Tried through Doc-Docs' engine layer and confirmed in the saved .docx: insert table, replace all,
tracked insertion and deletion, accept all, comment, footnote, page break, line spacing,
highlight, header, paper size. Contents, columns and margins did nothing without their dialog;
the engine does send those dialogs as data (DECISIONS D29).

## Not tested yet

- **SELinux enforcing.** Containers do not enforce it. First check on Petra: after using Doc-Docs,
  `sudo ausearch -m avc -ts recent` should show nothing about it.
- A real GNOME session, a real keyboard and mouse. A real screen with scaling.
- RHEL 10 itself (Rocky is its rebuild), AlmaLinux, KDE, Debian, Arch.
- Real legacy files (FORMATS.md). Large documents.
- Network silence by measurement (PRIVACY.md).

## Manual check list for the first run on a real GNOME desktop

1. Install the RPM with `dnf`; the menu entry and the "Docs" icon appear.
2. Type a paragraph; text appears as you type; the cursor blinks where expected.
3. Bold, a heading style, a bulleted list; the toolbar follows the cursor as you click around.
4. Misspell a word; it gets a red underline.
5. Save as .docx; open it in another program or on another machine.
6. Open an old .doc from the archive.
7. View → Soft paper, True white, Night sheet.
8. Ctrl + mouse wheel zooms; text stays sharp.
9. Select text, right-click, Copy; paste it into another program and back. Right-click a
   misspelled word and pick a suggestion.
10. Close with unsaved changes; the prompt appears; the program exits without a crash message.
11. `getenforce` says Enforcing, and `sudo ausearch -m avc -ts recent` shows nothing about Doc-Docs.
