#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
# dist/phosphor-doc-doc-VERSION-vendored.tar: this source plus vendor/, so the RPM builds with no
# network. Not compressed again: what is in vendor/ already is.
set -euo pipefail
SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
. "$SRC/scripts/pins.sh"
V="$(app_version "$SRC")"; N="phosphor-doc-doc-$V"
"$SRC/scripts/fetch-vendor.sh"
mkdir -p "$SRC/dist"
T="$SRC/dist/$N-vendored.tar"
git -C "$SRC" archive --format=tar --prefix="$N/" -o "$T" HEAD
tar rf "$T" -C "$SRC" --owner=0 --group=0 --transform "s,^vendor,$N/vendor," vendor
say "dist/$N-vendored.tar ($(du -h "$T" | cut -f1))"
