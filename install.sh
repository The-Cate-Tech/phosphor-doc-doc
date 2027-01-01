#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
#
# Installs Phosphor Docs for the current user from a source checkout: its own virtual
# environment, the document engine, a launcher in ~/.local/bin, a menu entry and an icon.
# Never uses sudo and never touches system Python.
#
#   ./install.sh              install or upgrade
#   ./install.sh --uninstall  remove everything it installed (never your documents)
#
# The engine (an official LibreOffice build, about 210 MB to download and 500 MB unpacked)
# goes to ~/.local/share/phosphor-doc-doc/engine (the folders keep the program's first name). RHEL 10 and Rocky 10 have no LibreOffice
# package, which is why Phosphor Docs brings its own. See docs/FORK.md.

set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DATA="${XDG_DATA_HOME:-$HOME/.local/share}"
PREFIX="$DATA/phosphor-doc-doc"
VENV="$PREFIX/venv"
BIN="$HOME/.local/bin"
APPS="$DATA/applications"
ICONS="$DATA/icons/hicolor/scalable/apps"

say() { printf '\033[1m%s\033[0m\n' "$*"; }
warn() { printf '\033[33m%s\033[0m\n' "$*" >&2; }
die() { printf '\033[31m%s\033[0m\n' "$*" >&2; exit 1; }

if [[ "${1:-}" == "--uninstall" ]]; then
    rm -rf "$VENV" "$PREFIX/engine" "$BIN/phosphor-docs" "$BIN/phosphor-doc-doc" "$APPS/phosphor-doc-doc.desktop" "$ICONS/phosphor-doc-doc.svg"
    command -v update-desktop-database >/dev/null && update-desktop-database "$APPS" 2>/dev/null || true
    say "Removed. Your documents and your settings (~/.config/phosphor-doc-doc) were left alone."
    exit 0
fi

# ---- Python and a C compiler
PY=""
for c in python3.13 python3.12 python3.11 python3.10 python3; do
    if command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys; sys.exit(sys.version_info < (3, 10))' 2>/dev/null; then
        PY="$c"
        break
    fi
done
[[ -n "$PY" ]] || die "Python 3.10 or newer is required. On Rocky/RHEL/Fedora: sudo dnf install python3"
"$PY" -c 'import venv, ensurepip' 2>/dev/null || die "Python's venv module is missing. Debian/Ubuntu: sudo apt install python3-venv"
command -v "${CC:-gcc}" >/dev/null || die "A C compiler is required to build the engine shim. Rocky/RHEL/Fedora: sudo dnf install gcc"
say "Using $($PY --version) at $(command -v "$PY")"

# ---- system libraries Qt wants (checked, never installed for you)
missing=()
have_lib() { ldconfig -p 2>/dev/null | grep -q "$1"; }
have_lib "libxcb-cursor.so.0" || missing+=("libxcb-cursor")
have_lib "libxkbcommon-x11.so.0" || missing+=("libxkbcommon-x11")
have_lib "libEGL.so.1" || missing+=("libEGL")
have_lib "libfontconfig.so.1" || missing+=("fontconfig")
if ((${#missing[@]})); then
    warn "Qt may not start: these system libraries were not found: ${missing[*]}"
    if command -v dnf >/dev/null; then
        warn "  sudo dnf install xcb-util-cursor libxkbcommon-x11 mesa-libEGL fontconfig"
    elif command -v apt >/dev/null; then
        warn "  sudo apt install libxcb-cursor0 libxkbcommon-x11-0 libegl1 fontconfig"
    elif command -v pacman >/dev/null; then
        warn "  sudo pacman -S xcb-util-cursor libxkbcommon-x11 libglvnd fontconfig"
    fi
    warn "Installing anyway."
fi

# ---- the engine shim, the package, the engine
say "Building the engine shim"
"$HERE/scripts/build-shim.sh"
say "Creating $VENV"
"$PY" -m venv "$VENV"
"$VENV/bin/python" -m pip install --quiet --upgrade pip
say "Installing Phosphor Docs and its dependencies (downloads from PyPI)"
"$VENV/bin/python" -m pip install --quiet --upgrade "$HERE"
"$VENV/bin/python" "$HERE/scripts/fetch_engine.py" "$PREFIX/engine"

# ---- launcher, menu entry, icon
mkdir -p "$BIN" "$APPS" "$ICONS"
cat >"$BIN/phosphor-docs" <<LAUNCH
#!/usr/bin/env bash
exec "$VENV/bin/phosphor-docs" "\$@"
LAUNCH
chmod +x "$BIN/phosphor-docs"
# The command's first name, which other Phosphor apps start it by.
ln -sf phosphor-docs "$BIN/phosphor-doc-doc"
install -m 644 "$HERE/data/phosphor-doc-doc.svg" "$ICONS/phosphor-doc-doc.svg"
sed "s|^Exec=.*|Exec=$BIN/phosphor-docs %f|" "$HERE/data/phosphor-doc-doc.desktop" >"$APPS/phosphor-doc-doc.desktop"
command -v update-desktop-database >/dev/null && update-desktop-database "$APPS" 2>/dev/null || true
command -v gtk-update-icon-cache >/dev/null && gtk-update-icon-cache -q -t "$DATA/icons/hicolor" 2>/dev/null || true

case ":$PATH:" in
    *":$BIN:"*) ;;
    *) warn "$BIN is not on your PATH. Add it, or launch from the menu." ;;
esac
say "Done. Start it from your menu, or run:  phosphor-docs letter.docx"
