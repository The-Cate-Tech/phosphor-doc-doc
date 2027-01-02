# Decisions, and why

Newest decisions go at the bottom of each section. Each has a number so other documents can
point at it. If you change one, say why here; do not delete the old reasoning.

## Product

- **D1. The word processor comes first.** Templates, screenplay tools and local AI are built
  on top of a word processor that is already solid, never in place of it. Why: a screenplay
  tool or an AI helper inside a word processor that loses formatting is worthless.
- **D2. Opens like a traditional word processor.** One menu bar, one toolbar, the page, one
  status line. Why: nobody should have to learn Phosphor Docs; the suite's look is the only thing
  that should feel new.
- **D3. The page sits a gentle step apart from the window; "Night sheet" is the default
  view.** The window is the Phosphor Modern dark palette. The sheet is shown dark with light
  text, lifted slightly above the window colour, matching the icon (a dark sheet with white
  lines). Two other views are one click away: "Soft paper" (the true page under a warm tint)
  and "True white" (the true page, untouched). Why: a white page in a dark window glares;
  a black page in a dark window disappears. Cost, stated plainly: Night sheet is not what
  will print. Photos in a document look wrong in it (their light and dark are flipped), so
  True white exists for checking.
- **D4. Views never change the file.** Night sheet and Soft paper are applied to pixels on
  screen. Nothing about them is saved into the document. Why: a document must look the same
  to whoever you send it to.
- **D5. Default body font is Carlito, 12 pt** (11 pt until 0.1.1; Dennis chose 12 on 2026-12-22).
  Why Carlito: it has the same letter widths as Calibri, the font most .docx files use, so documents
  exchanged with Word users keep their line and page breaks. Files that set their own size are not
  affected. Inter (the Phosphor Modern interface font) is in the font list for anyone who wants it.
- **D6. Spelling is a dictionary, not a model.** Hunspell, inside the engine, on by default.
  Why: a dictionary is instant, never invents a "correction", and works with no AI loaded.
  The optional local model is for grammar, tone, ideas and feedback (planned, see ROADMAP).
- **D7. Local AI is optional, loaded by the user, and absent until then.** The word processor
  must be complete without it. Two ways to load a model are planned: a separate plug-in with
  its own llama.cpp, or a running Phosphor. Why: no model is shipped, so nothing the user did
  not choose runs on their machine.
  *How it is loaded changed on 2026-12-22: it is built in, not a separate plug-in. See D28.*

## Technology

- **D8. The engine is LibreOffice, official and unmodified, through LibreOfficeKit.** Why:
  "as solid as possible" and "opens formats back to 1995" cannot both be met by a new
  engine; LibreOffice already does both. We use The Document Foundation's own build so that
  its behaviour is exactly what LibreOffice users get, and so that we carry no engine
  patches to maintain. Rejected: our own editor with LibreOffice only as a converter
  (complex documents would lose formatting on every round trip), and an engine from scratch
  (years of work for a worse result).
- **D9. A small C shim sits between Python and the engine (`native/lokshim.c`).** Why: the
  engine's interface is a C struct of function pointers whose layout changes between
  versions. Compiling a shim against the headers of the exact version we bundle keeps the
  two in step; Python then sees a few flat functions. Two things the shim does that are not
  obvious, both found by testing against 26.2.7:
  - It paints with `paintPartTile`, not `paintTile`. Only the former tells the engine which
    areas are on screen, and the engine reports changes only inside those areas.
  - It turns on "part in invalidation callback". Without it the engine files change reports
    under "all parts" and its painted-area record under part 0, the two never match, and it
    reports nothing: the page stays blank while you type. (LibreOffice 24.2 did not behave
    this way; 26.2 does. `tests/test_window.py` checks that the page changes on screen.)
- **D10. The interface is Python with PySide6 (Qt 6).** Why: it is what Phosphor, Phosphor
  Photo and Phosphor Burn use, so the look, the build scripts and the know-how carry over.
  LibreOffice has a ready-made GTK 3 widget for embedding; it does not help a Qt app, so
  the page canvas (`ui/canvas.py`) is ours.
