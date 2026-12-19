import fnmatch
import hashlib
import os
import shutil
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image

from .crop import CENTER, remembered

EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
THUMB = (480, 270)


def excluded(cfg, path):
    p = str(path)
    for pattern in cfg.exclude:
        if p == pattern or p.startswith(pattern.rstrip("/") + "/") or fnmatch.fnmatch(p, pattern):
            return True
    return False


def images(cfg):
    found = {}
    for root in cfg.wallpapers:
        if not root.is_dir():
            continue
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if not d.startswith(".")]
            for name in filenames:
                p = Path(dirpath) / name
                if p.suffix.lower() in EXTENSIONS and not excluded(cfg, p):
                    found[str(p.resolve())] = p.stat().st_mtime
    return [Path(p) for p, _ in sorted(found.items(), key=lambda kv: kv[1], reverse=True)]


def thumbnail(cfg, path, group="walls"):
    st = path.stat()
    key = hashlib.sha1(f"{path}:{st.st_mtime_ns}:{st.st_size}".encode()).hexdigest()[:20]
    out = cfg.cache / "thumbs" / group / f"{key}.jpg"
    if out.exists():
        return out
    out.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(path) as im:
        im.draft("RGB", (THUMB[0] * 2, THUMB[1] * 2))
        im = im.convert("RGB")
        im.thumbnail(THUMB, Image.Resampling.LANCZOS)
        tmp = out.with_suffix(".tmp")
        im.save(tmp, "JPEG", quality=85)
        os.replace(tmp, out)
    return out


def prune_thumbs(cfg, group, keep):
    root = cfg.cache / "thumbs"
    if not root.is_dir():
        return
    keep = {str(k) for k in keep if k}
    stale = [p for p in root.iterdir() if p.is_file()]
    if (root / group).is_dir():
        stale += [p for p in (root / group).iterdir() if str(p) not in keep]
    for p in stale:
        p.unlink(missing_ok=True)


def listing(cfg):
    paths = images(cfg)
    crops = remembered(cfg)

    def entry(p):
        try:
            thumb = str(thumbnail(cfg, p))
        except OSError:
            thumb = ""
        return {"path": str(p), "name": p.name, "thumb": thumb, "crop": crops.get(str(p), CENTER)}

    with ThreadPoolExecutor(max_workers=os.cpu_count() or 4) as pool:
        items = list(pool.map(entry, paths))
    prune_thumbs(cfg, "walls", [i["thumb"] for i in items])
    return items


def _unique(dest):
    if not dest.exists():
        return dest
    stem, suffix, n = dest.stem, dest.suffix, 2
    while (dest.parent / f"{stem}-{n}{suffix}").exists():
        n += 1
    return dest.parent / f"{stem}-{n}{suffix}"


def _same(a, b):
    if a.stat().st_size != b.stat().st_size:
        return False
    return hashlib.sha1(a.read_bytes()).digest() == hashlib.sha1(b.read_bytes()).digest()


def import_image(cfg, source):
    target_dir = cfg.wallpapers[0]
    target_dir.mkdir(parents=True, exist_ok=True)
    if source.startswith(("http://", "https://")):
        name = Path(urllib.parse.urlparse(source).path).name or "wallpaper.jpg"
        tmp = target_dir / f".{name}.download"
        req = urllib.request.Request(source, headers={"User-Agent": "iris"})
        with urllib.request.urlopen(req, timeout=60) as r, open(tmp, "wb") as f:
            shutil.copyfileobj(r, f)
        src = tmp
    else:
        src = Path(source).expanduser().resolve()
        if not src.is_file():
            raise FileNotFoundError(source)
        name = src.name
    try:
        with Image.open(src) as im:
            im.verify()
    except Exception as e:
        if src.name.endswith(".download"):
            src.unlink()
        raise ValueError(f"not an image: {source}") from e
    if src.parent == target_dir and not src.name.endswith(".download"):
        return src
    existing = target_dir / name
    if existing.exists() and _same(existing, src):
        if src.name.endswith(".download"):
            src.unlink()
        return existing
    dest = _unique(existing)
    if src.name.endswith(".download"):
        os.replace(src, dest)
    else:
        shutil.copy2(src, dest)
    return dest
