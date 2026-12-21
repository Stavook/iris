import os
import re
import subprocess
from pathlib import Path

from iris import edit

conf = Path.home() / ".config/btop/btop.conf"
line = re.compile(r'^color_theme[ \t]*=[ \t]*"?([^"\n]*)"?[ \t]*(?:\n|\Z)', re.M)


def current(text):
    found = line.search(text)
    return found.group(1) if found else None


def put(text, theme):
    new = f'color_theme = "{theme}"\n' if theme else ""
    if line.search(text):
        return line.sub(lambda m: new, text, count=1)
    return text + ("\n" if new and text and not text.endswith("\n") else "") + new


if os.environ["IRIS_ACTION"] == "apply":
    old = current(edit.change(conf, lambda text: put(text, "iris")))
    if old != "iris":
        edit.remember("btop", {"theme": old})
elif conf.is_file():
    old = edit.recall("btop").get("theme")
    edit.change(conf, lambda text: put(text, old) if current(text) == "iris" else text)
    if not conf.is_symlink() and conf.stat().st_size == 0:
        conf.unlink()

subprocess.run(["pkill", "-USR2", "-x", "btop"])
