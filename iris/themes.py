import json
import re
import shutil
import time
from pathlib import Path

from .crop import CENTER
from .library import prune_thumbs, thumbnail


def _root(cfg):
    return cfg.data / "themes"


def slug(name):
    s = re.sub(r"[^a-z0-9]+", "-", name.strip().lower()).strip("-")
    if not s:
        raise ValueError("theme name is empty")
    return s


def _dir(cfg, name):
    return _root(cfg) / slug(name)


def save(cfg, name, palette, wallpaper=None, crop=CENTER):
    name = name.strip()
    d = _dir(cfg, name)
    d.mkdir(parents=True, exist_ok=True)
    stored = None
    if wallpaper:
        src = Path(wallpaper).resolve()
        stored = d / src.name
        for old in d.iterdir():
            if old.name != "theme.json" and old != stored and old != src:
                old.unlink()
        if src != stored:
            shutil.copy2(src, stored)
    meta = {
        "name": name,
        "mode": palette["mode"],
        "colors": palette["colors"],
        "accents": palette.get("accents", []),
        "wallpaper": stored.name if stored else None,
        "crop": crop,
        "saved": int(time.time()),
    }
    (d / "theme.json").write_text(json.dumps(meta, indent=2) + "\n")
    return d


def _read(cfg, d):
    meta = json.loads((d / "theme.json").read_text())
    wall = d / meta["wallpaper"] if meta.get("wallpaper") else None
    thumb = ""
    if wall and wall.is_file():
        try:
            thumb = str(thumbnail(cfg, wall, "themes"))
        except OSError:
            pass
    return {
        "name": meta["name"],
        "slug": d.name,
        "mode": meta["mode"],
        "colors": meta["colors"],
        "accents": meta.get("accents", []),
        "wallpaper": str(wall) if wall and wall.is_file() else None,
        "thumb": thumb,
        "crop": meta.get("crop", CENTER),
        "saved": meta.get("saved", 0),
    }


def listing(cfg):
    root = _root(cfg)
    if not root.is_dir():
        return []
    out = []
    for d in root.iterdir():
        if (d / "theme.json").is_file():
            try:
                out.append(_read(cfg, d))
            except (OSError, ValueError, KeyError):
                continue
    prune_thumbs(cfg, "themes", [t["thumb"] for t in out])
    return sorted(out, key=lambda t: t["saved"], reverse=True)


def applied(items, state):
    same = [t for t in items if t["colors"] == state.get("colors")]
    best = next((t for t in same if t["wallpaper"] == state.get("wallpaper")), same[0] if same else None)
    return best["slug"] if best else None


def load(cfg, name):
    d = _dir(cfg, name)
    if not (d / "theme.json").is_file():
        raise FileNotFoundError(f"no saved theme named {name!r}")
    t = _read(cfg, d)
    return {"mode": t["mode"], "colors": t["colors"], "accents": t["accents"]}, t["wallpaper"], t["crop"]


def recrop(cfg, name, crop):
    path = _dir(cfg, name) / "theme.json"
    meta = json.loads(path.read_text())
    if meta.get("crop", CENTER) != crop:
        meta["crop"] = crop
        path.write_text(json.dumps(meta, indent=2) + "\n")


def rename(cfg, name, new):
    d, dest = _dir(cfg, name), _dir(cfg, new)
    if not (d / "theme.json").is_file():
        raise FileNotFoundError(f"no saved theme named {name!r}")
    if dest != d and dest.exists():
        raise ValueError(f"there is already a theme named {new.strip()!r}")
    meta = json.loads((d / "theme.json").read_text())
    meta["name"] = new.strip()
    (d / "theme.json").write_text(json.dumps(meta, indent=2) + "\n")
    if dest != d:
        d.rename(dest)
    return dest.name


def remove(cfg, name):
    d = _dir(cfg, name)
    if not (d / "theme.json").is_file():
        raise FileNotFoundError(f"no saved theme named {name!r}")
    shutil.rmtree(d)
