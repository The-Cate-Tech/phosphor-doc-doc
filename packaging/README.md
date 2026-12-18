# Packaging

**Status: not built yet.** Planned for after the word processor is finished (ROADMAP).
Decisions D19 to D21 in docs/DECISIONS.md.

Three packages, all published on GitHub releases, all carrying the engine:

| package | for | notes |
|---|---|---|
| AppImage | one file, any x86_64 distro with glibc 2.34+ | Follow Phosphor Burn's `scripts/build-appimage.sh`: pinned CPython from python-build-standalone, wheels by hash, trimmed, licence notices generated for exactly what is inside, update information for AppImageUpdate, a sources archive beside it. Add: `scripts/fetch_engine.py` into the AppDir, the shim compiled in the build, `PDD_ENGINE` set by AppRun. |
| tarball | unpack-and-run, no FUSE needed | The same tree as the AppDir with a `phosphor-doc-doc` launcher script and the install/uninstall steps for the menu entry. |
| Flatpak | Flathub later (D20) | App ID in the suite's pattern (Pt uses `io.github.the_cate_tech.Pt`). Open question: Flathub builds from source, and LibreOffice is a very heavy build. Check whether the engine can come from the existing `org.libreoffice.LibreOffice` Flatpak as a base or extension before attempting a from-source module. A local, non-Flathub Flatpak can bundle the official binaries. |

Expect each package to be several hundred MB: the engine alone is about 500 MB unpacked.
Trimming it further (unused filters, extra fonts, locales) is worth measuring.

Building needs the workstation or CI: the development container these files were written
in could not download the standalone CPython the AppImage build uses.
