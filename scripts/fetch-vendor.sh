#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
# Download everything the packages need into vendor/, checked by SHA-256. This is the only step
# that uses the network; scripts/build-bundle.sh then works offline, which is what lets the RPM
# build with no network at all (DECISIONS D32). Files already there and correct are kept.
#
# Needs: bash, curl, git, python3 with pip, tar with zstd.
# PDD_ENGINE_ARCHIVE=/path/to/LibreOffice_..._deb.tar.gz uses a copy you already have.
set -euo pipefail
SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
. "$SRC/scripts/pins.sh"
V="$SRC/vendor"
WORK="$(mktemp -d -t pdd-vendor.XXXXXX)"
trap 'rm -rf "${WORK:?}"' EXIT
mkdir -p "$V/wheels" "$V/qt"

fetch() {  # fetch URL FILE SHA256
    if [ -f "$2" ] && echo "$3  $2" | sha256sum -c --quiet - 2>/dev/null; then return; fi
    curl -fsSL --retry 3 -o "$2.part" "$1"
    echo "$3  $2.part" | sha256sum -c --quiet - || die "checksum mismatch: $1"
    mv "$2.part" "$2"
}

say "CPython $PY_FULL (python-build-standalone $PBS_RELEASE)"
fetch "$PBS_URL/${PY_INSTALL//+/%2B}" "$V/$PY_INSTALL" "$PBS_SHA_INSTALL"
if [ ! -d "$V/python-notices" ]; then     # only the full archive carries the licence texts
    fetch "$PBS_URL/${PY_FULL_ARCHIVE//+/%2B}" "$WORK/full.tar.zst" "$PBS_SHA_FULL"
    mkdir "$WORK/notices"
    tar --zstd -xf "$WORK/full.tar.zst" -C "$WORK/notices" python/PYTHON.json python/licenses
    mv "$WORK/notices/python" "$V/python-notices"
fi

say "Python packages (pinned, hash-checked)"
python3 -m pip download --quiet --disable-pip-version-check --no-deps --only-binary=:all: --require-hashes \
    --python-version "$PY" --implementation cp --abi cp312 --abi abi3 --abi none \
    --platform manylinux_2_34_x86_64 --platform manylinux_2_28_x86_64 --platform manylinux_2_27_x86_64 \
    --platform manylinux2014_x86_64 --platform any \
    -r "$SRC/packaging/bundle-requirements.txt" -d "$V/wheels"

say "Qt's licence attributions at $QT_VERSION"
for mod in qtbase qtsvg; do
    [ -d "$V/qt/$mod" ] && continue
    git clone -q --depth 1 --branch "v$QT_VERSION" --filter=blob:none --sparse \
        "https://github.com/qt/$mod.git" "$WORK/$mod" 2>/dev/null || die "could not fetch $mod's notices"
    git -C "$WORK/$mod" sparse-checkout set --no-cone '**/qt_attribution.json' \
        '**/3rdparty/**/LICENSE*' '**/3rdparty/**/COPYING*' '**/3rdparty/**/*LICENSE*' '/LICENSES/'
    mkdir "$V/qt/$mod"
    tar -C "$WORK/$mod" --exclude=.git -cf - . | tar -C "$V/qt/$mod" -xf -
done

say "LibreOffice, the document engine (about 210 MB)"
python3 "$SRC/scripts/fetch_engine.py" --download-only "$V"
say "vendor/ is ready ($(du -sh "$V" | cut -f1)). Everything after this works offline."
