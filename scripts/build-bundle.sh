#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
# Build the one self-contained folder that both the RPM and the AppImage carry (DECISIONS D32):
#
#   DEST/bin/phosphor-doc-doc   the launcher
#   DEST/python/                CPython, Qt (PySide6), numpy, QtAwesome and Doc-Docs itself, trimmed
#   DEST/engine/                LibreOffice, official and unmodified
#   DEST/doc/                   licences, notices, SOURCES.txt
#
#   scripts/build-bundle.sh DEST          DEST must not exist yet
#
# Works offline from vendor/ (scripts/fetch-vendor.sh fills it). Needs: bash, gcc, python3,
# readelf. BUNDLE_XCB_CURSOR=1 also carries libxcb-cursor from this machine (the AppImage does;
# the RPM asks dnf for it instead).
set -euo pipefail
SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
. "$SRC/scripts/pins.sh"
[ $# -eq 1 ] || die "usage: scripts/build-bundle.sh DEST"
[ ! -e "$1" ] || die "$1 already exists; give a new folder"
V="$SRC/vendor"
[ -d "$V/wheels" ] || die "vendor/ is missing: run scripts/fetch-vendor.sh first"
mkdir -p "$1"; D="$(cd "$1" && pwd)"
VERSION="$(app_version "$SRC")"

say "Phosphor Doc-Docs $VERSION: CPython $PY_FULL"
echo "$PBS_SHA_INSTALL  $V/$PY_INSTALL" | sha256sum -c --quiet -
tar xzf "$V/$PY_INSTALL" -C "$D"                      # -> python/
PYBIN="$D/python/bin/python3"
SP="$D/python/lib/python$PY/site-packages"

say "Python packages (hash-checked again) and Doc-Docs"
PIP_ROOT_USER_ACTION=ignore "$PYBIN" -I -m pip install --quiet --no-cache-dir --disable-pip-version-check \
    --break-system-packages --no-index --find-links "$V/wheels" --no-deps --require-hashes \
    -r "$SRC/packaging/bundle-requirements.txt"
"$SRC/scripts/build-shim.sh"
cp -r "$SRC/src/phosphor_doc_doc" "$SP/"
got_qt="$("$PYBIN" -I -c 'from PySide6.QtCore import qVersion; print(qVersion())')"
[ "$got_qt" = "$QT_VERSION" ] || die "PySide6 brought Qt $got_qt, scripts/pins.sh says $QT_VERSION"

say "The engine"
PDD_ENGINE_ARCHIVE="$(ls "$V"/LibreOffice_*_deb.tar.gz)" python3 "$SRC/scripts/fetch_engine.py" "$D/engine"

mkdir -p "$D/doc/licenses"
if [ "${BUNDLE_XCB_CURSOR:-0}" = 1 ]; then
    cursor=""; lic=""
    for c in /usr/lib64/libxcb-cursor.so.0 /usr/lib/x86_64-linux-gnu/libxcb-cursor.so.0 /usr/lib/libxcb-cursor.so.0; do
        if [ -e "$c" ]; then cursor="$c"; break; fi
    done
    for c in /usr/share/licenses/xcb-util-cursor/COPYING /usr/share/licenses/xcb-util-cursor/LICENSE \
             /usr/share/doc/xcb-util-cursor/COPYING /usr/share/doc/libxcb-cursor0/copyright; do
        if [ -f "$c" ]; then lic="$c"; break; fi
    done
    [ -n "$cursor" ] && [ -n "$lic" ] \
        || die "libxcb-cursor or its licence is not on this machine. Rocky/Fedora: sudo dnf install xcb-util-cursor"
    cp -L "$cursor" "$SP/PySide6/Qt/lib/libxcb-cursor.so.0"
    mkdir -p "$D/doc/licenses/libxcb-cursor"; cp "$lic" "$D/doc/licenses/libxcb-cursor/"
fi

say "Removing what the app never loads"
python3 "$SRC/scripts/bundle_trim.py" "$D"

say "Licences and notices"
cp "$SRC/LICENSE" "$SRC/THIRD-PARTY.md" "$SRC/TRADEMARKS.md" "$D/doc/"
PBS_RELEASE="$PBS_RELEASE" python3 "$SRC/scripts/bundle_notices.py" "$D" "$D/doc" "$V/python-notices" "$V/qt/qtbase" "$V/qt/qtsvg"
LO="$(sed -n 's/^VERSION = "\(.*\)"/\1/p' "$SRC/scripts/fetch_engine.py")"
cat > "$D/doc/SOURCES.txt" <<TXT
Phosphor Doc-Docs $VERSION: where the source of everything in this package is.

Phosphor Doc-Docs (GPL-3.0-or-later)
  https://github.com/The-Cate-Tech/phosphor-doc-doc/tree/v$VERSION
LibreOffice $LO (MPL-2.0), the official build, unmodified
  https://download.documentfoundation.org/libreoffice/src/$LO/
Qt $QT_VERSION (LGPL-3.0-only)
  https://download.qt.io/archive/qt/${QT_VERSION%.*}/$QT_VERSION/submodules/
Qt for Python $QT_VERSION: PySide6 and shiboken6 (LGPL-3.0-only)
  https://code.qt.io/cgit/pyside/pyside-setup.git/tag/?h=v$QT_VERSION
ICU (Unicode-3.0), shipped inside the PySide6 wheel
  https://github.com/unicode-org/icu/releases
CPython $PY_FULL and the libraries compiled into it: python-build-standalone $PBS_RELEASE
  https://github.com/astral-sh/python-build-standalone/releases/tag/$PBS_RELEASE
numpy, QtAwesome, QtPy, packaging, pypdfium2 (with PDFium): the versions in packaging/bundle-requirements.txt
  https://pypi.org/

Written offer: for three years from the date of this release, Dennis Godowsky will provide the
complete corresponding source code of the LGPL and MPL parts above, for no more than the cost of
providing it, to anyone who asks at https://github.com/The-Cate-Tech/phosphor-doc-doc/issues
TXT

say "Launcher"
mkdir -p "$D/bin"
cat > "$D/bin/phosphor-doc-doc" <<'SH'
#!/bin/sh
# Phosphor Doc-Docs with its own Python and its own engine, isolated from what this computer has.
HERE="$(dirname "$(dirname "$(readlink -f "$0")")")"
unset PYTHONHOME PYTHONPATH PYTHONSTARTUP
export PDD_ENGINE="$HERE/engine/program"
exec "$HERE/python/bin/python3" -I -m phosphor_doc_doc "$@"
SH
chmod 755 "$D/bin/phosphor-doc-doc"
# unchecked-hash: the folder is read-only once installed, so Python must never want to rewrite these.
"$PYBIN" -I -m compileall -q -f -j 0 --invalidation-mode unchecked-hash -s "$D" -p /phosphor-doc-doc \
    "$D/python/lib/python$PY" >/dev/null 2>&1 || true

say "Does it start and work?"
"$D/bin/phosphor-doc-doc" --selftest
say "Bundle ready: $D ($(du -sh "$D" | cut -f1))"
