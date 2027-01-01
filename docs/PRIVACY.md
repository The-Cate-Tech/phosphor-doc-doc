# Privacy

**Phosphor Docs has no telemetry, no analytics, no crash reporting, no account, and no update check
unless you click one.** Its own code opens no network connection, and the engine inside it is kept
from opening one.

## What it writes to your disk

The folders below are named `phosphor-doc-doc`, the program's name until 0.1.2. They were kept when it
became Phosphor Docs, so nothing you had was lost or left behind under another name.

- The documents you save, where you save them.
- `~/.config/phosphor-doc-doc/`: the engine's private profile and a generated font list,
  and `settings.json`.
- `~/.cache/phosphor-doc-doc/`: the downloaded engine archive (install from source only).
- Safety copies of unsaved work (below).
- `~/.local/state/phosphor-doc-doc/recent.json`: the last twelve files you opened or saved, for
  File > Open Recent. Only you can read it. Settings turns it off, which empties it.
- `~/.local/state/phosphor-doc-doc/opened/`: when you open a text file that isn't UTF-8, a UTF-8
  copy for the engine to read. Removed when the window closes.
- In the session's private folder (`$XDG_RUNTIME_DIR/phosphor-doc-doc/`, gone at log-out): for each open
  window, which file it has, so the same file is never open twice. Nothing else reads it.
- Your name, inside the files you save, only if you enter it in Settings.
- A temporary blank file for each new untitled document, in the system temp folder.

## The engine

The engine is LibreOffice. LibreOffice the application can check for updates; Phosphor Docs
prevents that in two ways:

1. The engine's online-update module is not unpacked (`scripts/fetch_engine.py` skips it).
2. Phosphor Docs runs the engine as a library, not as the LibreOffice application, so the
   application's start-up jobs (update check, first-run wizard, crash reporter) never run.

The engine's `versionrc` file still contains LibreOffice's update address, because Phosphor Docs
does not edit the engine's files. With the update module absent, nothing reads it.

The engine does contain code that can use a network (libcurl). Left alone it would use it in two
places we found: pasting text from a web page downloaded that page's pictures, and opening an
.html file fetched the page's stylesheet. Phosphor Docs stops both, twice over (DECISIONS D39):

1. Pasted text is cleaned before the engine sees it. Anything that points to another computer is
   removed. Links stay as links; nothing follows them.
2. The engine's own settings, in Phosphor Docs' private profile, send any web access to a port on this
   computer where nothing listens. It fails at once.

The same settings switch off macros, and stop documents from updating their links. Embedded objects
such as charts are loaded: until 0.1.1 a setting kept them out, and that deleted charts from documents
(DECISIONS D49).

## Measured on 2026-12-22

A whole session was run with every network call recorded (`strace`): typing, spelling, nine of the
engine's dialogs, pasting web text both ways, a table, saving, PDF, opening a document that links to
a picture on a web server, and the print window.

- **Connections to other computers: none.**
- One connection to this computer's own print service (CUPS, 127.0.0.1 port 631).
- Control run: the same paste with the cleaning bypassed reached for the website before the engine's
  settings were closed, and hits the dead port now. So the recording does catch it.

Opening .html, .rtf, .docx and .odt files that link to a web server produced no request to it.
The tests repeat these checks against a small web server on every run.

What this does not show: it was a container, not a desktop, and it covers the ways in we thought of.
A print job goes wherever your printer is, which may be on your network.

## Safety copies

While a document has unsaved changes, a copy is written every two minutes to
`~/.local/state/phosphor-doc-doc/recovery/`, readable only by you. Saving or closing the document
deletes it. Password-protected documents get none. Settings can change the interval or turn it off.

## When you ask for the network

Three entries in the Help menu, and nothing else in the program, reach outside. Each does it only when
you click it.

- **Check for Updates** asks this computer's own update service (PackageKit, the one behind Software)
  what it already knows is waiting. Only where that service is missing does it run `dnf`, which then
  asks the package repositories this computer uses, as any `dnf` command does. Phosphor Docs sends nothing
  of its own, and it is not run at start-up or on a timer. It also reads, from this computer's own
  records, whether this copy came from a repository or from a single file.
- **Report a Problem** and the releases link open a page on GitHub in your web browser. Nothing is filled
  in or sent for you.

## The other time the network is used

Installing from source downloads the engine from The Document Foundation and Python
packages from PyPI. That is the installer, at your request, not the program. The RPM
and the AppImage contain everything and need no download after you have them.

## The local model (planned for 0.3)

Built in, and off until you load a model file yourself (DECISIONS D28).

- It runs on this computer. Nothing you write leaves it.
- It sees the text you select for it, or the document if you ask about the document.
- Its edits are proposals, shown as tracked changes, that you accept or refuse.
- Ejecting it stops it and removes every model feature from the window.

This page will say exactly how the program talks to it when it exists.