- **D11. The engine is fetched, not committed, and pinned by SHA-256.** `scripts/fetch_engine.py`
  downloads one named release, checks its hash, and unpacks only the modules Phosphor Docs uses.
  Why: 210 MB of someone else's binaries do not belong in git, and a pinned hash means every
  install and every package carries the same bytes.
- **D12. The engine is pinned to LibreOffice 26.2.7, not the newest line.** On 2026-12-18 the
  download server offered 25.8.7, 26.2.7 and 26.8.3. 26.2.7 is the most-patched release of a
  line that has had seven fix releases; 26.8.3 has had three. Why: for a word processor,
  fewer surprises beats newer features. Revisit when 26.8 reaches a comparable fix level.
- **D13. The .deb set of the engine is used on every distro, Rocky included.** A .deb is an
  `ar` archive around a tar, which Python's standard library unpacks without rpm2cpio, cpio
  or dpkg. The files inside are the same as in the RPM set. Why: one code path, no extra
  tools to ask users to install.
- **D14. Modules left out of the engine:** online update, desktop integration (GNOME/KDE
  plug-ins), Base and its database drivers, Impress, Calc, the Python bridge, the script
  providers, extensions, help, gallery and templates. Why: Phosphor Docs does not use them, and
  the update module in particular has no place in a program that promises no network use.
  Calc is left out for now only because Phosphor Docs does not edit embedded spreadsheets yet;
  the spreadsheet app will need it (see handoff/SPREADSHEET.md).
- **D15. The engine gets a profile of its own** (`~/.config/phosphor-doc-doc/engine-profile`).
  Why: a user's own LibreOffice settings, if they have LibreOffice, are never read or changed.
- **D16. The app exits with `os._exit` after closing every document.** Why: the engine's own
  exit handlers crash when it is hosted inside another process. The crash happens after
  everything is saved and closed, but it would still leave a core dump and a scary message.
  Leaving directly avoids it. Cost: Python exit handlers do not run, so nothing may rely on them.
- **D17. Copy and paste.** The engine keeps its own rich clipboard; the desktop clipboard gets
  plain text. Pasting what was just copied inside Phosphor Docs keeps its formatting; text copied
  in another program arrives as plain text. Why: it is the smallest correct behaviour.
  Rich paste from other programs is planned for 0.1.
- **D18. Icons are Phosphor Icons through QtAwesome,** as in Phosphor Photo. Every icon name
  is checked by a test so a bad name cannot ship.

## Packaging and distribution

- **D19.** *(Changed by D32 to D34: RPM and AppImage first, Flatpak later.)* **Three packages: AppImage, tarball and Flatpak, published on GitHub releases, from a
  new repository `The-Cate-Tech/phosphor-docs`.** Each carries the engine, since RHEL 10
  and Rocky 10 have none.
- **D20. The Flatpak is built to Flathub's shape but not submitted** until every repository
  in the suite is complete on GitHub (Dennis, 2026-12-18). Known obstacle: Flathub builds
  from source, and LibreOffice is a very heavy source build; the route to check is
  depending on or extending the existing LibreOffice Flatpak rather than rebuilding it.
- **D21. Dennis pushes from his own terminal.** Work is handed over as a git bundle or a
  source archive; releases are tagged only from the workstation.

## Safety and privacy

- **D22. No network code in Phosphor Docs, and the engine's update module is not installed.**
  (Since 0.1.2 there is an update check you start yourself; it runs dnf. See D58.)
  See PRIVACY.md for what has and has not been verified.
- **D23. Saves go through the engine's own writer.** Export to PDF and "Save a copy" never
  change which file the open document is.

## Name and icon

- **D24. The name is "Phosphor Doc Doc"** (Dennis, 2026-12-18, after three spellings). The
  icon reads "Pd" on a dark ruled sheet, in the same stroked lettering as the other Phosphor
  icons, with the suite's amber power light. "Pd" sits beside the terminal's "Pt".
  At 48 px and below, the icon without ruled lines is used (`data/phosphor-doc-doc-small.svg`).
