# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""Write the licence notices for everything inside the bundle the RPM and the AppImage carry (D32).

Run by scripts/build-bundle.sh after the bundle is trimmed. It fails, and so fails the build,
if a notice it needs is missing: a package without its notices is not shipped.

    python3 bundle_notices.py BUNDLE DOC_DIR PBS_DIR QT_SRC [QT_SRC...]

BUNDLE   the bundle folder, already trimmed (so only what ships is looked at)
DOC_DIR  where the notices go (doc/ inside the bundle)
PBS_DIR  the "python" folder of python-build-standalone's full archive for the same build:
         PYTHON.json and licenses/
QT_SRC   Qt source checkouts (qtbase, qtsvg) at the version PySide6 was built from; only the
         qt_attribution.json files and LICENSES/ are needed
"""

from __future__ import annotations

import json
import os
import re
import shutil
import sys
from pathlib import Path

PY = "python3.12"

# Qt source folders whose third-party code is not in the libraries shipped here: tests, other
# platforms, build tools.
QT_SKIP = re.compile(r"/(tests|examples|util|testlib|testinternal|android|wasm|wintab|cocoa|"
                     r"D3D12MemoryAllocator|gradle|cmake)/|^cmake/")


def die(msg: str) -> None:
    print(f"notices: {msg}", file=sys.stderr)
    raise SystemExit(1)


def copy(src: Path, dest: Path) -> None:
    if not src.is_file():
        die(f"missing licence file {src}")
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dest)


def python_notices(appdir: Path, pbs: Path, out: Path) -> list[str]:
    """CPython and the libraries python-build-standalone compiled into it, for the parts that
    are still in the AppDir after trimming."""
    info = json.loads((pbs / "PYTHON.json").read_text())
    dyn = appdir / "python/lib" / PY / "lib-dynload"
    shipped_so = {p.name.split(".")[0] for p in dyn.glob("*.so")}
    paths: set[str] = {info["license_path"]}
    tag = os.environ.get("PBS_RELEASE", "")
    if not tag:
        die("PBS_RELEASE (the python-build-standalone release) is not set")
    names = [f"CPython {info['python_version']} ({' / '.join(info['licenses'])}), "
             f"python-build-standalone release {tag}"]
    for ext, variants in sorted(info["build_info"]["extensions"].items()):
        v = variants[0]
        built_in = v.get("in_core") or not v.get("shared_lib")
        if not built_in and ext not in shipped_so:
            continue  # removed when the AppDir was trimmed
        for lp in v.get("license_paths") or []:
            paths.add(lp)
        if v.get("licenses"):
            names.append(f"{ext}: {', '.join(v['licenses'])}")
    for lp in sorted(paths):
        copy(pbs / lp, out / "python" / Path(lp).name)
    return names


def qt_attributions(srcs: list[Path], out: Path) -> list[dict]:
    entries: list[dict] = []
    for src in srcs:
        for f in sorted(src.rglob("qt_attribution.json")):
            rel = f.relative_to(src).as_posix()
            if QT_SKIP.search("/" + rel):
                continue
            data = json.loads(f.read_text(encoding="utf-8"), strict=False)
            for e in data if isinstance(data, list) else [data]:
                lic_files = e.get("LicenseFiles") or ([e["LicenseFile"]] if e.get("LicenseFile") else [])
                texts = []
                for lf in lic_files:
                    p = f.parent / lf
                    if p.is_file():
                        texts.append(p.read_text(encoding="utf-8", errors="replace"))
                ids = re.findall(r"[A-Za-z0-9.+-]+(?:-[A-Za-z0-9.+-]+)*", e.get("LicenseId", ""))
                for i in ids:
                    if i in ("AND", "OR", "WITH"):
                        continue
                    lp = src / "LICENSES" / f"{i}.txt"
                    if lp.is_file():
                        copy(lp, out / "qt" / "LICENSES" / lp.name)
                entries.append({"module": src.name, "path": rel, "name": e.get("Name", e.get("Id")),
                                "version": e.get("Version", ""), "license": e.get("LicenseId", ""),
                                "copyright": e.get("Copyright", ""), "texts": texts})
    if not entries:
        die("no qt_attribution.json found: is the Qt source checkout there?")
    return entries


def main(argv: list[str]) -> int:
    if len(argv) < 5:
        die(__doc__ or "usage")
    appdir, doc, pbs = Path(argv[1]), Path(argv[2]), Path(argv[3])
    qt_srcs = [Path(a) for a in argv[4:]]
    out = doc / "licenses"
    out.mkdir(parents=True, exist_ok=True)

    py = python_notices(appdir, pbs, out)

    # Qt and PySide6 are used under LGPL-3.0-only, which also needs the GPL-3.0 text.
    copy(qt_srcs[0] / "LICENSES" / "LGPL-3.0-only.txt", out / "LGPL-3.0-only.txt")
    copy(qt_srcs[0] / "LICENSES" / "GPL-3.0-only.txt", out / "GPL-3.0-only.txt")
    qt = qt_attributions(qt_srcs, out)
    with (out / "qt" / "ATTRIBUTIONS.txt").open("w", encoding="utf-8") as fh:
        fh.write("Third-party code in Qt (qtbase, qtsvg) at the version the Qt libraries in this\n"
                 "package were built from, as Qt itself records it in its qt_attribution.json\n"
                 "files. Folders plainly used only in tests, tools or on other systems are left\n"
                 "out; a few entries that are not compiled into the Linux libraries may remain.\n"
                 "Licence texts by SPDX id are in LICENSES/.\n\n")
        for e in sorted(qt, key=lambda x: x["name"].lower()):
            cr = e["copyright"]
            cr = "\n".join(cr) if isinstance(cr, list) else cr
            fh.write(f"== {e['name']} {e['version']}  ({e['license']})\n   from {e['module']}/{e['path']}\n")
            if cr:
                fh.write("".join(f"   {line}\n" for line in cr.strip().splitlines()))
            for t in e["texts"]:
                fh.write("\n" + t.strip() + "\n")
            fh.write("\n")

    sp = appdir / "python/lib" / PY / "site-packages"
    # The other Python packages: every licence file their own metadata carries.
    for name in ("numpy", "qtawesome", "qtpy", "packaging"):
        found = [(d, f) for d in sp.iterdir() if d.name.lower().startswith(name + "-") and d.name.endswith(".dist-info")
                 for f in d.rglob("*") if f.is_file() and re.search(r"licen[cs]e|copying|notice", f.name, re.I)]
        if not found:
            die(f"{name}'s licence is not in its dist-info")
        for d, f in found:
            copy(f, out / name / f.relative_to(d).as_posix().replace("/", "_"))
    # The engine keeps its own notices beside it; they must be there.
    for name in ("LICENSE", "NOTICE", "PDD-ENGINE.txt"):
        if not (appdir / "engine" / name).is_file():
            die(f"the engine's {name} is missing")

    if (sp / "PySide6/Qt/lib/libxcb-cursor.so.0").exists() and not (out / "libxcb-cursor").is_dir():
        die("libxcb-cursor is bundled but its licence was not copied")

    # ICU, shipped by PySide6 as libicu*.so: Unicode-3.0.
    if list(sp.glob("PySide6/Qt/lib/libicu*")):
        copy(qt_srcs[0] / "LICENSES" / "Unicode-3.0.txt", out / "icu" / "Unicode-3.0.txt")

    (out / "README.txt").write_text(
        "Licences of everything inside Phosphor Doc-Docs\n"
        "===============================================\n\n"
        "Phosphor Doc-Docs: GPL-3.0-or-later, ../LICENSE\n\n"
        "LibreOffice (the document engine, unmodified): MPL-2.0. Its LICENSE, NOTICE and\n"
        "CREDITS.fodt are in the engine/ folder and cover every library, font and dictionary in it.\n\n"
        "Qt 6 and Qt for Python (PySide6, shiboken6): LGPL-3.0-only, LGPL-3.0-only.txt with\n"
        "GPL-3.0-only.txt. Third-party code inside Qt: qt/ATTRIBUTIONS.txt, texts in qt/LICENSES/.\n"
        "Qt's libraries are separate .so files under python/lib/" + PY + "/site-packages/PySide6/Qt/lib,\n"
        "so you can replace them with your own build of Qt.\n\n"
        "ICU (libicu*.so, shipped with PySide6): Unicode-3.0, icu/Unicode-3.0.txt\n\n"
        + ("libxcb-cursor (beside Qt's libraries, for X11): MIT, libxcb-cursor/\n\n"
           if (out / "libxcb-cursor").is_dir() else "") +
        "numpy: BSD-3-Clause and the licences of its bundled parts, numpy/\n"
        "QtAwesome (with the Phosphor Icons font): MIT, qtawesome/.  QtPy: MIT, qtpy/.\n"
        "packaging: Apache-2.0 OR BSD-2-Clause, packaging/\n"
        "Inter and Courier Prime: SIL OFL 1.1, texts beside the fonts in phosphor_doc_doc/fontfiles/\n\n"
        "CPython and the libraries compiled into it (python-build-standalone): texts in python/\n"
        + "".join(f"  {n}\n" for n in py)
        + "\nWhere to get the source of all of it: ../SOURCES.txt\n", encoding="utf-8")
    print(f"notices: {msg}", file=sys.stderr)
    raise SystemExit(1)


def copy(src: Path, dest: Path) -> None:
    if not src.is_file():
        die(f"missing licence file {src}")
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dest)


def python_notices(appdir: Path, pbs: Path, out: Path) -> list[str]:
    """CPython and the libraries python-build-standalone compiled into it, for the parts that
    are still in the AppDir after trimming."""
    info = json.loads((pbs / "PYTHON.json").read_text())
    dyn = appdir / "python/lib" / PY / "lib-dynload"
    shipped_so = {p.name.split(".")[0] for p in dyn.glob("*.so")}
    paths: set[str] = {info["license_path"]}
    tag = os.environ.get("PBS_RELEASE", "")
    if not tag:
        die("PBS_RELEASE (the python-build-standalone release) is not set")
    names = [f"CPython {info['python_version']} ({' / '.join(info['licenses'])}), "
             f"python-build-standalone release {tag}"]
    for ext, variants in sorted(info["build_info"]["extensions"].items()):
        v = variants[0]
        built_in = v.get("in_core") or not v.get("shared_lib")
        if not built_in and ext not in shipped_so:
            continue  # removed when the AppDir was trimmed
        for lp in v.get("license_paths") or []:
            paths.add(lp)
        if v.get("licenses"):
            names.append(f"{ext}: {', '.join(v['licenses'])}")
    for lp in sorted(paths):
        copy(pbs / lp, out / "python" / Path(lp).name)
    return names


def qt_attributions(srcs: list[Path], out: Path) -> list[dict]:
    entries: list[dict] = []
    for src in srcs:
        for f in sorted(src.rglob("qt_attribution.json")):
            rel = f.relative_to(src).as_posix()
            if QT_SKIP.search("/" + rel):
                continue
            data = json.loads(f.read_text(encoding="utf-8"), strict=False)
            for e in data if isinstance(data, list) else [data]:
                lic_files = e.get("LicenseFiles") or ([e["LicenseFile"]] if e.get("LicenseFile") else [])
                texts = []
                for lf in lic_files:
                    p = f.parent / lf
                    if p.is_file():
                        texts.append(p.read_text(encoding="utf-8", errors="replace"))
                ids = re.findall(r"[A-Za-z0-9.+-]+(?:-[A-Za-z0-9.+-]+)*", e.get("LicenseId", ""))
                for i in ids:
                    if i in ("AND", "OR", "WITH"):
                        continue
                    lp = src / "LICENSES" / f"{i}.txt"
                    if lp.is_file():
                        copy(lp, out / "qt" / "LICENSES" / lp.name)
                entries.append({"module": src.name, "path": rel, "name": e.get("Name", e.get("Id")),
                                "version": e.get("Version", ""), "license": e.get("LicenseId", ""),
                                "copyright": e.get("Copyright", ""), "texts": texts})
    if not entries:
        die("no qt_attribution.json found: is the Qt source checkout there?")
    return entries


def main(argv: list[str]) -> int:
    if len(argv) < 5:
        die(__doc__ or "usage")
    appdir, doc, pbs = Path(argv[1]), Path(argv[2]), Path(argv[3])
    qt_srcs = [Path(a) for a in argv[4:]]
    out = doc / "licenses"
    out.mkdir(parents=True, exist_ok=True)

    py = python_notices(appdir, pbs, out)

    # Qt and PySide6 are used under LGPL-3.0-only, which also needs the GPL-3.0 text.
    copy(qt_srcs[0] / "LICENSES" / "LGPL-3.0-only.txt", out / "LGPL-3.0-only.txt")
    copy(qt_srcs[0] / "LICENSES" / "GPL-3.0-only.txt", out / "GPL-3.0-only.txt")
    qt = qt_attributions(qt_srcs, out)
    with (out / "qt" / "ATTRIBUTIONS.txt").open("w", encoding="utf-8") as fh:
        fh.write("Third-party code in Qt (qtbase, qtsvg) at the version the Qt libraries in this\n"
                 "package were built from, as Qt itself records it in its qt_attribution.json\n"
                 "files. Folders plainly used only in tests, tools or on other systems are left\n"
                 "out; a few entries that are not compiled into the Linux libraries may remain.\n"
                 "Licence texts by SPDX id are in LICENSES/.\n\n")
        for e in sorted(qt, key=lambda x: x["name"].lower()):
            cr = e["copyright"]
            cr = "\n".join(cr) if isinstance(cr, list) else cr
            fh.write(f"== {e['name']} {e['version']}  ({e['license']})\n   from {e['module']}/{e['path']}\n")
            if cr:
                fh.write("".join(f"   {line}\n" for line in cr.strip().splitlines()))
            for t in e["texts"]:
                fh.write("\n" + t.strip() + "\n")
            fh.write("\n")

    sp = appdir / "python/lib" / PY / "site-packages"
    # The other Python packages: every licence file their own metadata carries.
    for name in ("numpy", "qtawesome", "qtpy", "packaging"):
        found = [(d, f) for d in sp.iterdir() if d.name.lower().startswith(name + "-") and d.name.endswith(".dist-info")
                 for f in d.rglob("*") if f.is_file() and re.search(r"licen[cs]e|copying|notice", f.name, re.I)]
        if not found:
            die(f"{name}'s licence is not in its dist-info")
        for d, f in found:
            copy(f, out / name / f.relative_to(d).as_posix().replace("/", "_"))
    # The engine keeps its own notices beside it; they must be there.
    for name in ("LICENSE", "NOTICE", "PDD-ENGINE.txt"):
        if not (appdir / "engine" / name).is_file():
            die(f"the engine's {name} is missing")

    if (sp / "PySide6/Qt/lib/libxcb-cursor.so.0").exists() and not (out / "libxcb-cursor").is_dir():
        die("libxcb-cursor is bundled but its licence was not copied")

    # ICU, shipped by PySide6 as libicu*.so: Unicode-3.0.
    if list(sp.glob("PySide6/Qt/lib/libicu*")):
        copy(qt_srcs[0] / "LICENSES" / "Unicode-3.0.txt", out / "icu" / "Unicode-3.0.txt")

    (out / "README.txt").write_text(
        "Licences of everything inside this AppImage\n"
        "===========================================\n\n"
        "Phosphor Burn: GPL-3.0-or-later, ../LICENSE\n\n"
        "Qt 6 and Qt for Python (PySide6, shiboken6): LGPL-3.0-only, LGPL-3.0-only.txt with\n"
        "GPL-3.0-only.txt. Third-party code inside Qt: qt/ATTRIBUTIONS.txt, texts in qt/LICENSES/.\n"
        "Qt's libraries are separate .so files under usr/python/lib/" + PY + "/site-packages/\n"
        "PySide6/Qt/lib. To use your own build of Qt, run the AppImage with --appimage-extract and\n"
        "replace them.\n\n"
        "ICU (libicu*.so, shipped with PySide6): Unicode-3.0, icu/Unicode-3.0.txt\n\n"
        + ("libxcb-cursor (beside Qt's libraries, for X11): MIT, libxcb-cursor/\n\n"
           if (out / "libxcb-cursor").is_dir() else "") +
        "pycdlib: LGPL-2.1-only, pycdlib/COPYING-LGPL-2.1.txt (used under its section 3; see\n"
        "docs/LICENSING.md in the source)\n\n"
        "CPython and the libraries compiled into it (python-build-standalone): texts in python/\n"
        + "".join(f"  {n}\n" for n in py)
        + "\nWhere to get the source of all of it: ../SOURCES.txt\n", encoding="utf-8")
    print(f"notices: {len(qt)} Qt attributions, {len(py)} Python parts, written to {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
