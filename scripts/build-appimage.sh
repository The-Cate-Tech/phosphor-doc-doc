#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
# Build dist/Phosphor-Doc-Docs-x86_64.AppImage from vendor/ (fetched first if missing).
#
# Needs what build-bundle.sh needs, plus xcb-util-cursor and curl. APPIMAGETOOL=/path uses a tool
# you already have. The app never checks for updates; the AppImage only carries the address where
# tools like AppImageUpdate can look, if zsyncmake is installed.
set -euo pipefail
SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
. "$SRC/scripts/pins.sh"
VERSION="$(app_version "$SRC")"
NAME="Phosphor-Doc-Docs-x86_64.AppImage"
OUT="$SRC/dist"; mkdir -p "$OUT"
WORK="$(mktemp -d -t pdd-appimage.XXXXXX)"; trap 'rm -rf "${WORK:?}"' EXIT
A="$WORK/Phosphor-Doc-Docs.AppDir"
mkdir -p "$A/usr/lib" "$A/usr/share/applications" "$A/usr/share/metainfo" "$A/usr/share/icons"
[ -d "$SRC/vendor/python-notices" ] || "$SRC/scripts/fetch-vendor.sh"
BUNDLE_XCB_CURSOR=1 "$SRC/scripts/build-bundle.sh" "$A/usr/lib/phosphor-doc-doc"

say "Launcher, menu entry and icons"
cat > "$A/AppRun" <<'SH'
#!/bin/sh
exec "$(dirname "$(readlink -f "$0")")/usr/lib/phosphor-doc-doc/bin/phosphor-doc-doc" "$@"
SH
chmod 755 "$A/AppRun"
cp "$SRC/data/phosphor-doc-doc.desktop" "$A/usr/share/applications/"
{ cat "$SRC/data/phosphor-doc-doc.desktop"; echo "X-AppImage-Version=$VERSION"; } > "$A/phosphor-doc-doc.desktop"
cp "$SRC/data/io.github.the_cate_tech.PhosphorDocDoc.metainfo.xml" "$A/usr/share/metainfo/"
cp -r "$SRC/data/icons/hicolor" "$A/usr/share/icons/"
cp "$SRC/data/icons/hicolor/256x256/apps/phosphor-doc-doc.png" "$A/phosphor-doc-doc.png"
ln -s phosphor-doc-doc.png "$A/.DirIcon"
cp "$SRC/LICENSE" "$A/"

say "Packing"
if [ -n "${APPIMAGETOOL:-}" ]; then cp "$APPIMAGETOOL" "$WORK/tool"; else
    curl -fsSL --retry 3 -o "$WORK/tool" \
        https://github.com/AppImage/appimagetool/releases/download/continuous/appimagetool-x86_64.AppImage
fi
chmod 755 "$WORK/tool"
UPD=()
if command -v zsyncmake >/dev/null; then
    UPD=(-u "gh-releases-zsync|The-Cate-Tech|phosphor-doc-doc|latest|$NAME.zsync")
fi
( cd "$OUT" && APPIMAGE_EXTRACT_AND_RUN=1 ARCH=x86_64 "$WORK/tool" --no-appstream "${UPD[@]}" --comp zstd "$A" "$NAME" )
say "Done: dist/$NAME ($(du -h "$OUT/$NAME" | cut -f1))"
