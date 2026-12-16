import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

from iris import edit

prefs = Path.home() / ".local/share/org.localsend.localsend_app/shared_preferences.json"
keys = ("flutter.ls_color", "flutter.ls_custom_color")

if not prefs.is_file():
    sys.exit("open LocalSend once, then apply again")


def running():
    return subprocess.run(["pgrep", "-x", "localsend"], stdout=subprocess.DEVNULL).returncode == 0


data = json.loads(prefs.read_text())
if os.environ["IRIS_ACTION"] == "apply":
    accent = (Path(os.environ["IRIS_THEME_DIR"]) / "localsend-accent").read_text().strip().lower()
    target = dict(zip(keys, ("custom", accent)))
    if data.get(keys[0]) != "custom":
        edit.remember("localsend", {k: data.get(k) for k in keys})
else:
    old = edit.recall("localsend")
    target = {k: old.get(k) for k in keys}

if any(data.get(k) != v for k, v in target.items()):
    restart = running()
    if restart:
        subprocess.run(["pkill", "-x", "localsend"])
        for _ in range(50):
            if not running():
                break
            time.sleep(0.1)
        data = json.loads(prefs.read_text())
    data.update(target)
    edit.write(prefs, json.dumps({k: v for k, v in data.items() if v is not None}))
    if restart and shutil.which("localsend"):
        subprocess.Popen(["localsend"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, start_new_session=True)
