import tempfile
from pathlib import Path

from PIL import Image

from iris.config import Config


def image(path, colors=((20, 24, 40), (230, 200, 160), (200, 60, 80), (60, 140, 220)), size=(64, 64)):
    im = Image.new("RGB", size)
    w = size[0] // len(colors)
    for i, c in enumerate(colors):
        for x in range(i * w, (i + 1) * w):
            for y in range(size[1]):
                im.putpixel((x, y), c)
    im.save(path)
    return path


def sandbox():
    tmp = tempfile.TemporaryDirectory()
    root = Path(tmp.name)
    cfg = Config(templates=root / "templates", theme=root / "theme", wallpapers=[root / "walls"],
                 state=root / "state", cache=root / "cache", data=root / "data", apps=root / "apps.json",
                 wallpaper_command=["true", "{path}"])
    cfg.templates.mkdir()
    return tmp, root, cfg
