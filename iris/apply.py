import json
import os
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

from . import apps as registry
from . import crop as cropping
from . import edit
from .palette import to_toml
from .render import render
from .wallpaper import set_wallpaper

PACKAGE_ROOT = Path(__file__).resolve().parent.parent


@dataclass
class Result:
    rendered: list = field(default_factory=list)
    linked: list = field(default_factory=list)
    backed_up: list = field(default_factory=list)
    hooks: dict = field(default_factory=dict)
    failed: dict = field(default_factory=dict)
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


def _unlink(target, dest):
    if dest.is_symlink() and os.readlink(dest) == str(target):
        dest.unlink()
        backup = dest.with_name(dest.name + ".bak")
        if backup.exists():
            backup.rename(dest)


def _block_text(block, out):
    home = Path.home()
    if "home_text" in block and out.is_relative_to(home):
        return block["home_text"].replace("{path}", str(out.relative_to(home)))
    return block["text"].replace("{path}", str(out))


def _render_app(app, palette, cfg, result):
    if app.error:
        raise ValueError(app.error)
    out = app.output(cfg)
    text = render(app.template.read_text(), palette)
    _write(out, text)
    result.rendered.append(str(out))
    if app.destination:
        _link(out, app.destination, result)
    if app.block:
        path = Path(os.path.expanduser(app.block["file"]))
        if not path.exists() and not app.block.get("create"):
            raise FileNotFoundError(f"{path} not found")
        body = _block_text(app.block, out) if "text" in app.block else text
        edit.put_block(path, body, app.block.get("comment", "#"), app.block.get("top", False))


def _render_apps(apps, palette, cfg, result):
    hooks = []
    for app in apps:
        try:
            _render_app(app, palette, cfg, result)
        except (OSError, KeyError, ValueError) as e:
            result.errors.append(f"{app.name}: {e}")
            continue
        if app.hook:
            hooks.append((app.name, app.hook))
    return hooks


def _hook_env(cfg, action, mode, background):
    return {
        "IRIS_ACTION": action,
        "IRIS_THEME_DIR": str(cfg.theme),
        "IRIS_STATE_DIR": str(cfg.state),
        "IRIS_WALLPAPER": str(background or ""),
        "IRIS_MODE": mode,
    }


def _wallpaper(wallpaper, theme, crop, screen):
    backgrounds = theme / "backgrounds"
    backgrounds.mkdir(parents=True, exist_ok=True)
    if wallpaper is None:
        return None
    src = Path(wallpaper).resolve()
    box = cropping.plan(src, screen, crop)
    if box:
        x, y, right, bottom = box
        dest = backgrounds / f"{src.stem}-{right - x}x{bottom - y}-{x}-{y}{src.suffix}"
    else:
        dest = backgrounds / src.name
    s = src.stat()
    if box:
        tmp = backgrounds / f".{dest.name}.iris-tmp"
        cropping.cut(src, tmp, box)
        os.replace(tmp, dest)
    elif not dest.exists() or (dest.stat().st_size, dest.stat().st_mtime_ns) != (s.st_size, s.st_mtime_ns):
        tmp = backgrounds / f".{src.name}.iris-tmp"
        shutil.copy2(src, tmp)
        os.replace(tmp, dest)
    for old in backgrounds.iterdir():
        if old != dest and old.is_file():
            old.unlink()
    return dest


def run_hooks(hooks, cfg, env_extra, timeout=20):
    logs = cfg.state / "hooks"
    logs.mkdir(parents=True, exist_ok=True)
    env = {**os.environ, **env_extra}
    procs = {}
    for name, script in hooks:
        log = open(logs / f"{name}.log", "w")
        python = script.suffix == ".py"
        procs[name] = (subprocess.Popen([sys.executable if python else "bash", str(script)],
                                        stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                                        env={**env, "PYTHONPATH": str(PACKAGE_ROOT)} if python else env,
                                        cwd=script.parent,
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


def _run(result, hooks, cfg, env):
    result.hooks = run_hooks(hooks, cfg, env)
    for name, status in result.hooks.items():
        if status in (0, "running"):
            continue
        try:
            lines = (cfg.state / "hooks" / f"{name}.log").read_text(errors="replace").strip().splitlines()
        except OSError:
            lines = []
        result.failed[name] = lines[-1] if lines else f"exited {status}"


def apply(palette, cfg, wallpaper=None, hooks=True, set_wall=True, crop=cropping.CENTER, screen=None):
    result = Result()
    theme = cfg.theme
    theme.mkdir(parents=True, exist_ok=True)
    bg = _wallpaper(wallpaper, theme, crop, screen)

    _write(theme / "colors.toml", to_toml(palette))
    _write(theme / "colors.json", json.dumps({"mode": palette["mode"], **palette["colors"]}, indent=2) + "\n")

    hook_list = _render_apps([a for a in registry.discover(cfg) if registry.enabled(a, cfg)], palette, cfg, result)

    cfg.state.mkdir(parents=True, exist_ok=True)
    _write(cfg.state / "current.json", json.dumps({
        "wallpaper": str(Path(wallpaper).resolve()) if wallpaper else current(cfg).get("wallpaper"),
        "background": str(bg) if bg else None,
        "mode": palette["mode"],
        "colors": palette["colors"],
        "accents": palette.get("accents", []),
        "applied": int(time.time()),
    }, indent=2) + "\n")

    with ThreadPoolExecutor(1) as pool:
        wall = pool.submit(set_wallpaper, cfg, bg) if bg and set_wall else None
        if hooks and hook_list:
            _run(result, hook_list, cfg, _hook_env(cfg, "apply", palette["mode"], bg))
    if wall:
        err = wall.result()
        result.wallpaper = str(bg) if err is None else None
        if err:
            result.errors.append(f"wallpaper: {err}")
    return result


def enable(cfg, name, hooks=True):
    apps = registry.find(cfg, name)
    registry.choose(cfg, name, True)
    result = Result()
    state = current(cfg)
    if state.get("colors"):
        palette = {"mode": state.get("mode", "dark"), "colors": state["colors"]}
        hook_list = _render_apps(apps, palette, cfg, result)
        if hooks and hook_list:
            _run(result, hook_list, cfg, _hook_env(cfg, "apply", palette["mode"], state.get("background")))
    return result


def disable(cfg, name, hooks=True):
    apps = registry.find(cfg, name)
    was_on = any(registry.enabled(a, cfg) for a in apps)
    registry.choose(cfg, name, False)
    result = Result()
    if not was_on:
        return result
    state = current(cfg)
    hook_list = [(a.name, a.hook) for a in apps if a.hook and a.hook.name == "hook.py"]
    for app in apps:
        if app.error:
            continue
        try:
            out = app.output(cfg)
            if app.destination:
                _unlink(out, app.destination)
            if app.block:
                edit.drop_block(Path(os.path.expanduser(app.block["file"])), app.block.get("comment", "#"))
            out.unlink(missing_ok=True)
        except OSError as e:
            result.errors.append(f"{app.name}: {e}")
    if hooks and hook_list:
        _run(result, hook_list, cfg, _hook_env(cfg, "remove", state.get("mode", "dark"), state.get("background")))
    return result


def current(cfg):
    path = cfg.state / "current.json"
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return {}
