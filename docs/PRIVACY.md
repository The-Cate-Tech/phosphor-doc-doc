# Privacy

**Doc-Docs has no telemetry, no analytics, no crash reporting, no update check and no
account.** It does not contain code that opens a network connection.

## What it writes to your disk

- The documents you save, where you save them.
- `~/.config/phosphor-doc-doc/`: the engine's private profile and a generated font list.
- `~/.cache/phosphor-doc-doc/`: the downloaded engine archive (install from source only).
- A temporary blank file for each new untitled document, in the system temp folder.

## The engine

The engine is LibreOffice. LibreOffice the application can check for updates; Doc-Docs
prevents that in two ways:

1. The engine's online-update module is not unpacked (`scripts/fetch_engine.py` skips it).
2. Doc-Docs runs the engine as a library, not as the LibreOffice application, so the
   application's start-up jobs (update check, first-run wizard, crash reporter) never run.

The engine's `versionrc` file still contains LibreOffice's update address, because Doc-Docs
does not edit the engine's files. With the update module absent, nothing reads it.

Documents can contain links to remote content (a linked image on a web server, for
example). **Not yet verified:** whether the engine fetches such content when a document is
opened in Doc-Docs. Until it is tested and, if needed, blocked, treat documents from
strangers the way you would in any office suite.

## What has and has not been verified

- Verified by reading the code: Doc-Docs' own code imports no networking module.
- Verified by the fetch script's tests: the update module is never unpacked.
- **Not yet verified by measurement:** that the running program opens no sockets. This
  needs a run under a network monitor on a real machine and is on the ROADMAP before any
  release. Phosphor's network-activity view is the natural tool.

## The one time the network is used

Installing from source downloads the engine from The Document Foundation and Python
packages from PyPI. That is the installer, at your request, not the program. The planned
AppImage, tarball and Flatpak contain everything and need no download after you have them.

## Local AI (planned)

When it exists it will run entirely on your machine, with a model file you load yourself.
Nothing you write will leave the computer. This page will be updated with exactly how.
