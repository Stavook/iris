#!/usr/bin/env bash
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BIN="$HOME/.local/bin"
APPS="$HOME/.local/share/applications"

missing=()
python3 -c 'import PIL' 2>/dev/null || missing+=(python-pillow)
python3 -c 'import numpy' 2>/dev/null || missing+=(python-numpy)
command -v qs >/dev/null || missing+=(quickshell)
if [ "${#missing[@]}" -gt 0 ]; then
    echo "installing: ${missing[*]}"
    sudo pacman -S --needed --noconfirm "${missing[@]}"
fi

mkdir -p "$BIN" "$APPS"
ln -sfn "$DIR/bin/iris" "$BIN/iris"
echo "linked $BIN/iris"

cat > "$APPS/iris.desktop" <<DESKTOP
[Desktop Entry]
Type=Application
Name=Iris
Comment=Theme the desktop from a wallpaper
Exec=$BIN/iris gui
Icon=preferences-desktop-color
Terminal=false
Categories=Settings;DesktopSettings;
DESKTOP
echo "wrote $APPS/iris.desktop"

if [ ! -f "${XDG_CONFIG_HOME:-$HOME/.config}/iris/config.toml" ]; then
    echo "no config yet, see config.example.toml"
fi
