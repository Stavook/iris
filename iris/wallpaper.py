import shutil
import subprocess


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


def set_wallpaper(cfg, path):
    cmd = command(cfg, path)
    if not cmd:
        return "no wallpaper daemon found"
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
    except (OSError, subprocess.TimeoutExpired) as e:
        return f"{cmd[0]}: {e}"
    err = (r.stdout + r.stderr).strip()
    if r.returncode != 0 or err.lower().startswith(("error", "invalid")):
        return f"{' '.join(cmd)}: {err or r.returncode}"
    return None
