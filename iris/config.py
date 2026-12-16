import os
import tomllib
from dataclasses import dataclass, field
from pathlib import Path


def _xdg(var, default):
    return Path(os.environ.get(var) or Path.home() / default)


def _pictures():
    value = os.environ.get("XDG_PICTURES_DIR")
    if not value:
        dirs = _xdg("XDG_CONFIG_HOME", ".config") / "user-dirs.dirs"
        if dirs.is_file():
            for line in dirs.read_text().splitlines():
                if line.startswith("XDG_PICTURES_DIR="):
                    value = line.split("=", 1)[1].strip().strip('"').replace("$HOME", str(Path.home()))
    return Path(value) if value else Path.home() / "Pictures"


def default_wallpapers():
    home = Path.home()
    candidates = [home / "Wallpapers", home / "wallpapers", _pictures() / "Wallpapers", _pictures() / "wallpapers"]
    for c in candidates:
        if c.is_dir():
            return [c]
    return [home / "Wallpapers"]


def _path(value):
    return Path(os.path.expandvars(os.path.expanduser(value)))


@dataclass
class Config:
    templates: Path = field(default_factory=lambda: _xdg("XDG_CONFIG_HOME", ".config") / "iris" / "templates")
    theme: Path = field(default_factory=lambda: _xdg("XDG_CONFIG_HOME", ".config") / "iris" / "theme")
    wallpapers: list = field(default_factory=default_wallpapers)
    state: Path = field(default_factory=lambda: _xdg("XDG_STATE_HOME", ".local/state") / "iris")
    cache: Path = field(default_factory=lambda: _xdg("XDG_CACHE_HOME", ".cache") / "iris")
    data: Path = field(default_factory=lambda: _xdg("XDG_DATA_HOME", ".local/share") / "iris")
    apps: Path = field(default_factory=lambda: _xdg("XDG_CONFIG_HOME", ".config") / "iris" / "apps.json")
    wallpaper_command: list = None
    exclude: list = field(default_factory=list)


def config_path():
    return _xdg("XDG_CONFIG_HOME", ".config") / "iris" / "config.toml"


def load():
    cfg = Config()
    path = config_path()
    if path.is_file():
        data = tomllib.loads(path.read_text())
        if "templates" in data:
            cfg.templates = _path(data["templates"])
        if "theme" in data:
            cfg.theme = _path(data["theme"])
        if "wallpapers" in data:
            w = data["wallpapers"]
            cfg.wallpapers = [_path(p) for p in ([w] if isinstance(w, str) else w)]
        if "exclude" in data:
            e = data["exclude"]
            cfg.exclude = [str(_path(p)) for p in ([e] if isinstance(e, str) else e)]
        if "wallpaper_command" in data:
            c = data["wallpaper_command"]
            cfg.wallpaper_command = c.split() if isinstance(c, str) else list(c)
    return cfg