- **D25. Shown name "Phosphor Doc-Docs", icon word "Docs"** (Dennis, 2026-12-21; changed again by D65; replaces
  D24's name and the "Pd" lettering). Why: "Docs" says what it is at a glance. It is an
  ordinary word; Google's mark is "Google Docs", and the black sheet with green lettering
  looks nothing like theirs. The command, repository, Python package, settings folder and
  desktop file keep `phosphor-doc-doc`, so existing installs and links keep working.
- **D26. The right-click menu is Phosphor Docs' own** and takes only the spelling entries from the
  engine's. Why: the engine's menu is long and most of it opens LibreOffice dialogs, which
  do not exist here, so those entries would do nothing. Cut, Copy and Paste also sit on the
  toolbar and show their shortcuts, because a user looked for them and could not find them.

## The plan of 2026-12-22

- **D27. The scope is Dennis's list of 97 capabilities** (docs/CAPABILITIES.md), each kept in his
  words with a release beside it. Why: a list that is written down and numbered can be finished,
  and a gap in it can be seen. The order follows how often people need a thing, so 0.1 is what an
  ordinary letter or report takes. The list asks for command groups you can collapse, hide and
  create; that is met by optional groups, while the one-toolbar window of D2 stays the default.
- **D28. One local model feature, built in, the same as Phosphor Notes** (Dennis, 2026-12-22;
  replaces the separate plug-in in D7). "Load model" picks any GGUF and "Eject" removes it; it
  runs with llama.cpp on the processor; every model feature is hidden while nothing is loaded; no
  model ships with the program. A running Phosphor stays the second way to provide one. Why: one
  way of doing it across the suite is learned once and maintained once, and a second package to
  install is friction for the people this is for. What does not change: the word processor is
  complete without a model, spelling is a dictionary (D6), and Phosphor Docs never goes online.
  llama.cpp will run as a separate program reached through a private socket file rather than a
  network port, if testing bears that out; the no-network test will name that single exception.
- **D29. Phosphor Docs draws the engine's dialogs itself.** Tested on 2026-12-22: asked for its
  Character, Page Style or Table of Contents dialog, the engine does not open a window. It sends a
  description of the dialog as data (LibreOfficeKit's JSDialog messages), keeps working, and
  accepts answers through `sendDialogEvent`. So one renderer, in Phosphor Modern, gives every such
  dialog. Why: about a sixth of the list sits behind those dialogs; building each by hand would
  take far longer and drift from what the engine can do. Things people use all day (page setup,
  find, tables) still get simpler controls of our own. This makes D26's remark that engine
  dialogs "do not exist here" out of date once the renderer lands. Not yet tried: sending the
  answers back.
- **D30. A model's edits arrive as tracked changes,** under the author name "Local model". Why: the
  suite's rule is that a model proposes and you approve. Word processors already have exactly that
  tool, it is familiar, every edit can be taken or refused one at a time, and nothing is lost.
  Tried on 2026-12-22: switching tracking on, replacing text and accepting it all work through our
  layer. It is why review and the model share a release.
- **D31. The target is RHEL 10, Rocky 10 and later, then Fedora, on GNOME, with SELinux
  enforcing** (Dennis, 2026-12-22). Why: that is what enterprise Linux ships, it is steadier, and
  its simplicity suits people arriving from other systems. Phosphor Docs should also work on KDE, and
  nothing is done to prevent it, but GNOME decides when the two disagree. No package may ask a
  user to loosen SELinux: the RPM installs into the standard library folder, which gets the right
  labels without a policy of our own, and `scripts/check-libs.sh` reports the two
  things SELinux objects to in libraries (text relocations and executable stacks).

- **D32. The RPM and the AppImage carry the same folder,** built by `scripts/build-bundle.sh`: a
  private Python, Qt, numpy, QtAwesome and the engine, every one pinned by SHA-256. Why: EL 10 has
  no LibreOffice, and Python and Qt versions differ between EL and each Fedora. Carrying them
  means one RPM installs on both, needs no EPEL or CRB, and behaves the same everywhere. Cost,
  stated plainly: about 800 MB installed, and security fixes to Qt or the engine reach users only
  through a new Phosphor Docs release, so following them is our job. Because everything is fetched
  first and checked, the RPM builds with the network off.
- **D33. The RPM installs with one `dnf` command straight from the GitHub release.** No repository
  to add, no script piped into a shell. Why: it is the shortest path a newcomer can trust. Cost:
  `dnf upgrade` will not find new versions until there is a repository; Copr or the Phosphor store
  will solve that.
- **D34. Flatpak waits for the Phosphor store** (Dennis, 2026-12-22). D20's reasoning about
  Flathub still holds when its turn comes.
- **D35. Testing covers Rocky 10 and Fedora only, for now** (Dennis, 2026-12-22). Why: effort goes
  to the systems that matter most first. Debian, Arch and KDE are not claimed to work.
- **D36. One exception to D21: 0.0.3 was built in Claude's workspace, not on the workstation, and
  published from the workstation** (Dennis, 2026-12-22, "this once"). It was built in clean Rocky 10 containers, the RPM with
  the network off. Why it is written down: anyone checking a release should know where it was made.
  The rule is unchanged; the next release comes from the workstation.

## 0.1.0 (2026-12-22)

- **D37. The engine's dialogs are drawn by one small renderer** (`ui/dialogs.py`). D29 worked: a value
  typed into our window ends up in the saved file. The engine decides which settings exist, their
  limits and what is greyed out; we draw them. One renderer covers every dialog, so each new one costs
  almost nothing. Help buttons, web links and the tabs for Asian typography and custom properties are
  hidden for now. A new engine version can change a dialog, so the tests open each one.
- **D38. Two rows of buttons, not one** (changes D2). One row could not hold what 0.1 brought without
  hiding things. Documents on top, formatting below, as people know it from older word processors.
- **D39. The engine cannot reach the web.** Measured: pasting from a web page made the engine download
  its pictures, and opening an .html file fetched its stylesheet. That tells a website what you are
  doing. Pasted text is now cleaned of everything that points outside, and the engine's own settings
  send any web access to a port on this computer where nothing listens. Two locks, because the first
  only covers the clipboard. LibreOffice itself is not changed; these are settings in our own profile.
- **D40. Saving a protected file warns first.** Phosphor Docs can read an encrypted file but not yet write
  one. Dropping the password without a word would be the worst outcome, so it asks, and the safe answer
  is the default.
- **D41. Printing sends a PDF to CUPS with its own `lp` command.** The preview and the paper come from
  the same file, so they cannot differ, and every printer the desktop knows works. Qt's print module
  would have redrawn the page a second way. The preview is drawn by PDFium through pypdfium2 (4 MB,
  BSD and Apache licences).
- **D42. Safety copies live in a private folder, never beside the document.** Readable by you only,
  removed when you save or close, offered back after a crash as a new unsaved document so the original
  is never overwritten.
- **D43. 0.0.3 is not published.** Its packages carried a licence overview copied from Phosphor Burn:
  the script that writes it held two versions and used the wrong one. The self-test now checks this,
  and 0.1.0 takes its place. The exception in D36 was for 0.0.3 only, so 0.1.0 is built and published
  from the workstation as usual.
- **D44. Phosphor Docs names its document before every engine call.** The engine keeps one current view for
  the whole program and opens dialogs only for that one; closing any other document cleared it, and
  dialogs silently stopped. Found by the packages' self-test, not by the test suite, which now covers it.
  Related: the engine's PDF writer crashes if the keyboard focus was left in a closed document. Before
  every PDF, `pdd_settle` moves the focus to ours and waits for the engine to say it is done, instead of
  hoping a short pause is enough. Stressed with 168 exports on fully loaded processors: no crash.

## 0.1.1 (2026-12-22)

- **D45. The font box is a drop-down, not a text field.** On first use Dennis took it for a box you
  type in, and so would anyone. A click anywhere on it opens the list.
- **D46. The RPM and `install.sh` must not both be installed.** A copy from `install.sh` lives in the
  home folder and wins over the RPM, in the terminal and in the menu, so a new version seems to change
  nothing. The README says to remove it first.
- **D47. Phosphor Docs clears `NO_PROXY` for itself before the engine starts.** The engine is kept offline by a
  proxy that isn't there (`_SAFE` in `engine/lok.py`), and a `NO_PROXY` list, common on work computers, lets it go
  around that for the addresses listed. Found 2026-12-23 because the test machine has such a list and the workstation
  doesn't; the tests now always set one. A browser opened from Phosphor Docs may not see the list either.
- **D48. Tests wait for what the engine reports, not for a fixed time.** The word count arrives about 0.8 s
  after typing. A test that allowed exactly 0.8 s stopped the 0.1.1 build on the workstation.

## 0.1.2 (2026-12-30), the bug pass

- **D49. "Disable active content" is off, because it deletes charts.** The engine setting
  `Security/Scripting/DisableActiveContent` sounds like a safety lock. Measured: with it on, every chart is
  removed from a document while it opens. Saving as .docx then crashes the engine, and saving as .odt writes
  the file without the chart. The engine's own notes say it covers embedded objects and DDE, and a chart is
  an embedded object. Macros stay off through their own settings (macro execution disabled, macro security at
  its highest), and links are never updated (Writer's `Update/Link` at "never"). The setting is written
  as "false" at every start, not just left out, because profiles from 0.1.1 hold it as "true".
- **D50. The engine gets typing, moving and deleting, and no other key.** Behind our menus the engine kept
  LibreOffice's whole keyboard. Tried one by one: four combinations ended the program, others opened
  LibreOffice windows we don't draw, put comments or formula objects into the text, or left typing dead.
  A list of bad keys would miss the next one, so it is the other way round: the page passes on text, the
  arrow and paging keys, Backspace, Delete, Enter, Tab and Escape. Every shortcut is a menu entry of
  ours, so Help > Keyboard Shortcuts, built from the menus, is always the whole truth.
- **D51. One document, one window, one process.** New and Open start another Phosphor Docs. Why: the engine
  can crash, and then it takes its whole process with it; this way it takes one document. The cost is
  memory, about one engine per open document. The windows know of each other through small files and
  named pipes in the session's private folder (`$XDG_RUNTIME_DIR/phosphor-doc-doc`, yours only), not
  through a network socket: the test that forbids network code in Phosphor Docs stays as strict as it was.
- **D52. A file is open in one window only.** Two windows on one file each saved over the other, silently.
  Opening a file that a window already has brings that window forward. A save is refused when another
  window holds the target, and asks first when the file changed on disk since it was read.
- **D53. Phosphor Docs looks a file over before the engine sees it.** A cut-off .docx, a .zip that is no
  document, broken XML inside a document, or raw bytes make the engine wait forever, inside a call we
  cannot interrupt. `opening.py` checks what it can cheaply: the archive is whole, it says it is a text
  document, its main part is well-formed; PDFs, pictures, archives and spreadsheets are named for what
  they are. Old binary formats pass through unchecked, because we can't judge them.
- **D54. If the engine still hangs, a second small program offers the way out.** The window itself is
  frozen while the engine loads, so it can't show a button. `stuck.py` starts a helper that waits twelve
  seconds, then asks: keep waiting, or stop opening. Stopping ends that one window; with D51, nothing else.
- **D55. Text files are read as what they are, and saved as UTF-8.** The engine guessed, and guessed
  wrong for old Windows text. Phosphor Docs decodes (UTF-8, UTF-16 by its mark, then Windows-1252) and hands
  the engine a UTF-8 copy. The window says which it read, and that saving writes UTF-8.
- **D56. Answers to the engine's dialogs go on their own thread.** The engine takes a button press and
  does not come back until its handler is done. When the handler opens a second window ("The spellcheck
  is complete"), it waits for an answer the frozen window can never give. The window now waits a quarter
  of a second and then carries on while the engine finishes.
- **D57. Text goes in as text, not as keys.** A key event carries one 16-bit unit, so an emoji arrived
  as half a character. Anything longer than one unit, and everything from an input method, uses the
  engine's text-input call, which is also what shows a composition while it is being typed.
- **D58. "Check for Updates" asks the system, when clicked, and never says "newest" unless it knows.**
  This is the suite's rule of 2026-12-30, with Phosphor Mic as the reference. PackageKit is asked first
  (`pkcon -p get-updates`): it is the service behind Software and Discover and holds the repositories'
  keys. dnf is asked only where PackageKit is missing or fails, and there an ordinary account can get
  "nothing to update" while dnf prints that it skipped our repository; that is shown as "couldn't
  check". Nothing is asked unless you click; no key is accepted, no refresh forced, nothing installed.
  The update itself happens in Software (Discover on KDE), with its signature check. A copy not
  installed as a package gets a link to the releases page instead. A copy installed from one downloaded
  .rpm is carried by no software source, so "nothing is waiting" would be true and worthless: dnf's own
  records say where a package came from, and such a copy is told how to add the repository. This changes "no update check" in
  D22 to "none that you didn't ask for".
- **D59. Recent files are kept, and can be turned off.** Twelve paths in a file only you can read
  (`~/.local/state/phosphor-doc-doc/recent.json`). Turning it off in Settings empties it.
- **D60. A new document's styles are ours.** Title and Heading 1 to 3 share the body's family (Carlito)
  at 26, 20, 16 and 13 points. The engine follows every heading with its own "Body Text" style, which had
  a different gap and line height; in a new document it now looks exactly like Body and is shown as Body.
  Documents from elsewhere keep their own styles untouched; there too the style box says Body for
  "Body Text", though the two can differ in such a file.
- **D61. American spelling in the window** (Center, Color). The suite is written for a US audience first.
  Claude chose this during the bug pass; it is one search to change back.
- **D62. A document is not closed while an answer to one of its dialogs is still inside the engine.**
  The first build of 0.1.2 on the workstation stopped in the tests after 35 of 151, with no report: the engine had
  ended the process. The same commit passed all 151 three times in the cloud workspace, which has two
  processors; the workstation has twenty-four threads. D56 put dialog answers on a thread of their own, and
  nothing stopped the window from closing the document under such an answer. `Document.close` now
  waits for answers in flight (ten seconds at most, then it leaves the document to the engine instead
  of freeing it), and an answer for a closed document is dropped. **This cause is the likeliest one, not
  a proven one:** the fault could not be reproduced off the workstation, not by removing the wait and not with a
  real input-method service running. The second build on the workstation, with this change, ran all
  152 tests to the end. So the test run now writes down which test is running and keeps
  the engine's own messages (`scripts/run-tests.sh`), and prints both when a run ends badly.
- **D63. The update check and the listing follow the suite's software-manager rules,** which are public
  in SOFTWARE-MANAGERS.md of The-Cate-Tech/phosphor-packages. TESTING.md says which software managers and
  desktops were really tried.
- **D64. The tests are run as an ordinary account before a release, not only as root.** Root may write
  anywhere, so tests about refused saves say nothing as root. One such test was wrong from the day it
  was written and only the workstation, where Dennis is an ordinary user, showed it (2026-12-31).

## 0.1.3 (2027-01-01), the name

- **D65. The program is called Phosphor Docs** (Dennis, 2026-12-31; replaces D25's "Phosphor Doc-Docs").
  Why: "Doc-Docs" confused people. "Docs" is an ordinary word for what the program makes; Dennis's
  comparison is "dumpster", a word everybody uses whatever its history as a brand. D25 has the
  earlier note on the word. Nobody has done a trademark search, and this is not legal advice.
  - **Changed:** the shown name everywhere; the package, `phosphor-docs`; the repository,
    `The-Cate-Tech/phosphor-docs`; the command, `phosphor-docs`; the folder the package installs into;
    the AppImage's file name.
  - **Kept on purpose:** the command `phosphor-doc-doc` as a second name (Phosphor Calculator and
    Phosphor Notes start the program by it); the folders for settings, recent files, safety copies and
    the engine; the app ID `io.github.the_cate_tech.PhosphorDocDoc`; the menu entry's file name and the
    icon's. Each of these is something an installed computer already points at: a pinned icon, an
    "open with" choice, a saved setting. Changing them would lose that for no gain anyone can see.
    This is the suite's rule for renames (phosphor-packages, DECISIONS P14; Phosphor Terminal went
    the same way).
  - **Kept because nobody sees it:** the Python package `phosphor_doc_doc` and the `PDD_` names in the
    scripts. The test copy of this program, P-Docs (Beta), merges fixes from here, and a renamed
    package would turn every merge into a conflict.
  - **How an installed copy changes over:** the package says it provides and obsoletes
    `phosphor-doc-doc`, so dnf and the software apps replace the old package by themselves, and
    `dnf install phosphor-doc-doc` still finds this one.
  - **0.1.2 went out under the old name, and 0.1.3 went out saying it hadn't.** The plan written
    here first was to leave 0.1.2 a draft, because its own "Check for Updates" looks for its own
    package name and so calls itself the newest while the renamed version waits (seen with a real
    PackageKit). On 2027-01-01 Dennis published 0.1.2 at 14:29, the repository got its new name two
    minutes later, and 0.1.3 was built from the text as it then stood and published at 15:11. So the
    0.1.3 package, its store text, its own changelog and its release notes say 0.1.2 was never
    published. That is wrong. A published release is never changed: the text is corrected in this
    repository (CHANGELOG, Unreleased), and the package's copy follows with the next version.
    What it means for people: on 0.1.2 that one button says "newest" although 0.1.3 is there.
    Software, Discover and dnf go by what the new package replaces, not by that button, and bring
    0.1.3 by themselves (seen from the live repository). 0.1.2 was the newest version for 42 minutes.
  - **For the next rename, anywhere in the suite:** don't publish a version that has an update check
    shortly before its package gets a new name. And between handing a rename over and running it,
    publish nothing for that app: the hand-over's text is written for the state it was made in.
- **D66. The package doesn't say which computer built it.** rpm writes the build computer's network name
  into every package. The spec now sets it to `localhost`. Found on 2026-12-31's build, which carried
  the workstation's name on the home network.

## 2027-01-02, no computer's own name

- **D67. Nothing here names one of the maintainer's computers or accounts** (the suite's rule of
  2027-01-01; the public text is SECURITY-AUDITS.md in phosphor-suite). Not a host name, with or
  without a network's ending; not an account's prompt or home folder; not a home or tailnet address:
  not in a file, a test, a picture or a commit's text.
  - **What was here:** these pages had called the computer that builds the releases by its own name
    since December, as a nickname, on 29 lines of six files. They now say "the workstation". No
    address, prompt or home folder was found, and every commit and tag is signed with GitHub's
    no-reply address.
  - **What keeps it out:** `tests/test_no_local_names.py`, the same test as Phosphor Local AI's. It
    can't know the real names and must not, so it holds every file to a short list of made-up ones
    and fails on any other prompt, home folder, tailnet name or address. It can't see a plain
    nickname, a picture or a commit message: anything taken from a terminal, a log or a screenshot
    is given made-up names before it reaches a file. And D66 keeps the name out of the package.
  - **What stays as it was:** six earlier commit messages, and the copies of these pages inside the
    packages of 0.1.1 to 0.1.3, still carry the name. Published history and published releases
    aren't changed; whether that history is rewritten is Dennis's decision, as it was for the other
    repositories.
