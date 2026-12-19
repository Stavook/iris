import json
import os
import shutil
import subprocess

from PIL import Image

CENTER = 0.5


def position(value):
    return round(min(1.0, max(0.0, float(value))), 3)


def parse_screen(text):
    try:
        w, h = (int(n) for n in text.lower().split("x"))
    except ValueError:
        w = h = 0
    if w <= 0 or h <= 0:
        raise ValueError(f"not a screen size: {text}")
    return w, h


def screen():
    if not shutil.which("hyprctl"):
        return None
    try:
        r = subprocess.run(["hyprctl", "monitors", "-j"], capture_output=True, text=True, timeout=5)
        monitors = json.loads(r.stdout)
        m = next((m for m in monitors if m.get("focused")), monitors[0])
        size = m["width"], m["height"]
        return size[::-1] if m.get("transform", 0) % 2 else size
    except (OSError, subprocess.TimeoutExpired, ValueError, LookupError):
        return None


def box(size, screen, pos):
    w, h = size
    sw, sh = screen
    cw, ch = min(w, round(h * sw / sh)), min(h, round(w * sh / sw))
    x, y = round((w - cw) * pos), round((h - ch) * pos)
    return x, y, x + cw, y + ch


def plan(path, screen, pos):
    if not screen or pos == CENTER:
        return None
    with Image.open(path) as im:
        b = box(im.size, screen, pos)
        return None if b == (0, 0, *im.size) else b


def cut(src, dest, b):
    with Image.open(src) as im:
        options = {"JPEG": {"quality": 95, "subsampling": 0}, "PNG": {"compress_level": 1},
                   "WEBP": {"quality": 95}}.get(im.format, {})
        im.crop(b).save(dest, im.format, icc_profile=im.info.get("icc_profile"), **options)


def _file(cfg):
    return cfg.data / "crops.json"


def remembered(cfg):
    try:
        return json.loads(_file(cfg).read_text())
    except (OSError, ValueError):
        return {}


def remember(cfg, path, pos):
    crops = remembered(cfg)
    before = dict(crops)
    crops.pop(str(path), None)
    if pos != CENTER:
        crops[str(path)] = pos
    if crops == before:
        return
    f = _file(cfg)
    f.parent.mkdir(parents=True, exist_ok=True)
    tmp = f.with_name(f".{f.name}.iris-tmp")
    tmp.write_text(json.dumps(crops, indent=2) + "\n")
    os.replace(tmp, f)
