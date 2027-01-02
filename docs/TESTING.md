# Testing

    make test

This uses the exact Python, Qt and engine that ship (downloaded once into `vendor/`). To use your
own instead: `python -m pytest`, with an engine from `./install.sh` or `PDD_ENGINE` pointing at a
LibreOffice `program` folder. The tests run headless; no display is needed.

An installed copy checks itself with `phosphor-docs --selftest`, in a throwaway folder.

For now testing covers Rocky 10 and Fedora only (DECISIONS D35).

## What the tests cover

| file | what it proves |
|---|---|
| `tests/test_engine.py` | The engine layer: new document, painting, open → edit → save → reopen for .odt .docx .doc .rtf .txt, PDF export, errors |
| `tests/test_window.py` | The whole window: typing through the canvas changes the page on screen, the toolbar follows the engine, saving writes real bold into a real .docx, every icon name exists |
| `tests/test_clipboard_menu.py` | Cut, copy and paste by keys, toolbar and menu; formatting kept or dropped; the right-click menu on plain text, a selection, a misspelling and off the page; long selections |
| `tests/test_canvas.py` | Night sheet's lightness flip keeps hues; event parsing; page views are complete |
| `tests/test_no_network.py` | Phosphor Docs' code and shim contain no networking |
| `tests/test_everyday.py` | 0.1's features, each checked in the saved file: ten dialogs, paragraph and character settings, colours, format painter, find and replace, pages, page numbers, tables, pictures, pasting, protected files, recovery, settings, PDF options; and that nothing contacts a web server |
| `tests/test_printing.py` | Page lists, the exact command given to CUPS, the print window on a real PDF, cleaning pasted text |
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

## 0.1.0, tested 2026-12-22

In clean containers, not on a real desktop:

| what | Rocky Linux 10.3 | Fedora 45 |
|---|---|---|
| Test suite with the parts that ship | 79 passed | not run |
| RPM builds with the network off | yes | not tried (one RPM serves both) |
| `dnf install` of the RPM, default repositories only | yes | yes |
| Installed RPM: self-test as an ordinary user | passed | passed |
| Installed RPM and AppImage: self-test in a Wayland session | not run | passed |
| AppImage: self-test, headless | passed | not run |
| Running it changed no installed file (`rpm -V`) | yes | yes |
| Uninstall leaves nothing in `/usr` | yes | yes |

Also on Rocky:

- **Printing through a real CUPS server** (2.4.10) with a LaserJet driver that prints into a file:
  pages 1 and 3, two copies, both sides, fitted. The job completed.
- **A long document:** 320 pages, 296,000 words. Opens in 3.5 s; a safety copy takes 0.5 s; a PDF
  0.8 s; typing keeps up.
- **PDF export under stress:** 168 exports, other documents opening and closing in between, both
  processors fully loaded. No crash (DECISIONS D44).
- **Network:** see PRIVACY.md.

`scripts/check-libs.sh` finds no text relocations and no executable stacks in the bundle, the two
things SELinux stops in libraries.

## 0.1.1, tested 2026-12-22

- 81 tests pass on Rocky 10.3. New: the font list, and font and size right after opening.
- **Under GNOME's own window manager** (Mutter 49.4, headless) with injected mouse clicks: the
  right-click menu opened 8 times out of 8 and stayed open.
- On Dennis's workstation, a real Rocky 10 desktop: 0.1.0 built there and its 79 tests passed. Dennis reports SELinux
  stayed enforcing with no errors.

On 2026-12-18 the 19 tests of 0.0.1 passed on Dennis's workstation, a real Rocky 10 desktop.

## 0.1.2, the bug pass, tested 2026-12-30

Everything here was run by Claude (Fable 5.2) in a Rocky 10.3 cloud workspace and in containers, with
Qt's "offscreen" display. **None of it was run on a real desktop, and Dennis has not yet tried 0.1.2.**

**How the faults were found.** Small programs drove the real window:

