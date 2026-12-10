import json
import os
import shutil
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path

from .palette import to_toml
from .render import render
from .wallpaper import set_wallpaper

BUILTIN = Path(__file__).parent / "builtin"


@dataclass
class Result:
    rendered: list = field(default_factory=list)
    linked: list = field(default_factory=list)
    backed_up: list = field(default_factory=list)
    hooks: dict = field(default_factory=dict)
    errors: list = field(default_factory=list)
    wallpaper: str = None


def _write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.iris-tmp")
    tmp.write_text(text)
    os.replace(tmp, path)


def _link(target, dest, result):
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.is_symlink():
        if os.readlink(dest) == str(target):
            return
        dest.unlink()
    elif dest.exists():
        backup = dest.with_name(dest.name + ".bak")
        dest.rename(backup)
        result.backed_up.append(str(backup))
    dest.symlink_to(target)
    result.linked.append(str(dest))


def _apps(templates):
    if not templates.is_dir():
        return [], []
    apps, files = [], []
    for entry in sorted(templates.iterdir()):
        if entry.name.startswith("."):
            continue
        if entry.is_dir() and (entry / "config.json").is_file():
            apps.append(entry)
        elif entry.is_file():
            files.append(entry)
    return apps, files


def _wallpaper(wallpaper, theme):
    backgrounds = theme / "backgrounds"
    backgrounds.mkdir(parents=True, exist_ok=True)
    if wallpaper is None:
        return None
    src = Path(wallpaper).resolve()
    dest = backgrounds / src.name
    for old in backgrounds.iterdir():
        if old != dest and old.is_file():
            old.unlink()
    s = src.stat()
    if not dest.exists() or (dest.stat().st_size, dest.stat().st_mtime_ns) != (s.st_size, s.st_mtime_ns):
        tmp = backgrounds / f".{src.name}.iris-tmp"
        shutil.copy2(src, tmp)
        os.replace(tmp, dest)
    return dest


def run_hooks(hooks, cfg, env_extra, timeout=20):
    logs = cfg.state / "hooks"
    logs.mkdir(parents=True, exist_ok=True)
    env = {**os.environ, **env_extra}
    procs = {}
    for name, script in hooks:
        log = open(logs / f"{name}.log", "w")
        procs[name] = (subprocess.Popen(["bash", str(script)], stdin=subprocess.DEVNULL, stdout=log,
                                        stderr=subprocess.STDOUT, env=env, cwd=script.parent,
                                        start_new_session=True), log)
    deadline = time.monotonic() + timeout
    status = {}
    for name, (proc, log) in procs.items():
        try:
            status[name] = proc.wait(timeout=max(0.1, deadline - time.monotonic()))
        except subprocess.TimeoutExpired:
            status[name] = "running"
        log.close()
    return status


def apply(palette, cfg, wallpaper=None, hooks=True, set_wall=True):
    result = Result()
    theme = cfg.theme
    theme.mkdir(parents=True, exist_ok=True)
    bg = _wallpaper(wallpaper, theme)

    _write(theme / "colors.toml", to_toml(palette))
    _write(theme / "colors.json", json.dumps({"mode": palette["mode"], **palette["colors"]}, indent=2) + "\n")

    apps, files = _apps(cfg.templates)
    hook_list = []
    for app in apps:
        try:
            conf = json.loads((app / "config.json").read_text())
            template = app / conf["template"]
            out = theme / f"{app.name}-{conf['template']}"
            _write(out, render(template.read_text(), palette))
            result.rendered.append(str(out))
            if conf.get("destination"):
                _link(out, Path(os.path.expanduser(conf["destination"])), result)
        except (OSError, KeyError, ValueError) as e:
            result.errors.append(f"{app.name}: {e}")
            continue
        hook = app / "post-apply.sh"
        if hook.is_file():
            hook_list.append((app.name, hook))

    overridden = {f.name for f in files}
    for f in files + [b for b in sorted(BUILTIN.iterdir()) if b.name not in overridden]:
        try:
            out = theme / f.name
            _write(out, render(f.read_text(), palette))
            result.rendered.append(str(out))
        except (OSError, UnicodeDecodeError) as e:
            result.errors.append(f"{f.name}: {e}")

    cfg.state.mkdir(parents=True, exist_ok=True)
    _write(cfg.state / "current.json", json.dumps({
        "wallpaper": str(Path(wallpaper).resolve()) if wallpaper else current(cfg).get("wallpaper"),
        "background": str(bg) if bg else None,
        "mode": palette["mode"],
        "colors": palette["colors"],
        "accents": palette.get("accents", []),
        "applied": int(time.time()),
    }, indent=2) + "\n")

    if bg and set_wall:
        err = set_wallpaper(cfg, bg)
        result.wallpaper = str(bg) if err is None else None
        if err:
            result.errors.append(f"wallpaper: {err}")

    if hooks and hook_list:
        result.hooks = run_hooks(hook_list, cfg, {
            "IRIS_THEME_DIR": str(theme),
            "IRIS_WALLPAPER": str(bg or ""),
            "IRIS_MODE": palette["mode"],
        })
    return result


def current(cfg):
    path = cfg.state / "current.json"
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return {}
