import os
import shutil
import subprocess
import time
from pathlib import Path

COVER = Path(__file__).resolve().parent.parent / "gui" / "cover.qml"
STILL = 'hl.layer_rule({ name = "iris-wallpaper", match = { namespace = "^(iris-cover|hyprpaper)$" }, no_anim = true })'


def _running(name):
    return subprocess.run(["pgrep", "-x", name], stdout=subprocess.DEVNULL).returncode == 0


def command(cfg, path):
    if cfg.wallpaper_command:
        return [part.replace("{path}", str(path)) for part in cfg.wallpaper_command]
    if shutil.which("hyprctl") and _running("hyprpaper"):
        return ["hyprctl", "hyprpaper", "wallpaper", f",{path},cover"]
    if shutil.which("swww") and _running("swww-daemon"):
        return ["swww", "img", str(path)]
    if shutil.which("awww") and _running("awww-daemon"):
        return ["awww", "img", str(path)]
    return None


def cover(cfg, path, timeout=3):
    qs = shutil.which("qs") or shutil.which("quickshell")
    if not qs or not os.environ.get("WAYLAND_DISPLAY"):
        return
    subprocess.run(["hyprctl", "eval", STILL], capture_output=True, timeout=5)
    cfg.state.mkdir(parents=True, exist_ok=True)
    log = cfg.state / "cover.log"
    with open(log, "w") as f:
        proc = subprocess.Popen([qs, "-p", str(COVER)], env={**os.environ, "IRIS_COVER": str(path)},
                                stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.STDOUT, start_new_session=True)
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline and proc.poll() is None and "covered" not in log.read_text(errors="replace"):
        time.sleep(0.02)


def set_wallpaper(cfg, path):
    cmd = command(cfg, path)
    if not cmd:
        return "no wallpaper daemon found"
    try:
        if cmd[:2] == ["hyprctl", "hyprpaper"]:
            cover(cfg, path)
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
    except (OSError, subprocess.TimeoutExpired) as e:
        return f"{cmd[0]}: {e}"
    err = (r.stdout + r.stderr).strip()
    if r.returncode != 0 or err.lower().startswith(("error", "invalid")):
        return f"{' '.join(cmd)}: {err or r.returncode}"
    return None
