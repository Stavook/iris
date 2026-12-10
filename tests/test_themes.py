import unittest

from iris import themes
from iris.apply import apply
from iris.palette import generate
from tests.helpers import image, sandbox


class ThemesTest(unittest.TestCase):
    def setUp(self):
        self.tmp, self.root, self.cfg = sandbox()
        self.img = image(self.root / "wall.png")
        self.palette = generate(self.img)

    def tearDown(self):
        self.tmp.cleanup()

    def test_save_list_load_remove(self):
        themes.save(self.cfg, "Dusk City", self.palette, self.img)
        items = themes.listing(self.cfg)
        self.assertEqual([t["name"] for t in items], ["Dusk City"])
        self.assertEqual(items[0]["slug"], "dusk-city")
        self.assertTrue(items[0]["thumb"])
        self.img.unlink()
        palette, wall, name = themes.load(self.cfg, "dusk city")
        self.assertEqual(palette["colors"], self.palette["colors"])
        self.assertTrue(wall.endswith("/dusk-city/wall.png"))
        self.assertEqual(name, "Dusk City")
        themes.remove(self.cfg, "Dusk City")
        self.assertEqual(themes.listing(self.cfg), [])

    def test_resave_replaces(self):
        themes.save(self.cfg, "a", self.palette, self.img)
        light = generate(self.img, "light")
        themes.save(self.cfg, "A", light, self.img)
        items = themes.listing(self.cfg)
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["mode"], "light")

    def test_bad_names(self):
        with self.assertRaises(ValueError):
            themes.save(self.cfg, "  !! ", self.palette)
        with self.assertRaises(FileNotFoundError):
            themes.load(self.cfg, "missing")

    def test_apply_sets_wallpaper(self):
        log = self.root / "wall-set"
        self.cfg.wallpaper_command = ["sh", "-c", f'echo "$0" > {log}', "{path}"]
        res = apply(self.palette, self.cfg, wallpaper=self.img, hooks=False)
        self.assertEqual(res.errors, [])
        expected = str(self.cfg.theme / "backgrounds" / "wall.png")
        self.assertEqual(res.wallpaper, expected)
        self.assertEqual(log.read_text().strip(), expected)

    def test_apply_without_wallpaper_change(self):
        log = self.root / "wall-set"
        self.cfg.wallpaper_command = ["sh", "-c", f'echo "$0" > {log}', "{path}"]
        apply(self.palette, self.cfg, wallpaper=self.img, hooks=False, set_wall=False)
        self.assertFalse(log.exists())


if __name__ == "__main__":
    unittest.main()
