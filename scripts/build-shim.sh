#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
# Compile native/lokshim.c into src/phosphor_doc_doc/engine/liblokshim.so.
# Needs: gcc (or CC). The LibreOfficeKit headers are in native/include and must be from the
# same LibreOffice version scripts/fetch_engine.py pins (native/include/LibreOfficeKit/VERSION).
set -euo pipefail
SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
"${CC:-gcc}" -O2 -fPIC -shared -Wall -Wextra -I"$SRC/native/include" \
    -o "$SRC/src/phosphor_doc_doc/engine/liblokshim.so" "$SRC/native/lokshim.c" -ldl -lpthread
echo "built src/phosphor_doc_doc/engine/liblokshim.so"
