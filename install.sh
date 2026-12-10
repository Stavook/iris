#!/usr/bin/env bash
set -euo pipefail

REPO="https://github.com/Stavook/iris.git"
SRC="${XDG_DATA_HOME:-$HOME/.local/share}/iris/app"
BIN="$HOME/.local/bin"
APPS="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
CONF="${XDG_CONFIG_HOME:-$HOME/.config}/iris"

here="$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")" 2>/dev/null && pwd || true)"
if [ -n "$here" ] && [ -x "$here/bin/iris" ]; then
    DIR="$here"
else
    command -v git >/dev/null || sudo pacman -S --needed --noconfirm git
    if [ -d "$SRC/.git" ]; then
        git -C "$SRC" pull --ff-only --quiet
    else
        mkdir -p "$(dirname "$SRC")"
        git clone --quiet --depth 1 "$REPO" "$SRC"
    fi
    DIR="$SRC"
fi

missing=()
python3 -c 'import PIL' 2>/dev/null || missing+=(python-pillow)
python3 -c 'import numpy' 2>/dev/null || missing+=(python-numpy)
command -v qs >/dev/null || missing+=(quickshell)
if [ "${#missing[@]}" -gt 0 ]; then
    echo "installing ${missing[*]}"
    sudo pacman -S --needed --noconfirm "${missing[@]}"
fi

mkdir -p "$BIN" "$APPS"
ln -sfn "$DIR/bin/iris" "$BIN/iris"

cat > "$APPS/iris.desktop" <<DESKTOP
[Desktop Entry]
Type=Application
Name=Iris
Comment=Theme the desktop from a wallpaper
Exec=$BIN/iris
Icon=preferences-desktop-color
Terminal=false
Categories=Settings;DesktopSettings;
DESKTOP

if [ ! -f "$CONF/config.toml" ]; then
    mkdir -p "$CONF/templates" "$HOME/Wallpapers"
    cp "$DIR/config.example.toml" "$CONF/config.toml"
fi

echo "iris is installed: open Iris from your launcher"
