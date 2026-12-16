import os
import shutil
import subprocess

if shutil.which("hyprctl") and os.environ.get("HYPRLAND_INSTANCE_SIGNATURE"):
    subprocess.run(["hyprctl", "reload"], check=True)
