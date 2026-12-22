#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
# The test suite, against the exact Python, Qt and engine that ship: unpacks them from vendor/
# into build/test (kept between runs), adds pytest, and runs headless.
set -euo pipefail
SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
. "$SRC/scripts/pins.sh"
T="$SRC/build/test-$PY_FULL-$QT_VERSION"
V="$SRC/vendor"
if [ ! -f "$T/ready" ]; then
    mkdir -p "$T"
    tar xzf "$V/$PY_INSTALL" -C "$T"
    "$T/python/bin/python3" -m pip install --quiet --disable-pip-version-check --break-system-packages \
        --no-index --find-links "$V/wheels" --no-deps --require-hashes -r "$SRC/packaging/bundle-requirements.txt"
    "$T/python/bin/python3" -m pip install --quiet --disable-pip-version-check --break-system-packages "pytest>=8"
    PDD_ENGINE_ARCHIVE="$(ls "$V"/LibreOffice_*_deb.tar.gz)" python3 "$SRC/scripts/fetch_engine.py" "$T/engine"
    touch "$T/ready"
fi
"$SRC/scripts/build-shim.sh"
cd "$SRC"
PDD_ENGINE="$T/engine/program" QT_QPA_PLATFORM=offscreen "$T/python/bin/python3" -m pytest "$@"