- **Every menu entry** triggered in seven kinds of place: plain text, a selection, inside a table,
  selected cells, a selected picture, a header, a list. On 0.1.1's code: 166 of its 167 ran in each, no
  crash, no error. On 0.1.2's final code: all 173 that were tried ran in each of the seven, no crash, no
  error. Left out: File > Quit. Starting another window, the file choosers and the web browser were replaced by stand-ins.
- **Every key** with every combination of Ctrl, Alt and Shift (letters, digits, punctuation, F1 to F12,
  the editing keys). On 0.1.1's code four combinations ended the program and others opened stray
  windows or broke typing (CHANGELOG). On 0.1.2's final code: no crash, no stray window, no error, and the
  document still typed and saved afterwards.
- **The mouse:** four runs of 260 random clicks, drags, double clicks, wheel turns and typing over
  text, a table and a picture, with every button and modifier. No crash, no error; the document still
  typed and saved after each.
- **Files that should not open:** cut-off and garbled .docx and .odt files, a .zip, raw bytes, a PDF,
  pictures, a spreadsheet, a presentation, a folder, a file without permission. 0.1.1 froze for good on
  several; 0.1.2 refuses each with a sentence. One .docx with broken XML inside got past the first
  version of the check and hung the engine: the "stop opening" helper appeared after 12 seconds as
  designed, and the check was then extended to catch that file too.

**The tests.** 152 tests pass on Rocky 10.3 (81 before), on the final code. The run takes about twelve minutes. New file `tests/test_safety.py` holds one or more tests for every fault in the
changelog. The chart test uses a .docx with a chart that the engine itself made.

**The package.** Built with no network in a Rocky 10 container; it runs its self-test twice while
building. The self-test now also checks, in the installed copy: a chart survives opening and saving, an
emoji is typed whole, a damaged file is refused, Ctrl+W is ours. With the old chart setting put back,
that self-test fails, so it does catch the fault.

