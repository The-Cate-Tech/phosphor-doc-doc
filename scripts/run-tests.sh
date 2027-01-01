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
# The engine's own messages go to a file, not to the screen: there are hundreds of harmless ones.
# If the run ends badly, the test that was running and the engine's last words are printed.
NOW="$SRC/build/test-now.txt"; SAID="$SRC/build/test-engine.log"
rm -f "$NOW" "$SAID"
rc=0
PDD_TEST_NOW="$NOW" PDD_ENGINE="$T/engine/program" QT_QPA_PLATFORM=offscreen \
    "$T/python/bin/python3" -X faulthandler -m pytest --capture=sys "$@" 2>"$SAID" || rc=$?
if [ "$rc" != 0 ]; then
    echo
    echo "The test run ended with exit code $rc."
    echo "Last test: $(cat "$NOW" 2>/dev/null || echo unknown)"
    echo "The engine's last messages (all of them: build/test-engine.log):"
    grep -av 'propagateSizeHints\|Allowlisted languages\|does not support' "$SAID" | tail -n 40 || true
fi
exit "$rc"
