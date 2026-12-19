import os
import unittest

from PIL import Image

from iris import crop, library, themes
from iris.apply import apply
from iris.palette import generate
from tests.helpers import image, sandbox


class CropTest(unittest.TestCase):
    def setUp(self):
        self.tmp, self.root, self.cfg = sandbox()
        self.cfg.wallpapers[0].mkdir()
        self.img = image(self.cfg.wallpapers[0] / "wall.png")
        self.palette = generate(self.img)

    def tearDown(self):
        self.tmp.cleanup()

    def background(self, **kw):
        res = apply(self.palette, self.cfg, wallpaper=self.img, hooks=False, **kw)
        self.assertEqual(res.errors, [])
        names = os.listdir(self.cfg.theme / "backgrounds")
        self.assertEqual(len(names), 1)
        return self.cfg.theme / "backgrounds" / names[0]

    def test_box_follows_the_position(self):
        self.assertEqual(crop.box((3840, 2160), (2560, 1080), 0), (0, 0, 3840, 1620))
        self.assertEqual(crop.box((3840, 2160), (2560, 1080), 1), (0, 540, 3840, 2160))
        self.assertEqual(crop.box((3840, 2160), (1080, 1920), 1), (2625, 0, 3840, 2160))
        self.assertEqual(crop.box((3840, 2160), (1920, 1080), 1), (0, 0, 3840, 2160))

    def test_background_is_cut_to_the_screen(self):
        bg = self.background(crop=1, screen=(4, 1))
        with Image.open(bg) as im, Image.open(self.img) as src:
            self.assertEqual(im.size, (64, 16))
            self.assertEqual(im.tobytes(), src.crop((0, 48, 64, 64)).tobytes())

    def test_moving_changes_the_path(self):
        self.assertNotEqual(self.background(crop=0, screen=(4, 1)).name, self.background(crop=1, screen=(4, 1)).name)

    def test_plain_copy_when_nothing_to_move(self):
        for kw in ({}, {"crop": 0.5, "screen": (4, 1)}, {"crop": 1, "screen": (1, 1)}, {"crop": 1}):
            bg = self.background(**kw)
            self.assertEqual((bg.name, bg.read_bytes()), ("wall.png", self.img.read_bytes()))

    def test_every_format(self):
        for ext in library.EXTENSIONS:
            src = image(self.root / f"a{ext}")
            b = crop.plan(src, (4, 1), 1)
            out = self.root / f"out{ext}"
            crop.cut(src, out, b)
            with Image.open(src) as a, Image.open(out) as c:
                self.assertEqual((a.format, c.size), (c.format, (64, 16)))

    def test_remembered_per_wallpaper(self):
        crop.remember(self.cfg, self.img, 0.8)
        self.assertEqual(library.listing(self.cfg)[0]["crop"], 0.8)
        crop.remember(self.cfg, self.img, 0.5)
        self.assertEqual(crop.remembered(self.cfg), {})
        self.assertEqual(library.listing(self.cfg)[0]["crop"], 0.5)

    def test_saved_with_the_theme(self):
        themes.save(self.cfg, "a", self.palette, self.img, 0.2)
        self.assertEqual(themes.load(self.cfg, "a")[2], 0.2)
        themes.recrop(self.cfg, "a", 0.9)
        self.assertEqual(themes.listing(self.cfg)[0]["crop"], 0.9)

    def test_bad_input(self):
        self.assertEqual(crop.position(7), 1)
        self.assertEqual(crop.parse_screen("2560x1080"), (2560, 1080))
        for text in ("wide", "0x10", "10"):
            with self.assertRaises(ValueError):
                crop.parse_screen(text)


if __name__ == "__main__":
    unittest.main()
