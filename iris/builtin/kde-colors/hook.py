import os
import re
from pathlib import Path

from iris import edit

config = Path.home() / ".config"
scheme = Path(os.environ["IRIS_THEME_DIR"]) / "kde-colors-Iris.colors"
files = {"kdeglobals": "General", "dolphinrc": "UiSettings"}


def split(text):
    sections = re.split(r"^(?=\[)", text, flags=re.M)
    colors = [s for s in sections if re.match(r"\[(Colors:|ColorEffects:|WM\])", s)]
    return "".join(s for s in sections if s not in colors), "".join(colors)


def join(rest, colors):
    return rest + ("\n" if rest and not rest.endswith("\n") else "") + colors


if os.environ["IRIS_ACTION"] == "apply":
    new = split(scheme.read_text())[1]
    before = edit.change(config / "kdeglobals", lambda text: join(split(text)[0], new))
    old = {name: edit.ini_set(config / name, section, "ColorScheme", "Iris") for name, section in files.items()}
    if old["kdeglobals"] != "Iris":
        edit.remember("kde-colors", {**old, "colors": split(before)[1]})
else:
    old = edit.recall("kde-colors")
    edit.change(config / "kdeglobals", lambda text: join(split(text)[0], old.get("colors", "")))
    for name, section in files.items():
        edit.ini_set(config / name, section, "ColorScheme", old.get(name))
