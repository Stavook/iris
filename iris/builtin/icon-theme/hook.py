import os
import shutil
import subprocess
import sys
from pathlib import Path

from iris import edit

home = Path.home()
kde = home / ".config/kdeglobals"
qt = home / ".config/qt6ct/qt6ct.conf"
gsettings = ["gsettings", "{}", "org.gnome.desktop.interface", "icon-theme"]


def gnome(action, *value):
    if not shutil.which("gsettings"):
        return None
    cmd = [a.format(action) for a in gsettings] + list(value)
    return subprocess.run(cmd, capture_output=True, text=True).stdout.strip().strip("'") or None


def put(gtk, plasma, qt6):
    if gtk:
        gnome("set", gtk)
    old = {"kde": edit.ini_set(kde, "Icons", "Theme", plasma)}
    if qt.is_file():
        old["qt"] = edit.ini_set(qt, "Appearance", "icon_theme", qt6)
    return old


if os.environ["IRIS_ACTION"] == "remove":
    old = edit.recall("icon-theme")
    if old:
        put(old.get("gtk"), old.get("kde"), old.get("qt"))
    sys.exit()

name = (Path(os.environ["IRIS_THEME_DIR"]) / "icon-theme-name").read_text().strip()
dark = os.environ["IRIS_MODE"] == "dark"
names = [f"{name}-dark", name, "Papirus-Dark"] if dark else [name, "Papirus-Light", "Papirus"]
roots = [home / ".local/share/icons", Path("/usr/share/icons")]
chosen = next((n for n in names if any((r / n).is_dir() for r in roots)), None)
if not chosen:
    sys.exit("no Yaru or Papirus icon theme installed")
old = {"gtk": gnome("get")}
old.update(put(chosen, chosen, chosen))
edit.remember("icon-theme", old)