- `phosphor-packages audit`: passes (two notes, both as before: the name is 17 letters, the desktop
  file isn't named after the app ID).
- Clean Rocky 10: installed 0.1.1, started it once so its profile held the old chart setting, upgraded
  to 0.1.2 with dnf. The profile then says "false", a .docx with a chart opened and saved with its
  chart, a second start with the same file ended at once (0.05 s) and handed over to the first, and
  File > New's way of starting another window worked (1.2 s).
- Clean Fedora 45: installs, self-test passes.

**The first build on the workstation, 2026-12-31 (Dennis ran it).** Commit d7a3e4c stopped in the tests after 35
dots with exit code 1 and no report. The 36th test is `test_dialogs_still_open_after_other_documents`.
Not reproduced in the cloud workspace: not with the wait for dialog answers removed (50 tests passed),
and not in a Rocky 10 container with a real ibus input-method service (12 passed). The fix in D62 closes
a real gap, forced into the open by a new test that makes the dialog answer slow on purpose; whether it
is what stopped the build there is only known once the workstation builds again. Dennis reports from it that 0.1.1 runs
with SELinux enforcing under GNOME, and that the repository shows updates there.

**The second build on the workstation, 2026-12-31 evening (Dennis ran it), commit 47a1bcc.** All 152 tests ran to
the end in seven minutes: the stop of the first build did not come back. That fits D62 and does not
prove it. 151 passed. One failed, and the fault was in the test, not in Phosphor Docs:
`test_a_save_that_fails_says_why` expected a save into a folder that has gone to fail, but the engine
makes the folder again and saves. The cloud workspace never saw it because everything there ran as
root, and the test skipped that line for root. **Every test run before this one was as root.** The test
is corrected, and the whole suite has now also passed as an ordinary account (152 of 152).

**Software managers and desktops really tried for 0.1.2:** dnf on Rocky 10 and Fedora 45 in containers
(install, upgrade from 0.1.1, remove). Not tried: GNOME Software's page for 0.1.2, KDE Discover,
PackageKit's answer to Check for Updates, any click in a window on a real desktop. For 0.1.3 the first three were tried:
see its section below.

**Known to be weak or missing**

- **Macros and links.** Charts needed "disable active content" switched off (D49). The tests check that
  a macro in a document does not run and a linked file is not fetched. But the same macro and link did
  nothing even with every protection removed, because the engine as a library doesn't run them at all.
  So these tests show no harm was done; they cannot show which lock would have stopped it.
- **Check for Updates.** It reads PackageKit's and dnf's answers correctly when those answers are
  played back to it (the PackageKit line format is the one Phosphor Mic got from a real Rocky 10.3).
  0.1.2 was not run against a real PackageKit; 0.1.3 was, in a container (see the section on 0.1.3).
  Where only dnf answered, in the clean
  Rocky container with the real Phosphor repository, dnf skipped the repository for root and for an
  ordinary account until its key had been accepted by hand, and exited as if nothing were wrong;
  Phosphor Docs showed "couldn't find out" there and did not claim "newest". A copy installed from the
  .rpm file alone, with no repository, is told that this computer doesn't look for its updates
  (checked in the clean Rocky container: dnf's records say `@commandline`). The click in the window on a
  real desktop is item 21 of the list below.
- **Not on a real desktop:** bringing another window to the front (needs GNOME's consent), dropping
  files from Files, the emoji picker, a real input method, the look of the new windows on a real screen.
  Input methods and drops were tested with events made up in the test.
- **Chart from Microsoft Word:** not tried. The fixture was made by the engine.
- **Old binary files** are not looked over before opening (D53).
- **SELinux:** containers don't enforce it. 0.1.2 adds files under `$XDG_RUNTIME_DIR` and a named pipe
  there, and runs `pkcon` or `dnf` when asked; none of that has been run under an enforcing policy.
- A leftover: one save test, run as root, made the folder `/nonexistent/dir` in the cloud workspace.
  Nothing of it is in the repository or on any real computer.

## 0.1.3, the new name, tested 2027-01-01

**The third build of 0.1.2 on the workstation (Dennis ran it, 2026-12-31, commit d08a58a).** All 152 tests
passed, as an ordinary account on a real Rocky 10 workstation for the first time. The AppImage and
the RPM passed their self-tests, the store audit passed with one note, and the draft release was
made. Dennis published it on 2027-01-01, under the old name (DECISIONS D65). Before that, Claude
checked the package the workstation had built: its
checksum is the one in the build log, every Python file in it is the file at the tag, and on a clean
Rocky 10 it installed over 0.1.1 from the public repository, passed its self-test as an ordinary
account and kept a chart with 0.1.1's old profile in place.

**0.1.3, by Claude, in the cloud workspace and in containers. Not on a real desktop; Dennis has not
tried it.**

- **Tests:** 153 pass on Rocky 10.3, run as an ordinary account (D64). One is new: it holds the
  rename in place (`test_the_first_name_still_works`).
- **The RPM** was built with no network, with the same `rpmbuild -ba` line the release script uses,
  and ran its self-test twice. It is `phosphor-docs`, provides and obsoletes `phosphor-doc-doc`, and
  says it was built on `localhost` (D66). **The AppImage:** built by the renamed script as `Phosphor-Docs-x86_64.AppImage`; it answers `--version` and
  passes its self-test as an ordinary account.
- **The store audit** has one complaint, and it is expected here: the store picture's new address
  doesn't open until the repository has been renamed on GitHub. The note about the name's length
  is gone (13 letters).
- **From the public 0.1.1 straight to 0.1.3** on a clean Rocky 10, with dnf: the old package is
  replaced, the self-test passes as an ordinary account, a .docx with a chart opens and saves with
  its chart although the profile still came from 0.1.1, and removing the package leaves nothing.
- **The changeover through a real PackageKit** (PackageKit 1.2.8 on Rocky 10.3, in a container, with
  a test copy of the Phosphor repository made by the repository tool's own code and signed with a
  throwaway key). `phosphor-doc-doc` 0.1.2, the workstation's build, was installed from that repository and
  used by an ordinary account. Then 0.1.3 was added.
  - PackageKit, asked by the ordinary account: `Available phosphor-docs-0.1.3-1.el10.x86_64 (phosphor)`.
  - The update replaced the old package. Settings and the list of recent files were read by 0.1.3.
    `phosphor-docs` and `phosphor-doc-doc` both start it. dnf's record says it came from `phosphor`.
  - **Check for Updates, against the real service for the first time:** the code of 0.1.3 read the
    line above as "0.1.3 is ready"; after the update it answered "newest", correctly. The button of
    0.1.2 answered "newest" while 0.1.3 was waiting, because it looks for its own package name.
    0.1.2 was published all the same, so whoever has it sees this (D65).
  - On a PC that never had the app, `dnf install phosphor-doc-doc` and `dnf install @phosphor` each
    installed `phosphor-docs`.
- **Software managers really tried:** GNOME Software 47.5 and KDE Discover 6.7.5 on Rocky 10.3, each
  alone on a virtual screen. Both found one entry, "Phosphor Docs", with its own icon, the picture,
  version 0.1.3 and the source "phosphor", and showed it as installed. The picture came from a
  local address in that test, not from GitHub.
- **The repository tool** listed both package names under one app ID until it was changed
  (phosphor-packages, DECISIONS P27). With the change the old name leaves the index, the store and
  `@phosphor`. Seen with the tool's own code on both versions of it.

**The rename itself, on the workstation and on GitHub, 2027-01-01 (Dennis ran `rename.sh`).**

- 0.1.2 was published at 14:29 and went into the Phosphor repository under the old name. Two minutes
  later the repository on GitHub got its new name and the first text of 0.1.3 was pushed.
- GitHub's side, seen from outside afterwards: the old clone address and the old address of GitHub's
  API both answer with the renamed repository, and the store picture opens at its new address (the
  audit on the workstation had no complaint about it).
- The release script on the workstation, with the new name, built 0.1.3 from that first text: 153 tests passed
  as an ordinary account, the AppImage's and the RPM's self-tests passed three times, and the store
  audit had its one known note. **That build is the published 0.1.3:** Dennis published it at 15:11.
  Its changelog, its store text and the package's own changelog say 0.1.2 never went out. That is
  wrong (DECISIONS D65; CHANGELOG, Unreleased).
- **The published 0.1.3, looked at from outside by Claude, minutes after it went out:**
  - The Phosphor repository's index holds `phosphor-docs` 0.1.3 and no `phosphor-doc-doc` any more.
    The store catalogue has the app once, as Phosphor Docs; `@phosphor` and the repository's web page
    name `phosphor-docs`. The package says it was built on `localhost`.
  - On a clean Rocky 10 with the live repository and its real key: a PC that had 0.1.2, used by an
    ordinary account, ran `dnf upgrade`. 0.1.3 replaced the old package, signed by the repository's
    key. Settings and the list of recent files were read, both commands answered "Phosphor Docs
    0.1.3", the self-test passed, a .docx with a chart kept its chart, and `rpm -V` found every file
    as packaged.
  - On a PC that never had it, `dnf install phosphor-doc-doc` installed `phosphor-docs` 0.1.3.
- **The correction after it changes text only:** CHANGELOG, the store text, the package's own
  changelog, the README's install line, DECISIONS, ROADMAP and this file. No program code, no test.
  Checked with the four quick tests that hold the documents and the rename in place, and the lint.
  The full suite of 153 wasn't run on it, and no package has been built from it for release.

**Security and privacy check, 2027-01-01, before each of the two pushes** (the suite's rule since that day). Looked
at: every file as it will be on main, the commit's text, and the two new pictures with their
metadata. Looked for: names of family and friends, private addresses and host names, home folder
paths, personal e-mail, keys and tokens. Found in the files and the commit: nothing. Found in the
package that the workstation built on 2026-12-31, and in other published packages of the suite: each names the
computer that built it. Changed here: the spec sets that name to `localhost` (D66). Still open, and
not this repository's to fix: the packages already published.

**The same check again on 2027-01-02, by the stricter rule that came the evening before** (no
computer's own name at all, DECISIONS D67). The check above had looked for the workstation's name
with its network ending and for addresses, and passed over the plain name, which these pages had
used as a nickname since December. Found: 29 lines in six files (this file, DECISIONS, CHANGELOG,
two tests and one comment in the engine code). Changed: all 29, and `tests/test_no_local_names.py`
added, which passes here (13 checks). Looked at and clean: prompts, home folders, home and tailnet
addresses in every file; who signed each of the 26 commits and 3 tags. Not changed: six older
commit messages and the published packages' own copies (D67). Pictures: none was added or changed.
The five in `docs/img` were looked at again: windows of the program made in the cloud workspace,
with made-up documents and a made-up printer's name, and no metadata in the files.
Tests after the change, in the cloud workspace on Rocky 10.3: the whole suite as an ordinary account,
164 passed and 2 skipped. The two skipped are the new checks that read git, which refuses a checkout
that belongs to another account there; run as the checkout's owner they pass, with the other 11 of
the new file. The release build runs them as the owner. No package was built from this change.

**Not tested for 0.1.3**

- Anything on a real desktop: that a pinned icon and an "open with" choice survive (the menu entry's
  file keeps its name for that, but nobody has looked), the window's icon in the dash, the new name
  in the menu.
- GitHub's side of the rename in a browser: that an old link to a page or a download is passed on.
  GitHub says it is; the clone address and the API were seen to be (above).
- Fedora, where GNOME Software asks the dnf5 service and not PackageKit.
- Phosphor Petra Installer 0.5.0 looks for the package `phosphor-doc-doc` in the repository's list,
  so it will show the word processor as not available until the installer knows the new name. Read
  from its code, not tried.

## Engine probes for the plan, 2026-12-22

Tried through Phosphor Docs' engine layer and confirmed in the saved .docx: insert table, replace all,
tracked insertion and deletion, accept all, comment, footnote, page break, line spacing,
highlight, header, paper size. Contents, columns and margins did nothing without their dialog;
the engine does send those dialogs as data (DECISIONS D29).

## Not tested yet

- **SELinux enforcing.** Containers do not enforce it. First check on the workstation: after using Phosphor Docs,
  `sudo ausearch -m avc -ts recent` should show nothing about it.
- A real GNOME session, a real keyboard and mouse. A real screen with scaling.
- RHEL 10 itself (Rocky is its rebuild), AlmaLinux, KDE, Debian, Arch.
- Real legacy files (FORMATS.md).
- A real printer. The CUPS test printed into a file.

## Manual check list for the first run on a real GNOME desktop

1. Install the RPM with `dnf`; the menu entry and the "Docs" icon appear.
2. Type a paragraph; text appears as you type; the cursor blinks where expected.
3. Bold, a heading style, a bulleted list; the toolbar follows the cursor as you click around.
4. Misspell a word; it gets a red underline.
5. Format → Paragraph, change an indent, OK. Insert a table and a picture; drag a column border and a
   corner of the picture. Insert → Page Numbers.
6. File → Print on a real printer; the paper matches the preview.
7. Kill it while there is unsaved work (`pkill -9 -f phosphor_doc_doc`, two minutes after typing);
   the next start offers the work back.
8. Save as .docx; open it in another program or on another machine.
9. Open an old .doc from the archive.
10. View → Soft paper, True white, Night sheet.
11. Ctrl + mouse wheel zooms; text stays sharp.
12. Select text, right-click, Copy; paste it into another program and back. Right-click a
   misspelled word and pick a suggestion.
13. Close with unsaved changes; the prompt appears; the program exits without a crash message.
14. `getenforce` says Enforcing, and `sudo ausearch -m avc -ts recent` shows nothing about Phosphor Docs.

New in 0.1.2, the things only a real desktop can show:

15. Open a .docx that has a chart (one from Microsoft Word if you have it). The chart shows. Save it
    under a new name as .docx and open that: the chart is still there.
16. Ctrl+W asks about unsaved work and closes the window; nothing else closes.
17. File > New twice: three windows. Open the same file from two of them: the window that has it
    comes to the front (GNOME may only flash it in the bar; say which).
18. Drag a document from Files onto the page.
19. Type an emoji from GNOME's picker (Ctrl+. or right-click > Insert Emoji in other apps).
20. Tools > Spelling on a text with one mistake: Correct, then OK on "The spellcheck is complete."
21. Help > Check for Updates. Write down exactly what it says.
22. Afterwards `sudo ausearch -m avc -ts recent` still shows nothing about Phosphor Docs.

