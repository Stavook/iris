import os
from pathlib import Path

from iris import edit

conf = Path.home() / ".config/qt6ct/qt6ct.conf"
keys = ("color_scheme_path", "custom_palette")

if os.environ["IRIS_ACTION"] == "apply":
    values = (str(Path.home() / ".config/qt6ct/colors/Iris.conf"), "true")
    old = {k: edit.ini_set(conf, "Appearance", k, v) for k, v in zip(keys, values)}
    if old["color_scheme_path"] != values[0]:
        edit.remember("qt6ct", old)
else:
    old = edit.recall("qt6ct")
    for k in keys:
        edit.ini_set(conf, "Appearance", k, old.get(k))
